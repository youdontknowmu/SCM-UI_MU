"""Detect the SCM recto/verso offset already applied to a PDF.

Compares the registration marks of a back page (page 2) with those of its front page (page 1).
Without offset, SCM draws the back page's marks exactly where the front page's marks are. offset_pdf.py then shifts the back page by (-x, +y) px at 300 ppi and rotates it
clockwise by `angle` around the page centre. Fitting that transform gives x, y, angle.

Usage: python detect_offset.py file.pdf [--json]
"""
import sys, json, math
from collections import deque
import numpy as np
import pypdfium2 as pdfium

PPI = 300
WIN_MM = 25          # corner window searched for marks
DARK = 110           # grey level below which a pixel is "ink"


def components(mask):
    """4-connected components of a small boolean window -> list of (ys, xs) arrays."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    ys0, xs0 = np.nonzero(mask)
    for y0, x0 in zip(ys0, xs0):
        if seen[y0, x0]:
            continue
        q = deque([(y0, x0)]); seen[y0, x0] = True; ys = []; xs = []
        while q:
            y, x = q.popleft(); ys.append(y); xs.append(x)
            for ny, nx in ((y+1, x), (y-1, x), (y, x+1), (y, x-1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; q.append((ny, nx))
        out.append((np.array(ys), np.array(xs)))
    return out


def find_marks(gray):
    """Registration marks (L brackets or filled square) near the 4 page corners.
    Returns dict corner -> (cx, cy, kind) in page pixels."""
    H, W = gray.shape
    win = int(WIN_MM / 25.4 * PPI)
    marks = {}
    for name, (y0, x0) in {'TL': (0, 0), 'TR': (0, W - win), 'BL': (H - win, 0), 'BR': (H - win, W - win)}.items():
        sub = gray[y0:y0 + win, x0:x0 + win] < DARK
        best = None
        for ys, xs in components(sub):
            if len(ys) < 200:
                continue
            # anything touching the window border is a card, not a mark
            if ys.min() == 0 or xs.min() == 0 or ys.max() == win - 1 or xs.max() == win - 1:
                continue
            bh, bw = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
            fill = len(ys) / (bh * bw)
            if 90 <= bh <= 220 and 90 <= bw <= 220 and fill < 0.4:
                kind = 'L'
            elif 40 <= bh <= 120 and 40 <= bw <= 120 and fill > 0.8:
                kind = 'square'
            else:
                continue
            cand = (x0 + xs.mean(), y0 + ys.mean(), kind, len(ys))
            if best is None or cand[3] > best[3]:
                best = cand
        if best:
            marks[name] = best[:3]
    return marks


def fit(front, back, W, H):
    """Least-squares rigid fit back = R(angle) * (front + t - c) + c (image coords)."""
    pairs = []
    for k, (fx, fy, fk) in front.items():
        if k in back and back[k][2] == fk:
            pairs.append(((fx, fy), back[k][:2]))
    if len(pairs) < 2:
        return None
    P = np.array([p for p, _ in pairs], float); Q = np.array([q for _, q in pairs], float)
    c = np.array([W / 2, H / 2])
    Pc, Qc = P - P.mean(0), Q - Q.mean(0)
    # rotation (Kabsch 2D)
    num = (Pc[:, 0] * Qc[:, 1] - Pc[:, 1] * Qc[:, 0]).sum()
    den = (Pc[:, 0] * Qc[:, 0] + Pc[:, 1] * Qc[:, 1]).sum()
    theta = math.atan2(num, den)            # image coords (y down): +theta = clockwise on screen
    R = np.array([[math.cos(theta), -math.sin(theta)], [math.sin(theta), math.cos(theta)]])
    # Q = R (P + t - c) + c  ->  t = R^T (Q - c) - P + c, averaged
    t = ((Q - c) @ R - P + c).mean(0)
    resid = np.abs((P + t - c) @ R.T + c - Q).max()
    scale = 300 / PPI
    return {
        'x_offset': -t[0] * scale,
        'y_offset': t[1] * scale,
        'angle': math.degrees(theta),
        'marks_used': len(pairs),
        'residual_px': float(resid),
    }


def detect(path, max_pairs=3):
    pdf = pdfium.PdfDocument(path)
    n = len(pdf)
    results = []
    for p in range(0, min(n - 1, 2 * max_pairs), 2):
        f = np.asarray(pdf[p].render(scale=PPI / 72).to_pil().convert('L'))
        b = np.asarray(pdf[p + 1].render(scale=PPI / 72).to_pil().convert('L'))
        H, W = f.shape
        fm, bm = find_marks(f), find_marks(b)
        r = fit(fm, bm, W, H)
        results.append({'pages': [p + 1, p + 2], 'front_marks': len(fm), 'back_marks': len(bm), 'fit': r})
    return {'pages': n, 'pairs': results}


if __name__ == '__main__':
    res = detect(sys.argv[1])
    if '--json' in sys.argv:
        print(json.dumps(res))
    else:
        for pr in res['pairs']:
            f = pr['fit']
            if not f:
                print(f"pages {pr['pages']}: marks not found (front {pr['front_marks']}, back {pr['back_marks']})")
            else:
                print(f"pages {pr['pages']}: x {f['x_offset']:+.2f}  y {f['y_offset']:+.2f}  angle {f['angle']:+.3f}°  "
                      f"({f['marks_used']} marks, residual {f['residual_px']:.1f} px)")
