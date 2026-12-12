"""France: premier cru and grand cru climats named as such, and the full Chablis premier cru climat list.

INAO's delimitation and register name these "dénominations géographiques complémentaires" (DGC) in full, e.g.
"Chablis premier cru Vaucoupin". Where that official name says premier cru or grand cru, the record gets
classification.national_tier "Premier cru climat" / "Grand cru climat" (the legal term stays in `level`).
The Chablis premier cru page lists all climats from INAO's product register (pipeline/config/fr_inao.json).
Run after build_fr_boundaries.py.
"""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "data/regions"
CFG = json.loads((ROOT / "pipeline/config/fr_inao.json").read_text())
ACCESSED = "2026-12-12"
INAO_PUB = "Institut national de l'origine et de la qualité (INAO), Licence Ouverte / etalab-2.0"


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def main():
    n = {"Premier cru climat": 0, "Grand cru climat": 0}
    for f in sorted(REG.glob("fr-*.json")):
        raw = f.read_text()
        r = json.loads(raw)
        cl = r.get("classification") or {}
        if "DGC" not in (cl.get("level") or ""):
            continue
        name = r["name"].get("local") or ""
        tier = ("Premier cru climat" if re.search(r"\bpremier cru\b", name, re.I) and name.lower() != "chablis premier cru"
                else "Premier cru" if name.lower() == "chablis premier cru"
                else "Grand cru climat" if re.search(r"\bgrand cru\b", name, re.I) else None)
        changed = False
        if tier and cl.get("national_tier") != tier:
            cl["national_tier"] = tier
            cl["tier_note"] = ("Named as such in INAO's official name for it; legally a dénomination géographique "
                               "complémentaire (DGC) of its AOC.")
            changed = True
        if tier in n:
            n[tier] += 1
        if r["id"] == "fr-chablis-premier-cru":
            have = {p.stem for p in REG.glob("fr-chablis-premier-cru-*.json")}
            cl["climats"] = [{"name": c["name"], "inao": c["inao"],
                              **({"region": f"fr-chablis-premier-cru-{slug(c['name'])}"} if f"fr-chablis-premier-cru-{slug(c['name'])}" in have else {})}
                             for c in sorted(CFG["chablis_premier_cru_climats"], key=lambda c: slug(c["name"]))]
            cl["climats_sources"] = [{"url": "https://www.inao.gouv.fr/rechercher-un-produit?search_api_fulltext=Chablis%20premier%20cru",
                                      "title": "INAO product register: Chablis premier cru and its climats", "publisher": INAO_PUB,
                                      "accessed": ACCESSED, "tier": "official",
                                      "note": "40 climats listed as products in their own right; boundaries are shown only where INAO's delimitation has a separate parcel layer"}]
            changed = True
        chk = CFG["spelling_checks"].get(r["id"])
        if chk:
            cl["name_check"] = (f"Spelling checked on {ACCESSED}: INAO writes \"{chk['as_written']}\", so the name is kept as INAO writes it.")
            cl["name_check_source"] = {"url": chk["inao"], "title": f"INAO product register: {chk['as_written']}", "publisher": INAO_PUB,
                                       "accessed": ACCESSED, "tier": "official"}
            changed = True
        if changed:
            r["classification"] = cl
            f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
    print("fr_tiers:", n)


if __name__ == "__main__":
    main()
