# Terroir Atlas

Mobile-first web app showing the world's wine-producing countries and regions on real 3D terrain
(Sentinel-2 true colour over Copernicus DEM), with sourced data on grapes, soils, climate and wine law.

**Excluded by project rule:** United States, Spain, Australia and Israel (all states, regions and territories). Grapes that
originate there still appear in the grape encyclopedia with their true origin.

## Layout
- `schema/`: JSON Schemas (country, region, grape, sommelier layer, terrain tile meta). Every fact group needs `sources[]`.
- `pipeline/`: Python offline pipeline (`python3 -m venv .venv && .venv/bin/pip install -r pipeline/requirements.txt`)
  - `src/fetch_*`: download official registers and statistics into `pipeline/raw/`
  - `src/build_*`: build `data/` from raw inputs
  - `checks/run_checks.py`: schema, coverage, exclusion and cross-link checks (exit 1 on failure)
  - `coverage_report.md`: OIV-based country coverage (build fails on any missing country)
  - `expert_review.md`: wine-authority checklist required before any record is marked complete
- `data/`: baked static data used by the app.

## Rebuild (Phase 1)
```
NODE_PATH=$(npm root -g) node pipeline/src/fetch_oiv.js      # OIV export via headless Chromium
.venv/bin/python pipeline/src/fetch_eambrosia.py
.venv/bin/python pipeline/src/fetch_national_registers.py
.venv/bin/python pipeline/src/fetch_country_names.py
.venv/bin/python pipeline/src/fetch_grapes_vivc.py          # ~30 min, 1 req/s, cached
.venv/bin/python pipeline/src/build_countries.py
.venv/bin/python pipeline/src/build_regions.py
.venv/bin/python pipeline/src/build_grapes.py
.venv/bin/python pipeline/checks/run_checks.py
```
Natural Earth admin-0 (10m) must be unzipped into `pipeline/raw/ne/` for `build_countries.py`.

## Boundaries and terrain bake (Phase 2)
```
.venv/bin/python pipeline/src/build_boundaries.py           # EU PDOs (Candiago et al. 2022) + NZ (IPONZ official)
.venv/bin/python pipeline/src/bake.py de-mosel               # one region tile -> data/tiles/<id>/
.venv/bin/python pipeline/src/preview.py de-mosel            # QA preview images
```
Tile files: `height.png` (16-bit, decimetres above `base_dm`), `image.jpg` (Sentinel-2 L2A median composite),
`soil.png` (SoilGrids WRB), `mask.png` (appellation), `meta.json` (bounds, CRS, stats, climate, sources).
Stages are cached in `pipeline/raw/bakecache/<id>/`; `--redo imagery,climate` recomputes selected stages.

## Data credits
- OIV statistical database; European Commission eAmbrosia; IPONZ (NZ GI register and boundary data); VIVC (JKI Geilweilerhof).
- EU wine PDO boundaries: Candiago, Tscholl, Bassani, Fraga & Egarter Vigl (2022), *Sci Data* 9:394, figshare CC0.
- Copernicus DEM GLO-30/GLO-90 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under
  COPERNICUS by the European Union and ESA (AWS Open Data).
- Contains modified Copernicus Sentinel data (Sentinel-2 L2A, Earth Search STAC by Element 84).
- ISRIC SoilGrids 2.0 (CC BY 4.0), Poggio et al. 2021.
- Climate: ERA5-Land and ERA5 (Copernicus Climate Change Service) via Open-Meteo.com (CC BY 4.0).
- Eurostat GISCO country boundaries (© EuroGeographics for administrative boundaries); Wikidata (CC0); Natural Earth.
