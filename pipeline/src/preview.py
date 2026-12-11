"""Render QA previews of a baked tile (for review only; the app renders tiles in WebGL).

Writes data/tiles/<id>/preview_maps.jpg: imagery+hillshade with boundary, soil overlay with legend.
3D previews are rendered with the WebGL viewer: node pipeline/src/preview3d.mjs <id>.
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LightSource  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.ndimage import binary_erosion  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]


def load(rid):
    d = ROOT / "data" / "tiles" / rid
    meta = json.loads((d / "meta.json").read_text())
    h = np.array(Image.open(d / "height.png")).astype(np.float32)
    dem = (h + meta["base_dm"]) / 10.0
    img = np.array(Image.open(d / "image.jpg").resize((dem.shape[1], dem.shape[0]), Image.BILINEAR)) / 255.0
    soil = np.array(Image.open(d / "soil.png")) / 255.0
    mask = np.array(Image.open(d / "mask.png")) > 127
    return d, meta, dem, img, soil, mask


def outline(mask):
    return mask & ~binary_erosion(mask, iterations=2)


def main(rid):
    d, meta, dem, img, soil, mask = load(rid)
    region = json.loads((ROOT / "data" / "regions" / f"{rid}.json").read_text())
    name = region["name"].get("translit") or region["name"]["local"]
    res = meta["grid"]["res_m"]
    ls = LightSource(azdeg=315, altdeg=45)
    shade = ls.hillshade(dem, vert_exag=meta["exaggeration"], dx=res, dy=res)
    soft = img * (0.65 + 0.35 * shade[..., None])
    ol = outline(mask)
    a = soft.copy()
    a[ol] = [1.0, 0.86, 0.35]
    st = meta["elevation_stats"]
    cl = meta["climate"]

    fig, ax = plt.subplots(1, 2, figsize=(14, 7.4), dpi=110)
    ax[0].imshow(a)
    ax[0].set_title(f"{name}: Sentinel-2 L2A + Copernicus DEM hillshade", fontsize=11)
    ax[0].axis("off")
    base = soft.mean(axis=2, keepdims=True).repeat(3, 2) * 0.8
    comp = base * (1 - soil[..., 3:4] * 0.75) + soil[..., :3] * soil[..., 3:4] * 0.75
    comp[ol] = [0.1, 0.1, 0.1]
    ax[1].imshow(comp)
    ax[1].set_title("SoilGrids WRB most-probable soil group (250 m)", fontsize=11)
    ax[1].axis("off")
    ax[1].legend(handles=[Patch(color=l["color"], label=l["class"]) for l in meta["soil"]["legend"]],
                 loc="lower left", fontsize=8, framealpha=0.85)
    txt = (f"Altitude in appellation: {st['alt_min_m']}–{st['alt_max_m']} m (mean {st['alt_mean_m']} m), "
           f"mean slope {st['slope_mean_deg']}°, main aspect {st['aspect_main']}   |   "
           f"ERA5-Land 1991–2020: GST {cl['gst_c']} °C, Winkler GDD {cl['gdd_winkler']}, Huglin {cl['huglin']}, "
           f"rain {cl['rain_annual_mm']} mm/yr (GS {cl['rain_gs_mm']} mm), Köppen {cl['koppen']}")
    fig.text(0.5, 0.02, txt, ha="center", fontsize=8.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(d / "preview_maps.jpg", pil_kwargs={"quality": 85})
    plt.close(fig)

    print("previews written to", d)


if __name__ == "__main__":
    main(sys.argv[1])
