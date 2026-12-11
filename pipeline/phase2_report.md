# Phase 2 report: pipeline and trial bake (Mosel, Douro, Central Otago)

Updated 2026-12-11. All values below come from `data/tiles/<id>/meta.json`; nothing was typed in by hand.

## Pipeline
| Step | Script | Source |
|---|---|---|
| Boundaries | `build_boundaries.py` | NZ: official IPONZ GI boundary data (all 19 wine GIs). EU: Candiago et al. 2022, *Sci Data* 9:394 (CC0), municipality-resolution reconstruction of eAmbrosia delimitations (1,075 PDOs). |
| Hierarchy | `build_boundaries.py` | NZ parent/child by spatial containment of official polygons (≥ 90 %). |
| Elevation | `bake.py` | Copernicus DEM GLO-30 (GLO-90 when grid ≥ 90 m), AWS Open Data COGs, local UTM. |
| Imagery | `bake.py` | Sentinel-2 L2A Collection 1 (Earth Search STAC). Peak season (Jul–Aug N, Jan–Feb S), last 5 years, ≤ 20 % cloud, ranked by cloud + no-data, ≤ 10 scenes per MGRS tile, SCL mask, per-pixel median streamed to disk, common percentile stretch. |
| Vineyard parcels | `bake.py` | OpenStreetMap `landuse=vineyard` via Overpass API (ODbL). Main server first, then public mirrors of the same database; the endpoint and OSM timestamp are recorded per tile. |
| Soil | `bake.py` | ISRIC SoilGrids 2.0, 250 m: WRB most-probable RSG (official palette), clay/sand/silt/pH/SOC 0–30 cm. |
| Climate | `climate.py` | **Primary: TerraClimate 1991–2020** (monthly, ~4 km, keyless THREDDS). **Cross-check: CHELSA V2.1 1981–2010** (~1 km) wherever the appellation's p10–p90 altitude range is ≥ 400 m. Indices: GST, Winkler GDD and Huglin (monthly methods), annual and growing-season rain, Köppen (Peel et al. 2007). Area-weighted over OSM vineyard parcels; if a region has too few parcels, the lowest elevation quartile is used and labelled. |
| Stats | `bake.py` | Altitude, slope, aspect for the whole appellation **and** for vineyard parcels. |
| QA | `preview.py`, `preview3d.mjs`, `checks/run_checks.py` | 2-D maps, Three.js 3-D render in headless Chromium, schema + containment checks. |

Tile files:
- `height.png` and `height.u16`: uint16 decimetres above `base_dm`. Lossless, covering 6,553 m of relief; int16 would cap relief at 3,276 m.
- `image.jpg`, `soil.png`, `mask.png`, `vineyards.png`, `vineyards.geojson`, `meta.json`.

## Climate (1991–2020, vineyard-weighted)
| Tile | GST | Winkler GDD | Huglin | Rain mm (growing season) | Köppen | Cross-check | Earlier trial: ERA5-Land/ERA5 via Open-Meteo (single point) |
|---|---|---|---|---|---|---|---|
| de-mosel | 14.4 °C | 988 | 1426 | 789 (GS 444) | Cfb | not required (p10-p90 relief < 400 m) | 1128 / 1532 / 772 mm |
| pt-douro | 17.8 °C | 1681 | 2111 | 744 (GS 317) | Csa | CHELSA 1640 / 2069 / 750 mm, agrees | 2012 / 2418 / 602 mm |
| nz-central-otago | 13.1 °C | 697 | 1115 | 484 (GS 298) | Cfb | CHELSA 693 / 1113 / 474 mm, agrees | 605 / 963 / 981 mm |

TerraClimate and CHELSA are independent products, built differently and on different grids, yet they agree within about 3 %. The earlier single-point ERA5 values were unreliable: precipitation came from a ~28 km cell, and the climate point fell outside the vineyards. They are kept in `meta.json` only as a comparison.

Monthly methods give slightly lower GDD than daily data in the shoulder months. Grid values (1–4 km) also cannot capture slope microclimates; steep south-facing Mosel sites are warmer than the cell average.

## Vineyards and terrain
| Tile | OSM parcels | Vineyard altitude p10–p90 (m) | Vineyard slope | Main aspect | Raster area (ha, all-touched) | Appellation altitude (m) | SoilGrids top-2 |
|---|---|---|---|---|---|---|---|
| de-mosel | 10250 | 115–258 (mean 182) | 12.8° (p90 25.0°) | W | 16,280 | 56–677 | Cambisols 88.5%, Luvisols 11.2% |
| pt-douro | 10659 | 169–585 (mean 383) | 14.5° (p90 24.9°) | S | 71,279 | 45–1405 | Cambisols 92.7%, Luvisols 7.2% |
| nz-central-otago | 273 | 199–356 (mean 260) | 3.9° (p90 9.3°) | NE | 3,803 | 40–2770 | Cambisols 68.0%, Andosols 29.7% |

The raster area overstates the planted area, because every grid cell a parcel touches counts as vineyard. Do not quote it as vineyard area; official areas come from national registers in Phase 4.

## Expert review flags (lead wine authority)
1. **Mosel**
   - Climate is consistent with a cool valley: Winkler region I, Cfb.
   - Vineyard aspects lean S/SW/W, as expected. The 12.8° mean slope understates the famous steep sites, which a 60 m grid smooths.
2. **Douro**
   - Climate: Winkler region IV, Csa.
   - SoilGrids reports Cambisols and cannot see the terraced schist soils (socalcos, patamares). Region text must use geological and IVDP sources; SoilGrids is shown only as a labelled, modelled background layer.
3. **Central Otago**
   - Climate is now plausible for the vineyard basins: rain 484 mm, versus 981 mm from the earlier ERA5 point.
   - Two independent grids agree, but Winkler 697 still needs checking against station-based literature in Phase 4.
   - SoilGrids' 30 % Andosols is implausible on Otago schist and will be flagged in the UI as a model artefact.
4. **OSM completeness**
   - Varies by country: Mosel and Douro are well mapped. Central Otago has 273 parcels, so some vineyards are probably missing.
   - Each tile records the parcel count and OSM timestamp.

## Hosting decision (tiles)
- **App and web tiles: GitHub Pages on this public repo.** Same origin, so there are no CORS problems; free, and no new account.
  - Web-optimised tiles go to an orphan `gh-pages` branch that is force-pushed on deploy, so large binaries never pile up in git history.
  - Pages has a 1 GB site limit. Web tiles therefore get a compact form: shared tiles for nested appellations (for example, one Côte d'Or tile for all its villages and climats), ≤ 1024 px heightmaps and WebP imagery. The target is under 1 GB in total.
- **Full-resolution master tiles: GitHub Releases** (zip per country) as a durable, reproducible archive. Release assets do not send CORS headers, so the browser never fetches from them directly.
- **One manual step for the owner:** set *Settings → Pages → Source* to the `gh-pages` branch (or GitHub Actions). This session's API access cannot change Pages settings.

## Data not obtained / blocked
- **Vineyard parcels:** `overpass-api.de` and `download.geofabrik.de` intermittently reset connections from this network. The pipeline falls back to public Overpass mirrors of the same OSM database and records the endpoint used. The EEA CORINE service showed a "temporary disruption" page.
- **ERA5-Land:** no key-free route at scale (the CDS needs an account key; Open-Meteo's free tier allows ~6 regions/day). Replaced as primary by TerraClimate, which also matches the 1991–2020 period.
- **EU PGIs:** no boundaries yet (the Candiago dataset covers PDOs only); 438 regions still without a boundary.
