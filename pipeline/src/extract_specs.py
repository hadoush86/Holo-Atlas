"""Extract sourced facts from downloaded product specifications (pipeline/raw/specs) into region records.

France (cahiers des charges):
  - creation: "initialement reconnue par le décret du <date>" -> classification.year_created (with the date);
  - specification version: "homologué par le décret n° ... du <date>" -> classification.spec_version.
Only exact pattern matches are used; anything else stays null with a note. Run after build_fr_boundaries.py.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPECS = ROOT / "pipeline" / "raw" / "specs"
REG = ROOT / "data" / "regions"
MONTHS = "janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre"
DATE = rf"(\d{{1,2}}(?:er)?\s+(?:{MONTHS})\s+(\d{{4}}))"
RE_CREATED = re.compile(rf"initialement\s+reconnue?s?\s+par\s+(?:le\s+)?d[ée]cret\s+du\s+{DATE}", re.I)
RE_VERSION = re.compile(rf"homologu[ée]e?\s+par\s+(?:le\s+)?d[ée]cret\s+n°\s*([\d-]+)\s+du\s+{DATE}", re.I)


def main():
    by_reg = {}
    for f in REG.glob("*.json"):
        if f.name == "index.json":
            continue
        r = json.loads(f.read_text())
        c = r["classification"]
        for k in [c.get("register_id")] + c.get("other_register_ids", []):
            if k:
                by_reg[k] = f
    found_c = found_v = 0
    for meta_f in sorted(SPECS.glob("PDO-FR-*.json")):
        meta = json.loads(meta_f.read_text())
        rf = by_reg.get(meta["fileName"])
        spec = next((d for d in meta["docs"] if d["kind"] == "spec" and d.get("text_file")), None)
        if not rf or not spec:
            continue
        text = re.sub(r"\s+", " ", (SPECS / spec["text_file"]).read_text())
        src = {"url": spec["url"], "title": f"Cahier des charges ({meta['fileName']}, eAmbrosia attachment {spec['uri']})",
               "publisher": "INAO / Ministère de l'Agriculture, via European Commission eAmbrosia", "accessed": spec["accessed"],
               "tier": "official"}
        r = json.loads(rf.read_text())
        cl = r["classification"]
        m = RE_CREATED.search(text)
        if m:
            cl["year_created"] = {"value": int(m.group(2)), "unit": "year", "sources": [src],
                                  "note": f"AOC initially recognised by decree of {m.group(1)} (cahier des charges, chapter I)"}
            found_c += 1
        v = RE_VERSION.search(text)
        if v:
            cl["spec_version"] = {"text": f"Cahier des charges homologated by decree n° {v.group(1)} of {v.group(2)}",
                                  "year": int(v.group(3)), "sources": [src],
                                  "note": "Later amendments may exist; check the publications listed in eAmbrosia."}
            found_v += 1
        rf.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(f"France: creation decree found {found_c}, specification version found {found_v}")


if __name__ == "__main__":
    main()
