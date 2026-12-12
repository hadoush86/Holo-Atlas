"""Brazil: permitted grapes of the 13 wine GIs from their INPI Cadernos de Especificações Técnicas.
The lists and name mappings are in pipeline/raw/br_inpi/cadernos/varieties.json (transcribed by hand from the
PDFs, OCR for scanned ones). Usage: .venv/bin/python pipeline/src/br_grapes.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V = json.loads((ROOT / "pipeline/raw/br_inpi/cadernos/varieties.json").read_text())
for rid, d in V["regions"].items():
    f = ROOT / "data/regions" / f"{rid}.json"
    r = json.loads(f.read_text())
    ok, bad = [], []
    for n in d["varieties"]:
        m = V["mapping"][n]
        (ok.append(m["grape"]) if m["grape"] else bad.append({"name": n, "why": m["why"]}))
    r["grapes"] = {"permitted": list(dict.fromkeys(ok)), "unresolved": bad,
                   "note": f"Authorised varieties, {d['article']} of the Caderno de Especificações Técnicas. The regulatory "
                           "council can authorise further varieties experimentally.",
                   "sources": [{"url": d["url"], "title": f"Caderno de Especificações Técnicas, {d['article']} (authorised varieties)",
                                "publisher": "INPI, Instituto Nacional da Propriedade Industrial (Brazil)", "accessed": "2026-12-12",
                                "tier": "official", "note": "Text in pipeline/raw/br_inpi/cadernos/" + rid + ".txt (OCR for scanned files)."}]}
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
    print(rid, len(ok), "matched,", len(bad), "unmatched")
