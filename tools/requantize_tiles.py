"""Re-encode already-baked batch web tiles to 1 m height steps (height_step_dm = 10). Idempotent."""
import json, pathlib, numpy as np
from PIL import Image
WEB = pathlib.Path(__file__).resolve().parents[1] / "data" / "web" / "tiles"
for d in sorted(WEB.iterdir()):
    m_f = d / "meta.json"
    if not d.name.startswith("t-") or d.name.endswith(".partial") or not m_f.exists():
        continue
    m = json.loads(m_f.read_text())
    if m.get("height_step_dm", 1) == 10:
        continue
    a = np.array(Image.open(d / "height.webp").convert("RGB")).astype(np.uint32)
    q = np.round((a[..., 0] * 256 + a[..., 1]) / 10).astype(np.uint16)
    rgb = np.zeros((*q.shape, 3), np.uint8); rgb[..., 0] = q >> 8; rgb[..., 1] = q & 255
    Image.fromarray(rgb).save(d / "height.webp", lossless=True, method=6, quality=100)
    m["height_step_dm"] = 10
    m["height_encoding"] = "lossless WebP RGB: elevation_dm = (R*256 + G) * height_step_dm + base_dm"
    m_f.write_text(json.dumps(m, ensure_ascii=False, separators=(",", ":")))
    print("requantized", d.name)
