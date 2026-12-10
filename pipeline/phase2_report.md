# Phase 2 report: pipeline and trial bake (Mosel, Douro, Central Otago)

Generated 2026-12-10. All values below come from `data/tiles/<id>/meta.json`; nothing was typed in by hand.

## Pipeline
| Step | Script | Source |
|---|---|---|
| Boundaries | `build_boundaries.py` | NZ: official IPONZ GI boundary data (all 19 wine GIs). EU: Candiago et al. 2022, *Sci Data* 9:394 (CC0), municipality-resolution reconstruction of eAmbrosia delimitations (1,075 PDOs). |
| Hierarchy | `build_boundaries.py` | NZ parent/child by spatial containment of official polygons (≥ 90 %). |
| Elevation | `bake.py` | Copernicus DEM GLO-30 (GLO-90 when grid ≥ 90 m), AWS Open Data COGs, reprojected to local UTM. |
| Imagery | `bake.py` | Sentinel-2 L2A Collection 1 (Earth Search STAC). Peak season (Jul–Aug N, Jan–Feb S), last 5 years, ≤ 20 % cloud, ranked by cloud + no-data, up to 10 scenes per MGRS tile, SCL cloud/shadow mask, per-pixel median, common percentile stretch. |
| Soil | `bake.py` | ISRIC SoilGrids 2.0, 250 m: WRB most-probable RSG (official palette), clay/sand/silt/pH/SOC 0–30 cm depth-weighted. |
| Climate | `bake.py` | 1991–2020 daily normals via Open-Meteo: **temperature ERA5-Land (0.1°)**, **precipitation ERA5 (0.25°)** because Open-Meteo serves no ERA5-Land precipitation (returns null). GST, Winkler GDD, Huglin (latitude K), annual and growing-season rain, Köppen (Peel et al. 2007). |
| Stats | `bake.py` | Altitude min/max/mean/p10/p90, slope, aspect shares within the boundary. |
| QA | `preview.py`, `preview3d.mjs`, `checks/run_checks.py` | 2-D map previews, Three.js 3-D render in headless Chromium, schema + containment checks. |

Tile files: `height.png` / `height.u16` (uint16 decimetres above `base_dm`; lossless, 6,553 m of relief; int16 would cap relief at 3,276 m), `image.jpg`, `soil.png`, `mask.png`, `meta.json`.

## Results
| Tile | DEM / grid / exaggeration | Imagery | Altitude in appellation | GST / Winkler / Huglin / rain / Köppen | Climate point | SoilGrids |
|---|---|---|---|---|---|---|
| de-mosel | Copernicus GLO-30 · 1921×2019 @ 60 m · ×3.0 | 90 scenes, 9 MGRS tiles, 2021-07-18/2025-08-19, holes 0.0% | 56–677 m (mean 260), slope 9.6°, aspect NW | 14.8 °C / 1128 / 1532 / 772 mm (GS 446) / Cfb | point 7.0107, 49.9767 at 113 m | Cambisols 88.5%, Luvisols 11.2%, Podzols 0.3%; pH 6.1, clay 27.2% |
| pt-douro | Copernicus GLO-30 · 1891×1437 @ 60 m · ×2.0 | 40 scenes, 4 MGRS tiles, 2021-07-08/2025-08-26, holes 0.0% | 45–1405 m (mean 446), slope 13.5°, aspect E | 19.4 °C / 2012 / 2418 / 602 mm (GS 280) / Csa | point -7.3162, 41.1533 at 256 m | Cambisols 92.7%, Luvisols 7.2%, Leptosols 0.1%; pH 5.6, clay 15.1% |
| nz-central-otago | Copernicus GLO-90 · 1807×1997 @ 120 m · ×2.0 | 90 scenes, 9 MGRS tiles, 2021-01-11/2026-02-27, holes 0.0% | 40–2770 m (mean 873), slope 15.8°, aspect W | 12.1 °C / 605 / 963 / 981 mm (GS 628) / Cfb | point 169.2807, -45.0055 at 423 m | Cambisols 68.0%, Andosols 29.7%, Luvisols 1.5%; pH 5.8, clay 22.3% |

Checks: schema (countries, regions, grapes, tiles) 0 errors; 1,087 boundaries inside their country (GISCO 1:1M) and parents; no US/ES/AU records.

## Expert review flags (lead wine authority)
1. **Mosel**: climate is plausible for the valley (Winkler region I, Huglin ~1,500, Cfb). Altitude/slope are for the whole PDO, not the vineyards: the famous steep sites (Bremmer Calmont, Wehlener Sonnenuhr) are far steeper than the 9.6° area mean. Needs a vineyard layer.
2. **Douro**: climate plausible (Winkler IV, Csa). SoilGrids reports Cambisols; it cannot see the man-made terraced schist soils (socalcos, patamares) that define the region. Region text must describe Douro schist/granite from geological and IVDP sources; SoilGrids is shown only as a modelled background layer.
3. **Central Otago: climate fails review.**
   - GDD 605 / Huglin 963 look too cool for the vineyard basins.
   - Annual rain of 981 mm is far too wet for one of New Zealand's driest districts: the 0.25° ERA5 precipitation cell mixes in rain from the surrounding ranges.
   - Marked `review.status = unvalidated`; must not be shown as fact until resolved (see options below).
4. **Central Otago soil**: 30 % Andosols is implausible on Otago schist (no recent volcanism). This is a SoilGrids model artefact and will be flagged in the UI.
5. All three: altitude ranges include non-vineyard land (Central Otago's 2,770 m is mountain, not vineyard).

## Data not obtained / blocked
- **Vineyard parcels**: blocked, so vineyard-only altitude/slope/aspect are null with a note.
  - `overpass-api.de` (OSM `landuse=vineyard`) resets the connection.
  - The EEA CORINE service (`image.discomap.eea.europa.eu`) returned "temporary disruption".
- **ERA5-Land precipitation**: not served by Open-Meteo; ERA5 used instead and labelled per variable.
- **Open-Meteo quota**: free tier allows 10,000 weighted calls/day; one 30-year point costs ~1,566. Baking ~1,100 regions needs the Copernicus CDS (ERA5-Land monthly means, account key) or Open-Meteo's paid API.
- **EU PGIs**: no boundaries yet (the Candiago dataset covers PDOs only); 438 regions still without a boundary.
