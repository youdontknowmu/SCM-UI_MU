"""SCM-UI_MU continue_bleed: draw a thin bleed around an image that has none.

The rows next to an edge are mirrored outside the card, then sheared along the direction of the lines
found there, so that outlines go straight on instead of folding back (mirror) or turning into streaks
(repeated pixel). Only numpy is needed.
"""
import numpy as np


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
    x = np.arange(w, dtype=np.float32); out = np.empty((n, w, a.shape[2]), np.uint8)
    for k in range(1, n + 1):
        x0 = x
        for _ in range(6): x0 = 0.5 * x0 + 0.5 * (x + k * np.interp(x0, x, s))
        xs = np.clip(x0 + (x0 - x), 0, w - 1); i = np.minimum(xs.astype(int), w - 2); f = (xs - i)[:, None]
        row = a[min(k - 1, h - 1)].astype(np.float32)
        out[n - k] = (row[i] * (1 - f) + row[i + 1] * f + .5).astype(np.uint8)
    return out


def extend(a, bl, bt, br, bb):
    """a: HxWx3 uint8 image; bl, bt, br, bb: bleed in pixels (left, top, right, bottom)."""
    if bt: a = np.concatenate([continue_top(a, bt), a])
    if bb: a = np.concatenate([a, continue_top(a[::-1], bb)[::-1]])
    a = a.transpose(1, 0, 2)
    if bl: a = np.concatenate([continue_top(a, bl), a])
    if br: a = np.concatenate([a, continue_top(a[::-1], br)[::-1]])
    return a.transpose(1, 0, 2)
