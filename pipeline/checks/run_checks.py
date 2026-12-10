"""Data checks for Terroir Atlas. Exit code 1 on any failure.

1. Schema: every JSON in data/ validates against its schema; every fact group has sources (enforced by schema).
2. Coverage: data/countries.json contains every in-scope country (rebuilt by build_countries.py; it fails the build
   itself if anything is missing) and no record anywhere has an excluded country (US, ES, AU or their territories).
3. Grape cross-links (region -> grape and grape -> region) once grapes/regions carry links.
4. Boundary containment: added in Phase 2 when boundaries are baked.
"""
import json
import pathlib
import sys

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schema"
DATA = ROOT / "data"
CFG = yaml.safe_load((ROOT / "pipeline" / "config" / "countries.yaml").read_text())
EXCLUDED = set(CFG["excluded"]) | set(CFG["excluded_territories"])

registry = Registry()
schemas = {}
for f in SCHEMA.glob("*.schema.json"):
    s = json.loads(f.read_text())
    schemas[f.name] = s
    registry = registry.with_resource(f.name, Resource.from_contents(s))
    registry = registry.with_resource(s["$id"], Resource.from_contents(s))


def validator(name):
    return Draft202012Validator(schemas[name], registry=registry)


def main():
    fails, report = [], []

    # 1. schema
    cv = validator("country.schema.json")
    countries = json.loads((DATA / "countries.json").read_text())
    n_err = 0
    for c in countries:
        for e in cv.iter_errors(c):
            n_err += 1
            fails.append(f"country {c.get('iso2')}: {e.message[:200]} at {list(e.path)}")
    report.append(f"[schema] countries: {len(countries)} records, {n_err} errors")

    rv = validator("region.schema.json")
    regions, n_err = [], 0
    for f in sorted((DATA / "regions").glob("*.json")):
        if f.name == "index.json":
            continue
        r = json.loads(f.read_text())
        regions.append(r)
        for e in rv.iter_errors(r):
            n_err += 1
            if n_err < 30:
                fails.append(f"region {f.name}: {e.message[:200]} at {list(e.path)}")
        if r["id"] + ".json" != f.name:
            fails.append(f"region {f.name}: id mismatch {r['id']}")
    report.append(f"[schema] regions: {len(regions)} records, {n_err} errors")

    gv = validator("grape.schema.json")
    grapes, n_err = [], 0
    gdir = DATA / "grapes"
    for f in sorted(gdir.glob("*.json")) if gdir.exists() else []:
        if f.name == "index.json":
            continue
        g = json.loads(f.read_text())
        grapes.append(g)
        for e in gv.iter_errors(g):
            n_err += 1
            if n_err < 30:
                fails.append(f"grape {f.name}: {e.message[:200]} at {list(e.path)}")
    report.append(f"[schema] grapes: {len(grapes)} records, {n_err} errors")

    # 2. coverage / exclusions
    bad = [c["iso2"] for c in countries if c["iso2"] in EXCLUDED]
    bad += [r["id"] for r in regions if r["country"] in EXCLUDED or set(r["classification"].get("cross_border", [])) & EXCLUDED]
    if bad:
        fails.append(f"excluded-country records present: {bad}")
    cov = (ROOT / "pipeline" / "coverage_report.md").read_text()
    if "**Check: PASS**" not in cov:
        fails.append("coverage_report.md does not report PASS")
    ids = {c["iso2"] for c in countries}
    orphan = sorted({r["country"] for r in regions} - ids)
    if orphan:
        fails.append(f"regions reference countries not in countries.json: {orphan}")
    report.append(f"[coverage] excluded-country records: {len(bad)}; coverage report PASS: {'**Check: PASS**' in cov}; "
                  f"region countries missing from country list: {orphan}")

    # 3. grape cross-links
    gids = {g["id"] for g in grapes}
    rids = {r["id"] for r in regions}
    missing_g, missing_back = [], []
    for r in regions:
        for k in ("principal", "secondary"):
            for gid in r.get("grapes", {}).get(k, []):
                if gid not in gids:
                    missing_g.append((r["id"], gid))
    for g in grapes:
        for rid in g.get("regions", []):
            if rid not in rids:
                missing_back.append((g["id"], rid))
    if missing_g or missing_back:
        fails.append(f"grape cross-links broken: {missing_g[:10]} {missing_back[:10]}")
    linked = sum(1 for r in regions if r.get("grapes"))
    report.append(f"[crosslink] regions with grape lists: {linked} (filled in Phase 4); broken links: {len(missing_g) + len(missing_back)}")

    # 4. boundaries
    report.append("[boundary] not yet applicable: no boundaries baked (Phase 2)")

    print("\n".join(report))
    if fails:
        print("\nFAILURES:")
        print("\n".join(fails[:60]))
        sys.exit(1)
    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
