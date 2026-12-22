"""SCM-UI_MU continue_bleed: draw a thin bleed around an image that has none.

The rows next to an edge are mirrored outside the card, then sheared along the direction of the lines
found there, so that outlines go straight on instead of folding back (mirror) or turning into streaks
(repeated pixel). Only numpy is needed.
"""
import numpy as np

# How deep the art is reused: 1 = full mirror (shapes close on themselves), 0 = only the last row, in
# the direction of the lines (streaks). In between keeps some texture without repeating shapes.
DEPTH = 0.4


def _blur(a, sigma, axis):
    r = max(1, int(sigma * 3)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    pad = [(0, 0)] * a.ndim; pad[axis] = (r, r)
    p = np.pad(a, pad, mode='edge')
    out = np.zeros_like(a)
    for i, w in enumerate(k):
        sl = [slice(None)] * a.ndim; sl[axis] = slice(i, i + a.shape[axis])
        out += w * p[tuple(sl)]
    return out


def continue_top(a, n):
    """a: HxWx3 uint8; returns the n rows to put above it: lines go on in their own direction."""
    h, w = a.shape[:2]
    d = min(h, int(n * 1.6) + 4)
    g = a[:d].astype(np.float32) @ np.array([.299, .587, .114], np.float32)
    sg = max(1.0, n / 12)
    g = _blur(_blur(g, sg, 0), sg, 1)
    gy, gx = np.gradient(g)
    wy = np.exp(-0.5 * (np.arange(d) / (d / 2)) ** 2)[:, None].astype(np.float32)
    win = n * 0.7
    jxx, jyy, jxy = [_blur((wy * m).sum(0), win, 0) for m in (gx * gx, gy * gy, gx * gy)]
    # line direction (dx, dy) = smallest eigenvector; slope s = dx/dy
    root = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2); tot = jxx + jyy + 1e-3
    l2 = (tot - root) / 2
    coh = np.clip(root / tot, 0, 1)
    s = -jxy / (jxx - l2 + 0.02 * tot)          # J v = l2 v -> (jxx-l2) dx + jxy dy = 0
    s = np.clip(s, -3, 3)
    c = np.clip((coh - 0.25) / 0.35, 0, 1) * np.clip((tot - 1) / (0.02 * d * 100), 0, 1)
    s = s * c
    e = tot + 1e-3
    s = _blur(s * e, win * .9, 0) / _blur(e, win * .9, 0)
    x = np.arange(w, dtype=np.float32)
    out = np.empty((n, w, a.shape[2]), np.uint8)
    base = a[:min(h, n + 1)].astype(np.float32)
    # smoother copies, for places where neighbouring directions meet (squeezed or stretched pixels)
    levels = [base] + [_blur(base, sig, 1) for sig in (1.5, 3.5, 8.0)]
    for k in range(1, n + 1):
        x0 = x
        for _ in range(8):  # where the line through (x, -k) crosses the edge
            x0 = 0.5 * x0 + 0.5 * (x + k * np.interp(x0, x, s))
        depth = DEPTH * k
        xs = np.clip(x0 + (x0 - x) * DEPTH, 0, w - 1)
        i = np.minimum(xs.astype(int), w - 2)
        f = (xs - i)[:, None]
        r = min(depth, len(base) - 1.001)
        r0 = int(r)
        fr = r - r0
        squeeze = np.abs(np.gradient(xs))
        lv = np.clip(np.log2(np.maximum(squeeze, 1.0)) * 1.2, 0, 2.999)
        l0 = lv.astype(int)
        fl = (lv - l0)[:, None]
        rows = np.stack([L[r0] * (1 - fr) + L[min(r0 + 1, len(base) - 1)] * fr for L in levels])
        val = lambda l: rows[l, i] * (1 - f) + rows[l, i + 1] * f
        out[n - k] = np.clip(val(l0) * (1 - fl) + val(l0 + 1) * fl + .5, 0, 255).astype(np.uint8)
    return out


def extend(a, bl, bt, br, bb):
    """a: HxWx3 uint8 image; bl, bt, br, bb: bleed in pixels (left, top, right, bottom)."""
    if bt: a = np.concatenate([continue_top(a, bt), a])
    if bb: a = np.concatenate([a, continue_top(a[::-1], bb)[::-1]])
    a = a.transpose(1, 0, 2)
    if bl: a = np.concatenate([continue_top(a, bl), a])
    if br: a = np.concatenate([a, continue_top(a[::-1], br)[::-1]])
    return a.transpose(1, 0, 2)


def _corner_mask(q, radius):
    """True where the card really is, for one corner turned to the top left; None = nothing to repair."""
    side = int(radius * 1.25)
    q = q[:side, :side]
    if q.shape[2] == 4 and q[0, 0, 3] < 250:
        return q[..., 3] >= 250
    # Scan without transparency: near-white corner around a card that is not white itself
    lum = q[..., :3].min(2)
    if lum[:2, :2].min() < 235:
        return None
    yy, xx = np.mgrid[:side, :side]
    dist = np.hypot(xx + 0.5 - radius, yy + 0.5 - radius)
    ring = (dist > radius * 0.6) & (dist < radius * 0.85) & (xx < radius) & (yy < radius)
    card = np.median(lum[ring])
    if card > 215:
        return None  # white border
    past = slice(int(radius * 1.12), side)  # the straight edges, just after the corner
    if max(np.median(lum[0, past]), np.median(lum[past, 0])) > 215 or lum[(dist > radius * 1.1) & (xx < radius) & (yy < radius)].min() < 225:
        return None  # white part of the drawing, or white border already cropped
    # white, and the blurred pixels between white and the card
    return ~((lum > card + (250 - card) * 0.25) & (dist > radius * 0.93))


def _has_line(q, limit, angles, radius):
    """True when the rounded edge itself must not be stretched into the corner.

    Many scans keep a thin line (dark, grey or white) there; some have corners rounder than expected.
    """
    known = np.isfinite(limit)
    if np.median(limit[known]) < radius * 0.96:
        return True

    def ring(depth):
        r = limit[known] - radius * depth
        x = np.clip(radius - r * np.cos(angles[known]), 0, q.shape[1] - 1).astype(int)
        y = np.clip(radius - r * np.sin(angles[known]), 0, q.shape[0] - 1).astype(int)
        return q[y, x, :3].astype(np.float32)

    inner = ring(0.13)
    edge = max(np.median(np.abs(ring(d) - inner).max(1)) for d in (0.01, 0.04, 0.07))
    usual = np.median(np.abs(ring(0.22) - inner).max(1))
    return bool(edge > 8 and edge > 1.6 * usual)


def _corner_limit(q, radius):
    """How far the card goes from the centre of the arc, in each direction; None = nothing to repair."""
    ok = _corner_mask(q, radius)
    # A real rounded corner is missing over most of its two edges (not the case once cropped)
    n = int(radius * 0.6)
    if ok is None or ok[0, :n].any() or ok[:n, 0].any():
        return None
    side = ok.shape[0]
    angles = np.linspace(0, np.pi / 2, max(90, int(radius * 3)))
    steps = np.arange(radius * 0.5, radius * 1.5, 0.5)
    px = np.floor(radius - np.outer(np.cos(angles), steps)).astype(int)
    py = np.floor(radius - np.outer(np.sin(angles), steps)).astype(int)
    inside = (px >= 0) & (py >= 0)
    bad = inside & ~ok[np.clip(py, 0, side - 1), np.clip(px, 0, side - 1)]
    limit = np.where(bad.any(1), steps[bad.argmax(1)], np.inf)
    # The same limit for close directions, so that no spike follows a jagged edge
    n = max(1, len(angles) // 45)
    padded = np.pad(limit, n, mode='edge')
    limit = np.min([padded[i:i + len(limit)] for i in range(2 * n + 1)], axis=0)
    return (limit, angles) if np.isfinite(limit).any() else None


def _fill_corner(q, radius, limit, angles):
    """q: HxWxC array turned so that its corner is at the top left; changed in place."""
    limit = limit - radius * 0.12  # colours are taken inside the line
    side = min(int(radius * 1.25), *q.shape[:2])
    size = int(np.ceil(radius))
    yy, xx = np.mgrid[:size, :size]
    dx, dy = radius - (xx + 0.5), radius - (yy + 0.5)
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    lim = limit[np.clip(np.round(a / (np.pi / 2) * (len(angles) - 1)).astype(int), 0, len(angles) - 1)]
    todo = (r > lim) & (dx > 0) & (dy > 0)
    src = np.maximum(lim[todo] - DEPTH * (r[todo] - lim[todo]), 0)
    sx = np.clip(radius - src * np.cos(a[todo]) - 0.5, 0, side - 1.001)
    sy = np.clip(radius - src * np.sin(a[todo]) - 0.5, 0, side - 1.001)
    ix, iy = sx.astype(int), sy.astype(int)
    fx, fy = (sx - ix)[:, None], (sy - iy)[:, None]
    f = q[:side, :side, :3].astype(np.float32)
    val = ((f[iy, ix] * (1 - fx) + f[iy, ix + 1] * fx) * (1 - fy)
           + (f[iy + 1, ix] * (1 - fx) + f[iy + 1, ix + 1] * fx) * fy)
    q[yy[todo], xx[todo], :3] = np.clip(val + .5, 0, 255).astype(np.uint8)
    if q.shape[2] == 4:
        q[:size, :size, 3] = 255


def _clean_edge(q, depth):
    """Remove a thin line that runs along the top edge where the card is plain (q is changed in place)."""
    ref = q[depth:depth * 3, :, :3].astype(np.int16)
    plain = (ref.max(0) - ref.min(0)).max(1) < 14
    off = np.abs(q[:depth, :, :3].astype(np.int16) - ref[:1]).max((0, 2)) > 8
    line = plain & off
    window = depth * 8
    share = np.convolve(line.astype(np.float32), np.ones(window) / window, mode='same')
    near = np.convolve(share > 0.8, np.ones(window), mode='same') > 0  # up to the ends of the line
    cols = np.where(line & near)[0]
    q[:depth, cols, :3] = ref[0, cols].astype(np.uint8)


def repair_corners(a, radius):
    """a: HxWx3 or HxWx4 uint8 image with rounded corners; nothing changes if they are clean.

    Returns (image, done): done lists the corners repaired, in the order top left, top right,
    bottom left, bottom right.
    """
    a = a.copy()
    views = [a, a[:, ::-1], a[::-1], a[::-1, ::-1]]
    found = [_corner_limit(v, radius) for v in views]
    # One corner with a line is enough: the others of the same scan have it too, even if less visible
    if not any(f and _has_line(v, *f, radius) for v, f in zip(views, found)):
        return a, [False] * 4
    done = [f is not None for f in found]
    for v, f in zip(views, found):
        if f:
            _fill_corner(v, radius, *f)
    if any(done):
        depth = max(2, int(np.ceil(radius * 0.12)))
        for v in (a, a[::-1], a.transpose(1, 0, 2), a[:, ::-1].transpose(1, 0, 2)):
            _clean_edge(v, depth)
    return a, done
