#!/usr/bin/env bash
# Rebuild all derived data in the required order (raw downloads must already exist; see README).
# build_regions.py rewrites every region file, so every later step must run after it.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY pipeline/src/build_countries.py
$PY pipeline/src/build_regions.py          # EU eAmbrosia + NZ IPONZ + UK register (third countries)
$PY pipeline/src/build_boundaries.py       # EU PDO municipal reconstruction + NZ official
$PY pipeline/src/boundary_overrides.py      # boundary decisions (pipeline/config/boundary_overrides.json)
$PY pipeline/src/build_fr_boundaries.py    # France: official INAO parcel delimitation (+ DGC children)
$PY pipeline/src/fr_tiers.py              # France: premier/grand cru climat tier, Chablis climat list (INAO register)
$PY pipeline/src/it_tiers.py              # Italy: DOCG / DOC tier (MASAF list of DOP wines)
$PY pipeline/src/pt_tiers.py              # Portugal: DOC for every PDO (IVV glossary)
$PY pipeline/src/at_dac.py                # Austria: the 18 DAC areas (DAC regulations in force, RIS)
$PY pipeline/src/cl_terms.py              # Chile: label terms Andes / Entre Cordilleras / Costa (Decreto 464 art. 5 bis)
$PY pipeline/src/extract_specs.py          # sourced facts from product specifications (creation decree, spec version)
$PY pipeline/src/build_grapes.py
$PY pipeline/src/link_eu_grapes.py --verify  # permitted grapes + rules (homonyms checked in VIVC, curated names applied)
$PY pipeline/src/build_grapes.py           # again: adds region back-links and appellation-named grapes
$PY pipeline/src/ge_styles.py             # Georgia: wine types, sugar, yields (NWA specs + UK GI register)
$PY pipeline/src/fr_cahier_rules.py        # France: base/ceiling yields, grape roles, irrigation (cahiers; fetch_fr_cahiers.py first)
$PY pipeline/src/rule_notes.py            # conditions on yields and density from single documents
$PY pipeline/src/apply_content.py           # reviewed expert content (pipeline/content/*.json)
$PY pipeline/src/plan_tiles.py
$PY pipeline/src/build_web.py
$PY pipeline/checks/run_checks.py
