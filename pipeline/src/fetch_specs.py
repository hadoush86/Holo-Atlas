"""Download product specifications and single documents for registered EU wine GIs (eAmbrosia attachments API),
and extract their text. Resumable; 1 request/second.

Options: --sd-only downloads only the single documents (what official_texts.py needs);
--missing-translations skips GIs that already have a translation in pipeline/raw/specs_en/;
--shard i/n takes every n-th GI starting at i (run n processes side by side).

Writes pipeline/raw/specs/<fileName>.json: {fileName, id, docs:[{kind, title, uri, url, accessed, pages, text_file}],
publications:[...]} and the extracted text as <fileName>_<kind><n>.txt.
"""
import io
import json
import pathlib
import sys
import time

import pdfplumber
import requests

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw"
OUT = RAW / "specs"
OUT.mkdir(parents=True, exist_ok=True)
API = "https://ec.europa.eu/geographical-indications-register/eambrosia-public-api/api"
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
TODAY = time.strftime("%Y-%m-%d")
EXCL = {"es", "us", "au"}


def get(url, **kw):
    for attempt in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=180, **kw)
            if r.status_code in (200, 202):
                return r
        except requests.RequestException:
            pass
        time.sleep(5 * (attempt + 1))
    return None


def text_of(pdf_bytes):
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            return len(pdf.pages), "\n".join((p.extract_text() or "") for p in pdf.pages)
    except Exception as e:  # scanned or malformed PDFs: record, do not guess
        return 0, f"[text extraction failed: {type(e).__name__}]"


def main():
    d = json.loads((RAW / "eambrosia_wine.json").read_text())["results"]
    todo = [r for r in d if r["status"] == "Registered" and not set((r["countryId"] or "").split(",")) & EXCL]
    sd_only = "--sd-only" in sys.argv
    if "--missing-translations" in sys.argv:
        have = {p.stem for p in (RAW / "specs_en").glob("*.json")}
        todo = [r for r in todo if r["fileName"] not in have]
    if "--shard" in sys.argv:
        i, n_sh = map(int, sys.argv[sys.argv.index("--shard") + 1].split("/"))
        todo = todo[i::n_sh]
    print("registered wine GIs:", len(todo), flush=True)
    for n, r in enumerate(todo):
        f = OUT / f"{r['fileName']}.json"
        if f.exists():
            continue
        det = get(f"{API}/gi-applications/id/{r['id']}", params={"lang": "en"})
        time.sleep(1)
        if det is None:
            print("detail failed", r["fileName"], flush=True)
            continue
        det = det.json()
        docs = []
        for kind, lst in (("spec", [] if sd_only else det.get("productSpecifications") or []), ("sd", det.get("singleDocTechFile") or [])):
            for k, att in enumerate(lst):
                url = f"{API}/v1/attachments/{att['uri']}"
                resp = get(url)
                time.sleep(1)
                if resp is None or not resp.content.startswith(b"%PDF"):
                    docs.append({"kind": kind, "title": att.get("text"), "uri": att["uri"], "url": url, "error": "download failed or not a PDF"})
                    continue
                pages, txt = text_of(resp.content)
                tf = OUT / f"{r['fileName']}_{kind}{k}.txt"
                tf.write_text(txt)
                docs.append({"kind": kind, "title": att.get("text"), "uri": att["uri"], "url": url, "accessed": TODAY,
                             "pages": pages, "text_file": tf.name, "chars": len(txt)})
        f.write_text(json.dumps({"fileName": r["fileName"], "id": r["id"], "name": r["protectedName"], "docs": docs,
                                 "publications": det.get("publications") or [], "spec_link": det.get("productSpecificationLink")},
                                ensure_ascii=False, indent=1))
        if n % 25 == 0:
            print(n, r["fileName"], [x.get("chars") for x in docs], flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
