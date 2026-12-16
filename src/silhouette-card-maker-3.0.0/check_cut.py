"""SCM-UI_MU: draw SCM's cut outlines on an already generated PDF, to check it before printing.

How: SCM itself draws a reference page for the same paper / card size / borderless / registration
settings (one filled area per card slot, same code as --show_outline). The reference is then fitted
onto every page of the PDF with the registration marks (translation + rotation), so the outlines
follow the page exactly like --show_outline would, back pages with their recto/verso offset included.

Per card slot it also reports:
  - empty      : nothing printed in the slot
  (white paper = white pixels connected to the page background, not white parts of the card image)
  - white_in   : share of white paper just inside the cut line (0 to 0.6 mm): visible white on the
                 cut card (missing bleed, corners not extended, image too small) - or a white-border card
  - white_len_mm / white_depth_mm : length of cut line with white paper right inside it, and how deep
                 that white goes (in 1 px steps up to 0.6 mm, counted while >= 1 mm of line has it)
  - white_out  : share of white paper just outside the cut line (0 to 0.5 mm): no margin if the cut
                 is slightly off

Usage: python check_cut.py file.pdf --out DIR [--card_size standard_mtg] [--paper_size a4]
                           [--borderless auto|yes|no] [--registration auto|3|4] [--json]
"""
import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ORIG_CWD = os.getcwd()
os.chdir(HERE)  # SCM loads its assets relative to its own folder

import utilities  # noqa: E402
from enums import Registration  # noqa: E402
from detect_offset import find_marks, detect as detect_offset  # noqa: E402

PPI = 300
PX_PER_MM = PPI / 25.4
SLOT_R, SLOT_B = 10, 200          # slot colour (10, slot+1, 200) in the reference page
WHITE = 240                       # empty slot test: every channel above this
PAPER = 250                       # bare paper: every channel at least this (paper renders at 255;
                                  # 250 leaves room for JPEG ringing next to the image edge)
IN_MM, OUT_MM = 0.6, 0.5          # rings checked inside / outside the cut line
SIDE_MIN = 0.5                    # white on at least half of a side = preparation fault
CORNER_MM = 4.0                   # rounded corners left out of the per-side measure
CACHE_VERSION = 1


# ------------------------------------------------------------------ reference page from SCM

def _draw_slots(page, x_pos, y_pos, card_width_px, card_height_px, radius_px, ppi_ratio):
    """Replacement for utilities.draw_outline: each slot filled with its own colour."""
    draw = ImageDraw.Draw(page)
    w = math.floor(card_width_px * ppi_ratio)
    h = math.floor(card_height_px * ppi_ratio)
    r = math.floor(radius_px * ppi_ratio)
    idx = 0
    for x in x_pos:
        for y in y_pos:
            sx, sy = math.floor(x * ppi_ratio), math.floor(y * ppi_ratio)
            draw.rounded_rectangle([sx, sy, sx + w, sy + h], radius=r, fill=(SLOT_R, idx + 1, SLOT_B))
            idx += 1


def reference(paper, card, borderless, registration, cache_dir: Path):
    """Reference front page (RGB array at 300 ppi) with filled slots, cached per settings."""
    import hashlib
    h = hashlib.md5()
    for f in [HERE / 'assets' / 'layouts.json', *sorted((HERE / 'assets' / 'extra_layouts').glob('*.json'))]:
        if f.exists():
            h.update(f.read_bytes())
    key = f"v{CACHE_VERSION}_{h.hexdigest()[:8]}_{paper}_{card}_{'bl' if borderless else 'std'}_r{registration}.png"
    cached = cache_dir / key
    if cached.exists():
        return np.asarray(Image.open(cached).convert('RGB'))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for d in ('front', 'back', 'ds', 'out'):
            (tmp / d).mkdir()
        white = Image.new('RGB', (630, 880), 'white')
        white.save(tmp / 'front' / 'a.png')
        white.save(tmp / 'back' / 'back.png')
        original = utilities.draw_outline
        utilities.draw_outline = _draw_slots
        try:
            stdout = sys.stdout
            sys.stdout = open(os.devnull, 'w')
            try:
                utilities.generate_pdf(
                    str(tmp / 'front'), str(tmp / 'back'), str(tmp / 'ds'), str(tmp / 'out'), True,
                    card, paper, Registration(str(registration)), True, utilities.FitMode.STRETCH, None,
                    None, None, None, None, None, None, None, None, PPI, 100, [], False, None,
                    show_outline=True, borderless=borderless)
            finally:
                sys.stdout.close()
                sys.stdout = stdout
        finally:
            utilities.draw_outline = original
        img = Image.open(tmp / 'out' / 'page1.png').convert('RGB')
        cache_dir.mkdir(parents=True, exist_ok=True)
        img.save(cached)
        return np.asarray(img)


def slot_map(ref_rgb):
    """int16 map: slot index (0..n-1) or -1, from the reference colours."""
    r, g, b = ref_rgb[..., 0].astype(int), ref_rgb[..., 1].astype(int), ref_rgb[..., 2].astype(int)
    m = np.full(ref_rgb.shape[:2], -1, np.int16)
    sel = (r == SLOT_R) & (b == SLOT_B) & (g >= 1)
    m[sel] = g[sel] - 1
    return m


# ------------------------------------------------------------------ fitting

def fit_rigid(src, dst):
    """Least-squares rotation + translation mapping src points onto dst points.
    Returns (R 2x2, t 2, residual px)."""
    P, Q = np.asarray(src, float), np.asarray(dst, float)
    pc, qc = P.mean(0), Q.mean(0)
    H = (P - pc).T @ (Q - qc)
    a = math.atan2(H[0, 1] - H[1, 0], H[0, 0] + H[1, 1])
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    t = qc - R @ pc
    res = float(np.sqrt(np.mean(np.sum((P @ R.T + t - Q) ** 2, axis=1))))
    return R, t, res


def match_marks(ref_marks, page_marks):
    pairs = [(ref_marks[k][:2], page_marks[k][:2]) for k in ref_marks
             if k in page_marks and page_marks[k][2] == ref_marks[k][2]]
    return pairs


def warp_slots(slots, R, t, shape):
    """Slot map in page coordinates (nearest neighbour, inverse mapping)."""
    H, W = shape
    ys, xs = np.mgrid[0:H, 0:W]
    Rinv = R.T
    px = xs - t[0]
    py = ys - t[1]
    sx = np.rint(Rinv[0, 0] * px + Rinv[0, 1] * py).astype(np.int32)
    sy = np.rint(Rinv[1, 0] * px + Rinv[1, 1] * py).astype(np.int32)
    ok = (sx >= 0) & (sy >= 0) & (sx < slots.shape[1]) & (sy < slots.shape[0])
    out = np.full((H, W), -1, np.int16)
    out[ok] = slots[sy[ok], sx[ok]]
    return out


# ------------------------------------------------------------------ analysis

def dilate(mask, px):
    """Binary dilation by a (2px+1) square, separable and in numpy (fast)."""
    if px <= 0:
        return mask
    out = mask.copy()
    for axis in (0, 1):
        src = out
        acc = src.copy()
        n = src.shape[axis]
        for k in range(1, px + 1):
            if k >= n:
                break
            if axis == 0:
                acc[k:] |= src[:-k]
                acc[:-k] |= src[k:]
            else:
                acc[:, k:] |= src[:, :-k]
                acc[:, :-k] |= src[:, k:]
        out = acc
    return out


PAPER_LO = 4              # paper connectivity worked out at 300/4 = 75 ppi
PAPER_BIG_R = 2           # enclosed white area outside the slots counted as paper if it holds a
                          # (2r+1) x (2r+1) low-res square, i.e. about 1.7 mm


def paper_mask(rgb, slots_page):
    """Bare paper: white connected to the page border, or to a large white area outside every slot.
    White parts of card images (highlights, white text), even when they run into the bleed, are cut
    off from the paper by the image around them and are left out.
    Connectivity is computed at low resolution (any white in a 4x4 block), with numpy only."""
    mn = rgb.min(axis=2)
    white_full = mn >= PAPER
    pure = mn == 255
    H, W = white_full.shape
    f = PAPER_LO
    h, w = H // f, W // f
    wb = white_full[:h * f, :w * f].reshape(h, f, w, f)
    lo = wb.any(axis=(1, 3))
    out_lo = (slots_page[:h * f, :w * f] < 0).reshape(h, f, w, f).all(axis=(1, 3))
    seed = np.zeros_like(lo)
    seed[0, :], seed[-1, :], seed[:, 0], seed[:, -1] = lo[0, :], lo[-1, :], lo[:, 0], lo[:, -1]
    # enclosed areas count only when pure paper white (255) throughout: light image areas never are
    big = lo & out_lo & pure[:h * f, :w * f].reshape(h, f, w, f).all(axis=(1, 3))
    big = ~dilate(~big, PAPER_BIG_R)            # erosion: only areas holding a full square
    reach = (seed | big) & lo
    for _ in range(4000):
        grown = dilate(reach, 1) & lo
        if np.array_equal(grown, reach):
            break
        reach = grown
    full = np.zeros_like(white_full)
    full[:h * f, :w * f] = np.repeat(np.repeat(dilate(reach, 1), f, axis=0), f, axis=1)
    return white_full & full


def analyse_page(rgb, slots_page, n_slots):
    white_full = np.all(rgb > WHITE, axis=2)
    paper = paper_mask(rgb, slots_page)
    nin, nout = max(1, round(IN_MM * PX_PER_MM)), max(1, round(OUT_MM * PX_PER_MM))
    margin = nout + 4
    H, W = slots_page.shape
    result = []
    edge_all = np.zeros(slots_page.shape, bool)
    bad_in = np.zeros(slots_page.shape, bool)
    for s in range(n_slots):
        ys, xs = np.nonzero(slots_page == s)
        if len(ys) == 0:
            continue
        y0, y1 = max(0, ys.min() - margin), min(H, ys.max() + margin + 1)
        x0, x1 = max(0, xs.min() - margin), min(W, xs.max() + margin + 1)
        sub = slots_page[y0:y1, x0:x1]
        white_raw = white_full[y0:y1, x0:x1]
        white = paper[y0:y1, x0:x1]               # bare paper only
        inside = sub == s
        outside = ~inside
        grow_out = dilate(outside, nin)          # pixels within IN_MM of the outside
        ring_in = inside & grow_out
        ring_out = dilate(inside, nout) & outside & (sub < 0)
        edge = outside & dilate(inside, 1)       # drawn just outside the cut line (1 px)
        edge_all[y0:y1, x0:x1] |= edge
        core = inside & ~grow_out
        empty = bool(core.any() and white_raw[core].mean() > 0.97)
        w_in = float(white[ring_in].mean()) if ring_in.any() else 0.0
        w_out = float(white[ring_out].mean()) if ring_out.any() else 0.0
        # White paper inside the cut: length of cut line with white right at it, and how deep it goes
        line_in = inside & dilate(outside, 1)    # first pixel row inside the cut line
        white_len_mm = float((line_in & white).sum()) / PX_PER_MM
        depth_px = 0
        if not empty and white_len_mm >= 1.0:
            prev = dilate(outside, 0)
            for k in range(1, nin + 1):
                cur = dilate(outside, k)
                band = inside & cur & ~prev
                prev = cur
                if band.any() and float((band & white).sum()) / PX_PER_MM >= 1.0:   # >= 1 mm of white at this depth
                    depth_px = k
                else:
                    break
        if not empty:
            bad_in[y0:y1, x0:x1] |= ring_in & white
        # Per side (straight parts only, corners left out): share of the side with white paper,
        # and how deep it goes while it still covers SIDE_MIN of the side.
        sides = []
        if not empty and white_len_mm >= 1.0:
            iy, ix = np.nonzero(inside)
            by0, by1, bx0, bx1 = iy.min(), iy.max(), ix.min(), ix.max()
            corner = round(CORNER_MM * PX_PER_MM)
            yy, xx = np.mgrid[0:sub.shape[0], 0:sub.shape[1]]
            d = {'top': yy - by0, 'bottom': by1 - yy, 'left': xx - bx0, 'right': bx1 - xx}
            along = {'top': (xx > bx0 + corner) & (xx < bx1 - corner), 'bottom': (xx > bx0 + corner) & (xx < bx1 - corner),
                     'left': (yy > by0 + corner) & (yy < by1 - corner), 'right': (yy > by0 + corner) & (yy < by1 - corner)}
            for name in ('top', 'bottom', 'left', 'right'):
                near = inside & along[name] & (d[name] <= nin + 2)
                if not near.any():
                    continue
                depth, frac2 = 0, 0.0
                prev = dilate(outside, 0)
                for k in range(1, nin + 1):
                    cur = dilate(outside, k)
                    band = near & cur & ~prev
                    prev = cur
                    if not band.any():
                        break
                    frac = float((band & white).sum()) / float(band.sum())
                    if k == 2:
                        frac2 = frac              # 2nd pixel row: clear of image-edge antialiasing
                    if frac >= SIDE_MIN and depth == k - 1:
                        depth = k
                    elif k >= 2:
                        break
                if frac2 > 0.02:
                    sides.append({'side': name, 'pct': round(frac2 * 100), 'depth_mm': round(depth / PX_PER_MM, 2)})
        result.append({
            'slot': s, 'empty': empty,
            'white_in': round(w_in, 4), 'white_out': round(w_out, 4),
            'white_len_mm': round(white_len_mm, 1) if not empty else 0.0,
            'white_depth_mm': round(depth_px / PX_PER_MM, 2) if not empty else 0.0,
            'white_sides': sides,
            'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
        })
    return result, edge_all, bad_in


def flagged(slot):
    """Same rule as the UI: a side with white paper on >= SIDE_MIN of its length, >= 0.15 mm deep.
    A real preparation fault (missing bleed, image too small or shifted) runs along a straight side;
    white on a small part of a side is the card image itself (light art, highlights)."""
    return (not slot['empty']) and any(sd['pct'] >= SIDE_MIN * 100 and sd['depth_mm'] >= 0.15
                                       for sd in slot.get('white_sides', []))


def overlay(rgb, edge, bad_in, out_path, slots=()):
    img = rgb.copy()
    img[edge] = (255, 0, 255)                 # cut line, drawn just outside it: magenta
    img[bad_in] = (255, 40, 40)               # white paper inside the cut: red (on top)
    im = Image.fromarray(img)
    draw = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype(str(HERE / 'assets' / 'arial.ttf'), 110)
    except Exception:
        font = ImageFont.load_default()
    for sl in slots:
        x0, y0, x1, y1 = sl['box']
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        bad = flagged(sl)
        if bad:                               # flagged card: thick orange frame inside the cut
            draw.rectangle([x0 + 12, y0 + 12, x1 - 12, y1 - 12], outline=(255, 150, 0), width=14)
        r = 95
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 150, 0) if bad else (0, 0, 0),
                     outline=(255, 255, 255), width=8)
        draw.text((cx, cy), str(sl['n']), fill=(255, 255, 255), font=font, anchor='mm')
    im.save(out_path, quality=88)


# ------------------------------------------------------------------ main

def paper_from_size(w_mm, h_mm):
    cfg = utilities.load_layout_config()
    best = None
    for name, p in cfg.paper_sizes.items():
        from size_convert import size_to_mm
        pw, ph = size_to_mm(p.width), size_to_mm(p.height)
        for a, b in ((pw, ph), (ph, pw)):
            d = abs(a - w_mm) + abs(b - h_mm)
            if best is None or d < best[0]:
                best = (d, name)
    return best[1] if best and best[0] < 4 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf')
    ap.add_argument('--out', required=True)
    ap.add_argument('--card_size', default='standard_mtg')
    ap.add_argument('--paper_size', default='auto')
    ap.add_argument('--borderless', default='auto', choices=['auto', 'yes', 'no'])
    ap.add_argument('--registration', default='auto', choices=['auto', '3', '4'])
    ap.add_argument('--max_pages', type=int, default=60)
    ap.add_argument('--cache', help='folder for the reference pages (default: next to --out)')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    a.pdf = os.path.join(ORIG_CWD, a.pdf)
    a.out = os.path.join(ORIG_CWD, a.out)
    if a.cache:
        a.cache = os.path.join(ORIG_CWD, a.cache)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(a.cache) if a.cache else out.parent / '_cutcheck_refs'

    pdf = pdfium.PdfDocument(a.pdf)
    n_pages = len(pdf)
    w_pt, h_pt = pdf[0].get_size()
    w_mm, h_mm = w_pt / 72 * 25.4, h_pt / 72 * 25.4
    paper = paper_from_size(w_mm, h_mm) if a.paper_size == 'auto' else a.paper_size
    report = {'pages': n_pages, 'page_mm': [round(w_mm, 1), round(h_mm, 1)], 'paper': paper,
              'card_size': a.card_size, 'page_results': [], 'warnings': []}
    if not paper:
        report['error'] = f'Unknown page size {w_mm:.0f} x {h_mm:.0f} mm'
        print(json.dumps(report))
        return

    # Candidate settings, chosen on the first page's marks
    bls = [True, False] if a.borderless == 'auto' else [a.borderless == 'yes']
    regs = ['4', '3'] if a.registration == 'auto' else [a.registration]
    first = np.asarray(pdf[0].render(scale=PPI / 72).to_pil().convert('RGB'))
    first_marks = find_marks(np.asarray(Image.fromarray(first).convert('L')))
    best = None
    for bl in bls:
        for rg in regs:
            try:
                ref = reference(paper, a.card_size, bl, rg, cache)
            except Exception as e:
                report['warnings'].append(f'layout {paper}/{a.card_size}/{"borderless" if bl else "default"}: {e}')
                continue
            ref_marks = find_marks(np.asarray(Image.fromarray(ref).convert('L')))
            pairs = match_marks(ref_marks, first_marks)
            if len(pairs) < 2:
                continue
            R, t, res = fit_rigid([p for p, _ in pairs], [q for _, q in pairs])
            score = (len(pairs), -res)
            if best is None or score > best[0]:
                best = (score, bl, rg, ref, ref_marks, res)
    if best is None:
        report['error'] = 'Registration marks not found or not matching any layout for these settings'
        print(json.dumps(report))
        return
    _, bl, rg, ref, ref_marks, res0 = best
    report.update({'borderless': bl, 'registration': rg})
    if res0 > 4:
        report['warnings'].append(f'Marks match the layout poorly ({res0:.1f} px): other settings (card size?)')
    slots = slot_map(ref)
    n_slots = int(slots.max()) + 1
    report['slots_per_sheet'] = n_slots

    for p in range(min(n_pages, a.max_pages)):
        rgb = first if p == 0 else np.asarray(pdf[p].render(scale=PPI / 72).to_pil().convert('RGB'))
        if rgb.shape[:2] != ref.shape[:2]:
            rgb = np.asarray(Image.fromarray(rgb).resize((ref.shape[1], ref.shape[0]), Image.LANCZOS))
        marks = find_marks(np.asarray(Image.fromarray(rgb).convert('L')))
        pairs = match_marks(ref_marks, marks)
        entry = {'page': p + 1, 'marks': len(marks)}
        if len(pairs) < 2:
            entry['error'] = 'registration marks not found'
            report['page_results'].append(entry)
            continue
        R, t, res = fit_rigid([q for q, _ in pairs], [r for _, r in pairs])
        sp = warp_slots(slots, R, t, rgb.shape[:2])
        slots_res, edge, bad_in = analyse_page(rgb, sp, n_slots)
        img_name = f'page{p + 1}.jpg'
        # reading order on the page image: top to bottom, then left to right (numbers are drawn on it)
        slots_res.sort(key=lambda s: (round(s['box'][1] / 60), s['box'][0]))
        for i, s in enumerate(slots_res):
            s['n'] = i + 1
        overlay(rgb, edge, bad_in, out / img_name, slots_res)
        entry.update({
            'image': img_name, 'residual_px': round(res, 2),
            'shift_mm': [round(float(t[0]) / PX_PER_MM, 2), round(float(t[1]) / PX_PER_MM, 2)],
            'angle': round(math.degrees(math.atan2(R[1, 0], R[0, 0])), 3),
            'slots': slots_res,
        })
        report['page_results'].append(entry)

    try:
        report['offset'] = detect_offset(a.pdf)
    except Exception as e:
        report['warnings'].append(f'offset detection failed: {e}')

    if a.json:
        print(json.dumps(report))
    else:
        print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
