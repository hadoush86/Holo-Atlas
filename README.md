# Terroir Atlas

Mobile-first web app showing the world's wine-producing countries and regions on real 3D terrain
(Sentinel-2 true colour over Copernicus DEM), with sourced data on grapes, soils, climate and wine law.

**Excluded by project rule:** United States, Spain and Australia (all states, regions and territories). Grapes that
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

## Data credits
OIV statistical database; European Commission eAmbrosia; IPONZ (NZ GI register); VIVC (JKI Geilweilerhof);
Wikidata (CC0); Natural Earth (public domain). Terrain/imagery/soil/climate credits are added with the Phase 2 bake.
