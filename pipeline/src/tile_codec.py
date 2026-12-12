"""Exact (lossless) encodings for the web terrain tiles.

Heights: the integer height codes (elevation_dm = code * height_step_dm + base_dm) are stored as the residual of the
MED / LOCO-I predictor (the one in JPEG-LS: from the left, upper and upper-left neighbours), zigzag-mapped to
non-negative integers and packed into a lossless WebP (R = low byte, G = high byte, B = 0). Neighbouring heights are
close, so the residuals are small and the file shrinks 5-11 % on large tiles; decoding gives back every code exactly.
meta["height_predictor"] = "med" marks a tile in this form; tiles without it keep the plain (R*256 + G) form.

Soil and vineyard layers: an exact palette PNG (each distinct RGBA colour once in the palette), identical pixels.
"""
import io
import json
import pathlib

import numpy as np
from PIL import Image

PLAIN_ENCODING = "lossless WebP RGB: elevation_dm = (R*256 + G) * height_step_dm + base_dm"
MED_ENCODING = ("lossless WebP RGB: z = G*256 + R is the zigzag-mapped residual of the MED (LOCO-I) predictor over the "
                "height codes (left a, up b, up-left c; first row and column predict from the pixel above, the corner from 0); "
                "code = prediction + (z odd ? -(z+1)/2 : z/2); elevation_dm = code * height_step_dm + base_dm")


def _pred(a, b, c):
    mx, mn = np.maximum(a, b), np.minimum(a, b)
    return np.where(c >= mx, mn, np.where(c <= mn, mx, a + b - c))


def med_encode(code):
    """Integer height codes (H x W) -> zigzag residuals (uint16)."""
    h = code.astype(np.int64)
    a = np.zeros_like(h); b = np.zeros_like(h); c = np.zeros_like(h)
    a[:, 1:] = h[:, :-1]; b[1:, :] = h[:-1, :]; c[1:, 1:] = h[:-1, :-1]
    a[:, 0] = b[:, 0]; c[:, 0] = b[:, 0]  # first column: predict from above (a = b = c -> prediction b)
    a[0, 1:] = h[0, :-1]; b[0, :] = a[0, :]; c[0, :] = a[0, :]  # first row: predict from the left
    p = _pred(a, b, c); p[0, 0] = 0
    r = h - p
    z = np.where(r >= 0, 2 * r, -2 * r - 1)
    if z.max() >= 65536:
        raise ValueError("residual out of 16-bit range")
    return z.astype(np.uint16)


def med_decode(z):
    """Inverse of med_encode (row by row; the reference the browser decoder follows)."""
    z = z.astype(np.int64)
    r = np.where(z & 1, -(z + 1) // 2, z // 2)
    H, W = r.shape
    h = np.zeros((H, W), np.int64)
    # first row: running sum from the left (corner predicted from 0)
    h[0] = np.cumsum(r[0])
    for y in range(1, H):
        up = h[y - 1]
        row = h[y]
        row[0] = up[0] + r[y, 0]
        ry = r[y]
        for x in range(1, W):  # left value depends on the one just decoded: inherently sequential
            a, b, c = row[x - 1], up[x], up[x - 1]
            if c >= max(a, b):
                p = min(a, b)
            elif c <= min(a, b):
                p = max(a, b)
            else:
                p = a + b - c
            row[x] = p + ry[x]
    return h


def write_height(path, code, predictor="med"):
    """Write height codes; returns the meta keys describing the encoding."""
    code = np.asarray(code)
    z = None
    if predictor == "med":
        try:
            z = med_encode(code)
        except ValueError:  # a cliff of more than ~3 km between neighbours: keep the plain form
            z = None
    if z is not None:
        rgb = np.dstack([(z & 255), (z >> 8), np.zeros_like(z)]).astype(np.uint8)
        Image.fromarray(rgb, "RGB").save(path, lossless=True, method=6, quality=100)
        return {"height_encoding": MED_ENCODING, "height_predictor": "med"}
    rgb = np.dstack([(code >> 8), (code & 255), np.zeros_like(code)]).astype(np.uint8)
    Image.fromarray(rgb, "RGB").save(path, lossless=True, method=6, quality=100)
    return {"height_encoding": PLAIN_ENCODING}


def read_codes(path, meta):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.int64)
    if meta.get("height_predictor") == "med":
        return med_decode(a[..., 1] << 8 | a[..., 0])
    return a[..., 0] << 8 | a[..., 1]


def read_dem(d, meta):
    """Elevation in metres (float64) of a baked web tile directory."""
    code = read_codes(pathlib.Path(d) / meta["files"]["height"], meta)
    return (code * meta.get("height_step_dm", 1) + meta["base_dm"]) / 10.0


def exact_palette_png(img):
    """Palette PNG bytes that decode to exactly the same RGBA (or L) pixels, or None if > 256 colours."""
    im = img if img.mode in ("RGBA", "RGB", "L", "LA") else img.convert("RGBA")
    rgba = np.asarray(im.convert("RGBA"))
    flat = np.ascontiguousarray(rgba).view(np.uint32).reshape(-1)
    cols, idx = np.unique(flat, return_inverse=True)
    if len(cols) > 256:
        return None
    pal = cols.view(np.uint8).reshape(-1, 4)
    p = Image.fromarray(idx.reshape(rgba.shape[:2]).astype(np.uint8), "P")
    p.putpalette(pal[:, :3].reshape(-1).tolist())
    kw = {}
    if (pal[:, 3] != 255).any():
        kw["transparency"] = bytes(pal[:, 3].tolist())
    b = io.BytesIO()
    p.save(b, "PNG", optimize=True, **kw)
    back = np.asarray(Image.open(io.BytesIO(b.getvalue())).convert("RGBA"))
    if not np.array_equal(back, rgba):
        return None
    return b.getvalue()


def save_layer(path, arr_or_img):
    """Save a soil/vineyard layer as the smaller of the plain PNG and the exact palette PNG."""
    img = arr_or_img if isinstance(arr_or_img, Image.Image) else Image.fromarray(arr_or_img)
    b = io.BytesIO(); img.save(b, "PNG", optimize=True); plain = b.getvalue()
    pal = exact_palette_png(img)
    pathlib.Path(path).write_bytes(pal if pal is not None and len(pal) < len(plain) else plain)


def repack_tile(d):
    """Re-encode one baked tile directory in place (idempotent). Returns (bytes before, bytes after)."""
    d = pathlib.Path(d)
    meta = json.loads((d / "meta.json").read_text())
    before = after = 0
    if meta.get("height_predictor") != "med":
        hp = d / meta["files"]["height"]
        code = read_codes(hp, meta)
        before += hp.stat().st_size
        tmp = hp.with_suffix(".tmp.webp")
        keys = write_height(tmp, code, "med")
        if keys.get("height_predictor") != "med":
            tmp.unlink()
            return 0, 0
        # the file must hold exactly the residuals of these codes (med_decode inverts med_encode exactly; that
        # is tested in tests/tile_codec_test.py, and the browser decoder against it on real tiles)
        chk = np.asarray(Image.open(tmp).convert("RGB")).astype(np.int64)
        assert np.array_equal(chk[..., 1] << 8 | chk[..., 0], med_encode(code).astype(np.int64)), d
        tmp.replace(hp)
        after += hp.stat().st_size
        meta.update(keys)
    for key in ("soil", "vineyards"):
        f = meta.get("files", {}).get(key)
        if not f or not (d / f).exists():
            continue
        p = d / f
        img = Image.open(p); img.load()
        if img.mode == "P":
            continue
        old = p.stat().st_size
        pal = exact_palette_png(img)
        if pal is not None and len(pal) < old:
            p.write_bytes(pal)
        before += old; after += p.stat().st_size
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    return before, after
