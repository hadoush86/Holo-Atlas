"""Viticultural climate indices from keyless public datasets.

Primary   TerraClimate (Abatzoglou et al. 2018, Sci Data 5:170191), monthly, 1/24 deg (~4 km), 1991-2020,
          via the University of Idaho THREDDS NetCDF Subset Service (NCSS). Matches the 1991-2020 normal period.
Cross-check (complex terrain) CHELSA V2.1 (Karger et al. 2017, Sci Data 4:170122), 30 arc-s (~1 km),
          monthly climatologies 1981-2010. Finer grid, better in mountains; different period, so used only to
          flag disagreement, never mixed into the primary values.

Indices use monthly methods (documented in each result):
  daily mean ~ monthly (Tmax+Tmin)/2; GST = mean over growing season (Apr-Oct N / Oct-Apr S);
  Winkler GDD = sum over the season of max(Tmean_m - 10, 0) x days_m;
  Huglin = sum over Apr-Sep (N) / Oct-Mar (S) of max(((Tmean-10)+(Tmax-10))/2, 0) x days_m x K(lat);
  Köppen-Geiger by Peel et al. (2007) on monthly normals.
Monthly methods slightly underestimate GDD in the shoulder months compared with daily data; this is stated.
Values are area-weighted over the 'viticultural band' mask passed in (see bake.py), not a single point.
"""
import time

import numpy as np
import rasterio
import requests
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.warp import reproject

UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
NCSS = "https://thredds.northwestknowledge.net/thredds/ncss/TERRACLIMATE_ALL/data/TerraClimate_{v}_{y}.nc"
CHELSA = "https://os.zhdk.cloud.switch.ch/chelsav2/GLOBAL/climatologies/1981-2010/{v}/CHELSA_{v}_{m:02d}_1981-2010_V.2.1.tif"
DAYS = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
TODAY = time.strftime("%Y-%m-%d")

SOURCES = {
    "terraclimate": {"url": "https://www.climatologylab.org/terraclimate.html",
                     "title": "TerraClimate monthly tmax, tmin, ppt 1991-2020 (1/24 deg), via UI THREDDS NCSS",
                     "publisher": "Climatology Lab, University of California Merced / University of Idaho; Abatzoglou et al. 2018, "
                                  "Sci Data 5:170191 (CC0)", "tier": "scholarly"},
    "chelsa": {"url": "https://chelsa-climate.org/",
               "title": "CHELSA V2.1 monthly climatologies 1981-2010 (30 arc-s)",
               "publisher": "WSL; Karger et al. 2017, Sci Data 4:170122 (CC BY 4.0)", "tier": "scholarly"},
}


def src(k):
    return dict(SOURCES[k], accessed=TODAY)


def huglin_k(lat):
    a = abs(lat)
    for lim, k in ((40, 1.00), (42, 1.02), (44, 1.03), (46, 1.04), (48, 1.05), (50, 1.06)):
        if a <= lim:
            return k
    return 1.06


def season_months(lat):
    north = lat >= 0
    gs = [3, 4, 5, 6, 7, 8, 9] if north else [9, 10, 11, 0, 1, 2, 3]       # Apr-Oct / Oct-Apr (0-based)
    hg = [3, 4, 5, 6, 7, 8] if north else [9, 10, 11, 0, 1, 2]              # Apr-Sep / Oct-Mar
    return gs, hg


def koppen(tm, pm, lat):
    tm, pm = np.asarray(tm), np.asarray(pm)
    north = lat >= 0
    summer = [3, 4, 5, 6, 7, 8] if north else [9, 10, 11, 0, 1, 2]
    winter = [9, 10, 11, 0, 1, 2] if north else [3, 4, 5, 6, 7, 8]
    mat, map_ = tm.mean(), pm.sum()
    thot, tcold = tm.max(), tm.min()
    ps, pw = pm[summer].sum(), pm[winter].sum()
    pth = 2 * mat + (28 if ps >= 0.7 * map_ else 0 if pw >= 0.7 * map_ else 14)
    if thot < 10:
        return "ET" if thot > 0 else "EF"
    if map_ < 10 * pth:
        return ("BW" if map_ < 5 * pth else "BS") + ("h" if mat >= 18 else "k")
    if tcold >= 18:
        pdry = pm.min()
        return "Af" if pdry >= 60 else ("Am" if pdry >= 100 - map_ / 25 else "Aw")
    psdry, pwdry, pswet, pwwet = pm[summer].min(), pm[winter].min(), pm[summer].max(), pm[winter].max()
    s = "s" if (psdry < 40 and psdry < pwwet / 3) else ("w" if pwdry < pswet / 10 else "f")
    third = "a" if thot >= 22 else ("b" if int((tm >= 10).sum()) >= 4 else ("c" if tcold > -38 else "d"))
    return ("C" if tcold > 0 else "D") + s + third


def indices(tx, tn, pr, lat):
    """tx, tn, pr: arrays (..., 12) of monthly normals (°C, °C, mm). Returns dict of index arrays."""
    gs, hg = season_months(lat)
    tm = (tx + tn) / 2
    gst = tm[..., gs].mean(-1)
    gdd = (np.maximum(tm[..., gs] - 10, 0) * DAYS[gs]).sum(-1)
    hug = (np.maximum(((tm[..., hg] - 10) + (tx[..., hg] - 10)) / 2, 0) * DAYS[hg]).sum(-1) * huglin_k(lat)
    return {"gst_c": gst, "gdd_winkler": gdd, "huglin": hug, "rain_annual_mm": pr.sum(-1), "rain_gs_mm": pr[..., gs].sum(-1),
            "tm": tm}


def _ncss_grid(var, year, bbox):
    w, s, e, n = bbox
    params = {"var": var, "north": n, "south": s, "west": w, "east": e, "horizStride": 1, "temporal": "all",
              "accept": "netcdf"}
    for attempt in range(5):
        try:
            r = requests.get(NCSS.format(v=var, y=year), params=params, headers=UA, timeout=300)
            r.raise_for_status()
            break
        except requests.RequestException:
            time.sleep(10 * (attempt + 1))
    else:
        raise RuntimeError(f"TerraClimate NCSS failed for {var} {year}")
    import netCDF4
    with netCDF4.Dataset("mem", memory=r.content) as ds:
        a = ds.variables[var][:]  # masked, scaled automatically
        lat = ds.variables["lat"][:]
        lon = ds.variables["lon"][:]
    return np.ma.filled(a.astype(np.float64), np.nan), np.asarray(lat), np.asarray(lon)


def _weights(band_mask, grid, lat, lon):
    """Fraction of each climate-grid cell covered by the viticultural band (band mask reprojected by averaging)."""
    dlat, dlon = abs(lat[1] - lat[0]), abs(lon[1] - lon[0])
    tr = from_bounds(lon.min() - dlon / 2, lat.min() - dlat / 2, lon.max() + dlon / 2, lat.max() + dlat / 2,
                     len(lon), len(lat))
    wgt = np.zeros((len(lat), len(lon)), dtype=np.float32)
    reproject(band_mask.astype(np.float32), wgt, src_transform=grid["transform"], src_crs=grid["crs"],
              dst_transform=tr, dst_crs="EPSG:4326", resampling=Resampling.average)
    if lat[0] < lat[-1]:  # NCSS returns south->north; the raster grid above is north-up
        wgt = wgt[::-1]
    return wgt


def terraclimate_fetch(bbox, lat_ref, years=range(1991, 2021)):
    """Download TerraClimate tmax/tmin/ppt for the bbox once (30 years x 12 months) and precompute per-year indices."""
    w, s, e, n = bbox
    pad = 0.05
    bb = (w - pad, s - pad, e + pad, n + pad)
    stacks = {}
    for var in ("tmax", "tmin", "ppt"):
        yrs = []
        for y in years:
            a, lat, lon = _ncss_grid(var, y, bb)
            yrs.append(a)  # (12, nlat, nlon)
        stacks[var] = np.stack(yrs)  # (30, 12, nlat, nlon)
    # Per-year indices on calendar years; for the southern hemisphere the Oct-Apr season therefore combines
    # Jan-Apr and Oct-Dec of the same calendar year. The 30-year mean is unaffected; the year-to-year SD is approximate.
    tx = np.moveaxis(stacks["tmax"], 1, -1)   # (30, nlat, nlon, 12)
    tn = np.moveaxis(stacks["tmin"], 1, -1)
    pr = np.moveaxis(stacks["ppt"], 1, -1)
    ix = indices(tx, tn, pr, lat_ref)          # arrays (30, nlat, nlon)
    return {"lat": lat, "lon": lon, "ix": ix, "tm_norm": ((tx + tn) / 2).mean(0), "pr_norm": pr.mean(0),
            "finite": np.isfinite(stacks["tmax"]).all((0, 1)), "lat_ref": lat_ref}


def terraclimate_weighted(tcf, band_mask, grid):
    wgt = _weights(band_mask, grid, tcf["lat"], tcf["lon"])
    valid = tcf["finite"] & (wgt > 0)
    if not valid.any():
        # very small appellation (e.g. a Burgundy climat of a few hectares): use the climate cell nearest its centre
        rows, cols = np.nonzero(band_mask)
        if not len(rows):
            raise RuntimeError("TerraClimate: empty appellation mask")
        x, y = rasterio.transform.xy(grid["transform"], int(np.median(rows)), int(np.median(cols)))
        from pyproj import Transformer
        lon, lat = Transformer.from_crs(grid["crs"], 4326, always_xy=True).transform(x, y)
        i, j = int(np.abs(tcf["lat"] - lat).argmin()), int(np.abs(tcf["lon"] - lon).argmin())
        wgt = np.zeros_like(wgt)
        wgt[i, j] = 1.0
        valid = tcf["finite"] & (wgt > 0)
        if not valid.any():
            raise RuntimeError("TerraClimate: no valid cell near the appellation")
    wv = wgt[valid] / wgt[valid].sum()
    out = {}
    for k in ("gst_c", "gdd_winkler", "huglin", "rain_annual_mm", "rain_gs_mm"):
        per_year = (tcf["ix"][k][:, valid] * wv).sum(-1)
        out[k] = round(float(per_year.mean()), 1 if k == "gst_c" else 0)
        out[k + "_sd"] = round(float(per_year.std()), 1 if k == "gst_c" else 0)
    tm_norm = tcf["tm_norm"][valid].T @ wv
    pr_norm = tcf["pr_norm"][valid].T @ wv
    out = {k: (int(v) if isinstance(v, float) and v.is_integer() and k != "gst_c" else v) for k, v in out.items()}
    out["koppen"] = koppen(tm_norm, pr_norm, tcf["lat_ref"])
    out["monthly_tmean_c"] = [round(float(x), 1) for x in tm_norm]
    out["monthly_precip_mm"] = [round(float(x)) for x in pr_norm]
    out["cells"] = int(valid.sum())
    return out


def terraclimate(band_mask, grid, lat_ref, bbox, years=range(1991, 2021)):
    return terraclimate_weighted(terraclimate_fetch(bbox, lat_ref, years), band_mask, grid)


def chelsa_fetch(bbox, lat_ref):
    w, s, e, n = bbox
    res = 1 / 120
    nx, ny = int(np.ceil((e - w) / res)) + 2, int(np.ceil((n - s) / res)) + 2
    tr = from_bounds(w - res, s - res, w - res + nx * res, s - res + ny * res, nx, ny)
    data = {}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2"):
        for v in ("tasmax", "tasmin", "pr"):
            months = []
            for m in range(1, 13):
                with rasterio.open("/vsicurl/" + CHELSA.format(v=v, m=m)) as ds:
                    win = rasterio.windows.from_bounds(*tr * (0, ny), *tr * (nx, 0), transform=ds.transform)
                    a = ds.read(1, window=win, boundless=True, fill_value=0, out_shape=(ny, nx)).astype(np.float64)
                    a = np.where(a == 0, np.nan, a * ds.scales[0] + ds.offsets[0])
                    months.append(a)
            data[v] = np.stack(months, -1)  # (ny, nx, 12)
    ix = indices(data["tasmax"], data["tasmin"], data["pr"], lat_ref)  # pr in CHELSA is kg m-2 month-1 = mm
    return {"tr": tr, "shape": (ny, nx), "ix": ix, "pr": data["pr"], "finite": np.isfinite(data["tasmax"]).all(-1),
            "lat_ref": lat_ref}


def chelsa_weighted(chf, band_mask, grid):
    ny, nx = chf["shape"]
    wgt = np.zeros((ny, nx), dtype=np.float32)
    reproject(band_mask.astype(np.float32), wgt, src_transform=grid["transform"], src_crs=grid["crs"],
              dst_transform=chf["tr"], dst_crs="EPSG:4326", resampling=Resampling.average)
    valid = chf["finite"] & (wgt > 0)
    if not valid.any():
        raise RuntimeError("CHELSA: no valid cells in the viticultural band")
    wv = wgt[valid] / wgt[valid].sum()
    ix = chf["ix"]
    out = {k: round(float((ix[k][valid] * wv).sum()), 1 if k == "gst_c" else 0) for k in
           ("gst_c", "gdd_winkler", "huglin", "rain_annual_mm", "rain_gs_mm")}
    out["koppen"] = koppen(ix["tm"][valid].T @ wv, chf["pr"][valid].T @ wv, chf["lat_ref"])
    out["cells"] = int(valid.sum())
    return out


def chelsa(band_mask, grid, lat_ref, bbox):
    return chelsa_weighted(chelsa_fetch(bbox, lat_ref), band_mask, grid)


def compare(primary, check):
    """Relative differences; flag if Winkler/Huglin differ > 20 % or rain > 30 %."""
    d = {}
    flags = []
    for k, lim in (("gdd_winkler", .20), ("huglin", .20), ("rain_annual_mm", .30), ("rain_gs_mm", .30)):
        a, b = primary[k], check[k]
        rel = (b - a) / a if a else None
        d[k] = round(rel * 100, 1) if rel is not None else None
        if rel is not None and abs(rel) > lim:
            flags.append(f"{k} differs by {rel * 100:+.0f} % (CHELSA vs TerraClimate)")
    d["gst_c_diff"] = round(check["gst_c"] - primary["gst_c"], 1)
    if abs(d["gst_c_diff"]) > 1.0:
        flags.append(f"GST differs by {d['gst_c_diff']:+.1f} °C")
    return d, flags
