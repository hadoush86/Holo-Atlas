"""Audit item 7 / E3: keep the grape names the product specification itself uses.

For each EU PDO, the variety names in its specification (as extracted by Candiago et al. 2022, PDO_EU_id.csv) are
matched to the VIVC variety the pipeline already resolved them to (eu_variety_resolution.json), and written to the
region record as grapes.spec_names {vivc slug: name as in the specification, colour code dropped}. The app then
shows the specification's name first and the international (VIVC display) name after it. Nothing is added to the
permitted list itself; a name is only kept when it resolves to a variety that is already on that list.
Run: python pipeline/src/spec_grape_names.py
"""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG, GR = ROOT / "data/regions", ROOT / "data/grapes"
RAW = ROOT / "pipeline/raw"


def main():
    res = json.loads((RAW / "eu_variety_resolution.json").read_text())
    vivc2slug = {}
    for p in GR.glob("*.json"):
        g = json.loads(p.read_text())
        if isinstance(g, dict) and g.get("vivc"):
            vivc2slug[g["vivc"]] = p.stem
    spec = {}
    with open(RAW / "eu_pdo/PDO_EU_id.csv", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            names = [n.strip() for k in ("Varieties_OIV", "Varieties_Other") for n in (row[k] or "").split("/") if n.strip() and n.strip() != "na"]
            spec[row["PDOid"]] = names
    n_reg = n_names = 0
    for p in sorted(REG.glob("*.json")):
        r = json.loads(p.read_text())
        if not isinstance(r, dict) or not r.get("grapes"):
            continue
        m = re.match(r"(PDO-[A-Z]{2}-[A-Z0-9]+)", r["classification"].get("register_id") or "")
        names = spec.get(m.group(1)) if m else None
        if not names:
            continue
        permitted = set(r["grapes"].get("permitted") or [])
        out = {}
        for nm in names:
            v = (res.get(nm) or {}).get("vivc")
            slug = vivc2slug.get(v)
            if slug in permitted and slug not in out:
                out[slug] = re.sub(r"\s+(B|N|Rs|Rg|G|Gr|R|BL|RS)$", "", nm)
        if out and r["grapes"].get("spec_names") != out:
            r["grapes"]["spec_names"] = out
            r["grapes"]["spec_names_source"] = "Variety names as written in the product specification (Candiago et al. 2022, PDO_EU_id.csv, from eAmbrosia)"
            p.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
            n_reg += 1; n_names += len(out)
    print("regions with specification grape names:", n_reg, "names:", n_names)


if __name__ == "__main__":
    main()
