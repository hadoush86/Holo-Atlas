"""Italy: national tier (DOCG or DOC) for each DOP, from MASAF's official alphabetical list of Italian DOP wines,
matched by eAmbrosia file number. Sets classification.national_tier, tier_note and national_tier_source.
The list is pipeline/raw/masaf/elenco_vini_dop.pdf (text in elenco_vini_dop.txt). Keeps each file's trailing newline."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
TXT = ROOT / "pipeline/raw/masaf/elenco_vini_dop.txt"
SRC = {"url": "https://www.masaf.gov.it/flex/cm/pages/ServeBLOB.php/L/IT/IDPagina/4625",
       "title": "Elenco alfabetico dei vini DOP italiani (Elenchi e disciplinari vini DOP e IGP)",
       "publisher": "Ministero dell'agricoltura, della sovranità alimentare e delle foreste (MASAF); texts under CC BY 3.0 IT / 4.0 per the site's legal notes",
       "accessed": "2026-12-12", "tier": "official",
       "note": "Column 'Menzione tradizionale' (DOCG or DOC) matched to the record by eAmbrosia file number. PDF kept as pipeline/raw/masaf/elenco_vini_dop.pdf."}
NOTE = {"DOCG": "Denominazione di origine controllata e garantita, Italy's top tier; registered in the EU as a PDO.",
        "DOC": "Denominazione di origine controllata; registered in the EU as a PDO."}

tier = {f: t for t, f in re.findall(r"\b(DOCG|DOC)\s+(PDO-IT-[A-Z0-9]+)", TXT.read_text())}
n = 0
for f in sorted((ROOT / "data/regions").glob("it-*.json")):
    raw = f.read_text()
    r = json.loads(raw)
    cl = r["classification"]
    rid = cl.get("register_id") or ""
    t = tier.get(rid)
    if not t and re.fullmatch(r"PDO-IT-0\d{4}", rid):  # newer eAmbrosia numbering (e.g. 01896 for A1896): accept only if the list
        alt = "PDO-IT-A" + rid[-4:]                           # names the same wine on that line
        line = next((l for l in TXT.read_text().splitlines() if alt in l), "")
        if alt in tier and r["name"]["local"].lower() in line.lower():
            t = tier[alt]
    if not t:
        continue
    cl["national_tier"], cl["tier_note"], cl["national_tier_source"] = t, NOTE[t], SRC
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""))
    n += 1
print("Italian tiers:", n, "of", len(tier), "listed DOPs;", sum(1 for v in tier.values() if v == "DOCG"), "DOCG")
