"""France: official parcel-level AOC delimitation from INAO (Licence Ouverte), replacing municipal reconstructions.

Source: "Délimitation Parcellaire des AOC Viticoles de l'INAO", data.gouv.fr (fr-lo), file 2026-11-30.
Each feature = one appellation (app) or complementary geographical denomination (denom) in one commune, as delimited
parcels. We dissolve per appellation and per denomination:
  - appellation -> boundary of the matching fr-* region (eAmbrosia record), tier "official", resolution "parcel";
  - 'dénomination géographique complémentaire' -> new child region under its appellation (source INAO).
Unmatched INAO appellations and French eAmbrosia records without an INAO match are listed in
pipeline/fr_boundary_report.md (never guessed).
Run after build_regions.py and build_boundaries.py.
"""
import json
import pathlib
import re
import time
import warnings
from collections import defaultdict

import fiona
import shapely
from pyproj import Transformer
from shapely.geometry import mapping, shape
from shapely.ops import transform, unary_union
from unidecode import unidecode

warnings.filterwarnings("ignore", category=DeprecationWarning)
ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REG = DATA / "regions"
SHP = ROOT / "pipeline" / "raw" / "inao" / "2026-11-30_delim-parcellaire-aoc-shp.shp"
TODAY = time.strftime("%Y-%m-%d")
SRC = {"url": "https://www.data.gouv.fr/datasets/delimitation-parcellaire-des-aoc-viticoles-de-linao",
       "title": "Délimitation Parcellaire des AOC Viticoles de l'INAO (file 2026-11-30)",
       "publisher": "Institut national de l'origine et de la qualité (INAO), Licence Ouverte / Open Licence", "accessed": TODAY,
       "tier": "official"}


def key(s):
    s = unidecode(s or "").lower().replace("œ", "oe")
    s = re.sub(r"\b(aoc|aop|ou|et)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unidecode(s).lower()).strip("-")


def write(path, geom, props):
    g = shapely.make_valid(geom.simplify(0.00008, preserve_topology=True))
    try:
        g = shapely.set_precision(g, 1e-5)
    except shapely.errors.GEOSException:
        # rare topology failure: round coordinates directly, then repair
        g = shapely.make_valid(shapely.transform(g, lambda xy: xy.round(5)))
    if not g.is_valid:
        g = shapely.make_valid(g)
    if g.geom_type == "GeometryCollection":
        g = unary_union([x for x in g.geoms if x.geom_type in ("Polygon", "MultiPolygon")])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": props,
                                                                         "geometry": mapping(g)}]}, separators=(",", ":")))
    return g


def location(g, rel, note):
    c = g.representative_point()
    return {"boundary_file": rel, "boundary_source_tier": "official", "approx": False, "resolution": "parcel",
            "centroid": [round(c.x, 5), round(c.y, 5)], "bbox": [round(x, 5) for x in g.bounds], "sources": [SRC],
            "boundary_note": note}


def main():
    tf = Transformer.from_crs("EPSG:2154", "EPSG:4326", always_xy=True).transform
    apps, denoms, app_of_denom, cats = defaultdict(list), defaultdict(list), {}, {}
    with fiona.open(SHP) as src:
        for f in src:
            p = f["properties"]
            if p["type_prod"] != "Vins" or f["geometry"] is None:
                continue
            g = shape(f["geometry"])
            if p["type_denom"] == "appellation":
                apps[p["app"]].append(g)
                cats[p["app"]] = p["categorie"]
            else:
                denoms[p["denom"]].append(g)
                app_of_denom[p["denom"]] = p["app"]
    print("INAO appellations:", len(apps), "complementary denominations:", len(denoms), flush=True)
    regs = {f.stem: json.loads(f.read_text()) for f in REG.glob("fr-*.json")}
    # idempotent: drop children created by an earlier run of this script
    stale = [k for k, r in regs.items() if r["classification"]["level"].startswith("Dénomination géographique complémentaire")]
    for k in stale:
        (REG / f"{k}.json").unlink()
        del regs[k]
    for r in regs.values():
        r["children"] = [c for c in r.get("children", []) if c not in stale]
    by_key = defaultdict(list)
    for rid, r in regs.items():
        for n in [r["name"]["local"], *(r["name"].get("alt") or [])]:
            by_key[key(n)].append(rid)
    matched, unmatched, app_rid = 0, [], {}
    for app, gs in sorted(apps.items()):
        cands = []
        for alt in [app] + re.split(r"\s+ou\s+", app):   # INAO lists alternatives: "Hermitage ou Ermitage ..."
            cands += [c for c in by_key.get(key(alt), []) if c not in cands]
        cands = sorted(cands, key=lambda x: regs[x]["classification"]["eu_type"] != "PDO")  # prefer the PDO record
        if not cands:
            unmatched.append(app)
            continue
        rid = cands[0]
        # The AOC's production area includes the parcels of its complementary geographical names: INAO publishes
        # some of those parcels only under the denomination (e.g. Côtes du Roussillon Villages Les Aspres).
        own_denoms = [g for d, dg in denoms.items() if app_of_denom[d] == app for g in dg]
        geom = transform(tf, unary_union(gs + own_denoms).buffer(0))
        rel = f"boundaries/fr/{rid}.geojson"
        g = write(DATA / rel, geom, {"id": rid, "inao_app": app, "source": "INAO parcel delimitation"})
        r = regs[rid]
        r["location"] = location(g, rel, "Official INAO parcel-level delimitation (areas where the AOC may be produced), "
                                         "dissolved from the published parcels.")
        r["classification"]["level"] = "AOC/AOP"
        r["classification"]["status_note"] = (r["classification"].get("status_note", "") + "; " if r["classification"].get("status_note") else "") + \
            f"INAO categories: {cats.get(app)}"
        app_rid[app] = rid
        matched += 1
    # complementary geographical denominations -> child regions
    kids = 0
    for d, gs in sorted(denoms.items()):
        parent = app_rid.get(app_of_denom[d])
        if not parent:
            continue
        cid = f"fr-{slug(d)}"
        if cid in regs:
            cid = f"{cid}-dgc"
        geom = transform(tf, unary_union(gs).buffer(0))
        rel = f"boundaries/fr/{cid}.geojson"
        g = write(DATA / rel, geom, {"id": cid, "inao_denom": d, "source": "INAO parcel delimitation"})
        rec = {"id": cid, "name": {"local": d}, "country": "FR", "parent": parent, "children": [],
               "classification": {"scheme": "French AOC (INAO)", "level": "Dénomination géographique complémentaire (DGC)",
                                  "eu_type": None, "register_id": f"INAO denom {d}", "status": "national_only",
                                  "year_created": {"value": None, "note": "Decree date to be sourced from the cahier des charges."},
                                  "governing_body": "INAO",
                                  "status_note": f"Complementary geographical name within the AOC {app_of_denom[d]}"},
               "identity_sources": [SRC],
               "location": location(g, rel, "Official INAO parcel-level delimitation of this complementary geographical name."),
               "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["all content groups"]}}
        regs[cid] = rec
        regs[parent].setdefault("children", [])
        if cid not in regs[parent]["children"]:
            regs[parent]["children"].append(cid)
        kids += 1
    no_inao = sorted(rid for rid, r in regs.items() if r["classification"].get("eu_type") == "PDO"
                     and rid not in app_rid.values() and r["classification"]["status"] == "registered")
    for rid, r in regs.items():
        (REG / f"{rid}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    rep = ["# France boundary report (INAO)", "", f"Generated {TODAY}.", "",
           f"- INAO wine appellations matched to eAmbrosia records: **{matched}** / {len(apps)}",
           f"- Complementary geographical denominations added as child regions: **{kids}**",
           f"- INAO appellations without an eAmbrosia name match: {len(unmatched)}", "",
           ", ".join(unmatched), "",
           f"- French registered PDOs without INAO geometry (keep the municipal reconstruction): {len(no_inao)}", "",
           ", ".join(no_inao), ""]
    (ROOT / "pipeline" / "fr_boundary_report.md").write_text("\n".join(rep))
    print(f"matched {matched}/{len(apps)}, DGC children {kids}, INAO unmatched {len(unmatched)}, PDO without INAO {len(no_inao)}")


if __name__ == "__main__":
    main()
