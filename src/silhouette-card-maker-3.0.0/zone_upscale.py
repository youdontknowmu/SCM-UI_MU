"""SCM-UI zone upscale: upscales card images for printing, text sharp without a "waxy" look on the art.

Port of Antoine's upscale.py (pipeline_upscale_mu) without PyTorch: the AI models run through
upscayl-bin (ncnn + Vulkan, any GPU). Same preset as validated by Antoine:
    --model 4x-UltraSharp --art-model 4x-UltraMix_Balanced --art-mix 0 --art-detail 1
    --text-sharpen 0.6 --target-dpi 1200

Principle: several versions of the card, merged by a mask.
  A    = Lanczos                         : faithful, invents nothing (illustration shapes and colours)
  B    = text model (UltraSharp) + Lanczos down to the output size: very sharp edges (text, symbols, frame)
  Bart = art model (UltraMix_Balanced)   : only its fine detail is added to A (luminance, capped)
  mask = text areas found by OCR (any frame: modern, old, full art)
  out  = B inside the mask, A + detail of Bart elsewhere; then luminance sharpening inside the mask only.

Differences with upscale.py, for SCM-UI:
  - images are processed in place (SCM-UI keeps the original in .originals) and keep their format;
  - the output keeps the image's own proportions: cards with bleed (MPCFill renders, templates) are
    not squeezed to 63x88; their physical width is worked out from the aspect ratio;
  - transparent corners (Scryfall PNG) are filled for processing and put back afterwards.

Usage:
    python zone_upscale.py FILE [FILE...] --bin upscayl-bin.exe --models DIR
    python zone_upscale.py FILE --engine ncnn --models DIR      (pip ncnn, CPU: slow, for tests)
Prints one JSON line per file: {"file", "ok", "size", "text_boxes", "seconds"} or {"file", "ok": false, "error"}.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageCms

MM_PER_INCH = 25.4
CARD_W_MM, CARD_H_MM = 63.0, 88.0
SRGB_BYTES = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


# ---------------------------------------------------------------- reading

def load_card(path: Path, dpi_hint=300):
    """RGB float32 0-1, plus the alpha channel (or None). Transparent corners (Scryfall PNG) are
    filled with the border colour for processing."""
    im = Image.open(path)
    icc = im.info.get("icc_profile")
    has_alpha = "A" in im.getbands() or "transparency" in im.info
    mode = "RGBA" if has_alpha else "RGB"
    if icc:
        try:
            import io
            im = ImageCms.profileToProfile(im.convert(mode), ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                           ImageCms.createProfile("sRGB"), outputMode=mode)
        except Exception as e:
            print(f"  ! unreadable ICC profile ({e}), image taken as sRGB", file=sys.stderr)
    arr = np.asarray(im.convert(mode)).astype(np.float32) / 255.0
    if not has_alpha:
        return arr, None
    rgb, alpha = arr[..., :3], arr[..., 3:]
    if alpha.min() > 0.999:
        return np.ascontiguousarray(rgb), None
    H, W = alpha.shape[:2]
    e = max(2, int(round(1.5 / MM_PER_INCH * dpi_hint)))       # band ~1.5 mm from the edge
    band = np.zeros((H, W), bool)
    band[:e], band[-e:], band[:, :e], band[:, -e:] = True, True, True, True
    sel = band & (alpha[..., 0] > 0.98)
    fill = np.median(rgb[sel], axis=0) if sel.any() else np.zeros(3, np.float32)
    return rgb * alpha + fill * (1 - alpha), alpha[..., 0]


def lanczos(img, size):
    """Pillow Lanczos in float, channel by channel (kernel widened when reducing: no aliasing)."""
    if img.ndim == 2:
        return np.asarray(Image.fromarray(np.ascontiguousarray(img), mode="F").resize(size, Image.LANCZOS))
    return np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(img[..., c]), mode="F")
                                .resize(size, Image.LANCZOS)) for c in range(3)], axis=-1)


def physical_width_mm(w, h, name=""):
    """Card width in mm, bleed included, from the aspect ratio: a 63x88 card with the same bleed b on
    every side has (63+2b)/(88+2b) = w/h. No bleed or an unusual ratio: 63 mm."""
    r = w / h
    if abs(r - CARD_W_MM / CARD_H_MM) < 0.004 and re.search(r"\(MPC\b", name, re.I):
        return CARD_W_MM + 2 * 2.8      # MPCFill images carry bleed even with card proportions
    if abs(r - CARD_W_MM / CARD_H_MM) < 0.004 or r >= 1:
        return CARD_W_MM
    b = (CARD_W_MM - CARD_H_MM * r) / (2 * r - 2)
    return CARD_W_MM + 2 * b if 0 < b <= 6 else CARD_W_MM


# ---------------------------------------------------------------- AI models

class UpscaylBin:
    """Runs a model with upscayl-bin (ncnn, Vulkan GPU)."""

    def __init__(self, exe, models_dir, gpu=None, tile=0):
        self.exe, self.models_dir, self.gpu, self.tile = str(exe), str(models_dir), gpu, tile

    def __call__(self, img, model):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "in.png", Path(tmp) / "out.png"
            Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(src)
            cmd = [self.exe, "-i", str(src), "-o", str(dst), "-m", self.models_dir, "-n", model,
                   "-s", "4", "-f", "png", "-t", str(self.tile)]
            if self.gpu not in (None, "", "auto"):
                cmd += ["-g", str(self.gpu)]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=900,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if r.returncode != 0 or not dst.exists():
                raise RuntimeError(f"upscayl-bin failed ({r.returncode}): {(r.stderr or r.stdout).strip()[-400:]}")
            return np.asarray(Image.open(dst).convert("RGB")).astype(np.float32) / 255.0


class NcnnPython:
    """Same models with the pip `ncnn` package (CPU unless Vulkan is available): slow, for tests."""

    def __init__(self, models_dir, tile=128):
        import ncnn
        self.ncnn, self.models_dir, self.tile, self.nets = ncnn, Path(models_dir), tile, {}

    def _net(self, model):
        if model not in self.nets:
            net = self.ncnn.Net()
            net.opt.use_vulkan_compute = False
            net.opt.use_fp16_packed = net.opt.use_fp16_storage = net.opt.use_fp16_arithmetic = False
            net.load_param(str(self.models_dir / f"{model}.param"))
            net.load_model(str(self.models_dir / f"{model}.bin"))
            self.nets[model] = net
        return self.nets[model]

    def _run(self, net, patch):
        # ncnn.Mat does not copy the numpy array: keep it alive until the extraction is done
        chw = np.ascontiguousarray(patch.transpose(2, 0, 1), dtype=np.float32)
        mat = self.ncnn.Mat(chw)
        ex = net.create_extractor()
        ex.input("data", mat)
        _, out = ex.extract("output")
        res = np.array(out).transpose(1, 2, 0).copy()
        del ex, mat, chw
        return res

    def __call__(self, img, model, overlap=12):
        net, s = self._net(model), 4
        H, W = img.shape[:2]
        out = np.zeros((H * s, W * s, 3), np.float32)
        t = self.tile
        for y in range(0, H, t):
            for x in range(0, W, t):
                y0, x0 = max(y - overlap, 0), max(x - overlap, 0)
                y1, x1 = min(y + t + overlap, H), min(x + t + overlap, W)
                r = self._run(net, img[y0:y1, x0:x1])
                h, w = min(t, H - y) * s, min(t, W - x) * s
                oy, ox = (y - y0) * s, (x - x0) * s
                out[y * s:y * s + h, x * s:x * s + w] = r[oy:oy + h, ox:ox + w]
        return np.clip(out, 0, 1)


# ---------------------------------------------------------------- text mask

_OCR = None


def text_mask(img, dpi, pad_mm, frame_mm, feather_mm):
    """0-1 mask of the text areas (OCR detection only, no reading) + outer frame band.
    Frame independent: old and modern frames, full art, text over the illustration."""
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR = RapidOCR()
    H, W = img.shape[:2]
    px = lambda v: max(0, int(round(v / MM_PER_INCH * dpi)))
    img8 = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    res, _ = _OCR(img8, use_cls=False, use_rec=False)
    m = np.zeros((H, W), np.uint8)
    boxes = []
    for r in res or []:
        raw = r[0] if isinstance(r, (list, tuple)) and len(r) in (2, 3) and np.ndim(r[0]) == 2 else r
        try:
            box = np.asarray(raw, np.float32).reshape(-1, 2)
        except ValueError:
            continue
        if box.shape != (4, 2):
            continue
        boxes.append(box)
        cv2.fillPoly(m, [np.round(box).astype(np.int32)], 255)
    if pad_mm > 0 and boxes:
        k = 2 * px(pad_mm) + 1
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    f = px(frame_mm)
    if f:
        m[:f], m[-f:], m[:, :f], m[:, -f:] = 255, 255, 255, 255
    mask = m.astype(np.float32) / 255
    if feather_mm > 0:
        mask = cv2.GaussianBlur(mask, (0, 0), max(0.5, feather_mm / MM_PER_INCH * dpi))
    return np.clip(mask, 0, 1), len(boxes)


# ---------------------------------------------------------------- merge and finish

def sharpen_luma(img, mask, sigma, amount):
    """Unsharp mask on luminance (Lab) only, weighted by the mask: no colour fringes."""
    if amount <= 0:
        return img
    lab = cv2.cvtColor(np.clip(img, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
    L = lab[..., 0]
    lab[..., 0] = np.clip(L + amount * mask * (L - cv2.GaussianBlur(L, (0, 0), sigma)), 0, 100)
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB), 0, 1)


def detail_transfer(A, B, amount, sigma, limit):
    """Illustration: shapes and colours of A (Lanczos), only the fine detail the model adds.
    detail = (B - blur(B)) - (A - blur(A)) on luminance, capped at +/- limit (no halo, no invented
    shapes); colours (a*, b*) stay those of A."""
    if amount <= 0:
        return A
    la = cv2.cvtColor(np.clip(A, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
    lb = cv2.cvtColor(np.clip(B, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
    La, Lb = la[..., 0], lb[..., 0]
    d = (Lb - cv2.GaussianBlur(Lb, (0, 0), sigma)) - (La - cv2.GaussianBlur(La, (0, 0), sigma))
    lim = limit * 100.0
    d = lim * np.tanh(d / lim)                                    # soft cap
    la[..., 0] = np.clip(La + amount * d, 0, 100)
    return np.clip(cv2.cvtColor(la, cv2.COLOR_Lab2RGB), 0, 1)


def save_image(img, alpha, dpi, out: Path, meta):
    """Same format as the source; PNG keeps transparency and carries the settings as text fields."""
    rgb8 = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    ext = out.suffix.lower()
    if alpha is not None and ext in (".png", ".webp"):
        a8 = (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)
        im = Image.fromarray(np.dstack([rgb8, a8]), "RGBA")
    else:
        im = Image.fromarray(rgb8, "RGB")
    tmp = out.with_name(out.stem + ".zone_tmp" + out.suffix)
    if ext == ".png":
        from PIL.PngImagePlugin import PngInfo
        info = PngInfo()
        for k, v in meta.items():
            info.add_itxt(k, str(v))
        im.save(tmp, dpi=(dpi, dpi), icc_profile=SRGB_BYTES, compress_level=6, pnginfo=info)
    elif ext in (".jpg", ".jpeg"):
        im.save(tmp, dpi=(dpi, dpi), icc_profile=SRGB_BYTES, quality=95, subsampling=0)
    elif ext == ".webp":
        im.save(tmp, icc_profile=SRGB_BYTES, quality=95)
    else:
        im.save(tmp)
    os.replace(tmp, out)


# ---------------------------------------------------------------- main

def process(path: Path, engine, a):
    t0 = time.time()
    src, alpha = load_card(path)
    h0, w0 = src.shape[:2]
    width_mm = physical_width_mm(w0, h0, path.name)
    k = a.target_dpi / MM_PER_INCH * width_mm / w0
    W, H = max(1, round(w0 * k)), max(1, round(h0 * k))
    if W <= w0:
        return {"file": str(path), "ok": True, "skipped": "already at or above the target resolution",
                "size": [w0, h0]}

    A = lanczos(src, (W, H))
    mask, nbox = text_mask(A, a.target_dpi, a.text_pad, a.frame, a.feather)
    B = lanczos(np.ascontiguousarray(engine(src, a.text_model)), (W, H))
    Bart = B if a.art_model == a.text_model else lanczos(np.ascontiguousarray(engine(src, a.art_model)), (W, H))
    art = A * (1 - a.art_mix) + Bart * a.art_mix
    art = detail_transfer(art, Bart, a.art_detail, a.detail_sigma, a.detail_limit)
    m3 = mask[..., None]
    out = sharpen_luma(art * (1 - m3) + B * m3, mask, a.sharpen_sigma, a.text_sharpen)
    out_alpha = np.clip(lanczos(alpha, (W, H)), 0, 1) if alpha is not None else None

    meta = {
        "Software": "SCM-UI zone_upscale.py",
        "upscale:model": a.text_model, "upscale:art-model": a.art_model,
        "upscale:art-mix": f"{a.art_mix:g}",
        "upscale:art-detail": f"{a.art_detail:g} (sigma {a.detail_sigma:g} px, limit {a.detail_limit:g})",
        "upscale:text-sharpen": f"{a.text_sharpen:g}",
        "upscale:mask": f"text-pad {a.text_pad:g} mm, frame {a.frame:g} mm, feather {a.feather:g} mm",
        "upscale:source": f"{path.name} ({w0}x{h0}, card width {width_mm:.1f} mm)",
        "upscale:date": time.strftime("%Y-%m-%d %H:%M"),
    }
    save_image(out, out_alpha, a.target_dpi, path, meta)
    return {"file": str(path), "ok": True, "size": [W, H], "from": [w0, h0], "text_boxes": nbox,
            "width_mm": round(width_mm, 2), "seconds": round(time.time() - t0, 1)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--engine", choices=["bin", "ncnn"], default="bin")
    p.add_argument("--bin", help="path to upscayl-bin")
    p.add_argument("--models", required=True, help="folder with the ncnn models (.param/.bin)")
    p.add_argument("--gpu", default="auto")
    p.add_argument("--tile", type=int, default=0)
    p.add_argument("--text-model", default="ultrasharp-4x")
    p.add_argument("--art-model", default="ultramix-balanced-4x")
    p.add_argument("--art-mix", type=float, default=0.0)
    p.add_argument("--art-detail", type=float, default=1.0)
    p.add_argument("--detail-sigma", type=float, default=1.5)
    p.add_argument("--detail-limit", type=float, default=0.06)
    p.add_argument("--text-sharpen", type=float, default=0.6)
    p.add_argument("--sharpen-sigma", type=float, default=1.0)
    p.add_argument("--text-pad", type=float, default=0.6)
    p.add_argument("--frame", type=float, default=0.0)
    p.add_argument("--feather", type=float, default=0.3)
    p.add_argument("--target-dpi", type=int, default=1200)
    a = p.parse_args()

    if a.engine == "bin":
        if not a.bin or not Path(a.bin).exists():
            print(json.dumps({"ok": False, "fatal": True, "error": f"upscayl-bin not found: {a.bin}"}), flush=True)
            sys.exit(2)
        engine = UpscaylBin(a.bin, a.models, a.gpu, a.tile)
    else:
        engine = NcnnPython(a.models, a.tile or 128)
    for m in {a.text_model, a.art_model}:
        if not (Path(a.models) / f"{m}.param").exists():
            print(json.dumps({"ok": False, "fatal": True, "error": f"model not found: {m} in {a.models}"}), flush=True)
            sys.exit(2)

    for f in a.files:
        print(json.dumps({"event": "start", "file": str(f)}), flush=True)
        try:
            r = process(f, engine, a)
        except Exception as e:
            r = {"file": str(f), "ok": False, "error": f"{type(e).__name__}: {e}"}
        print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
