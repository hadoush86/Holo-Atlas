"""Download French PDO cahiers des charges from eAmbrosia (attachments API) into pipeline/raw/fr_cahiers (gitignored). Usage: fetch_fr_cahiers.py [i/n]"""
import io, json, pathlib, sys, time
import pdfplumber, requests
ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'pipeline/raw/fr_cahiers'
OUT.mkdir(parents=True, exist_ok=True)
API = "https://ec.europa.eu/geographical-indications-register/eambrosia-public-api/api"
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
TODAY = time.strftime("%Y-%m-%d")
def get(url, **kw):
    for a in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=180, **kw)
            if r.status_code in (200, 202): return r
        except requests.RequestException: pass
        time.sleep(5 * (a + 1))
d = json.loads((ROOT / "pipeline/raw/eambrosia_wine.json").read_text())["results"]
todo = [r for r in d if r["status"] == "Registered" and r["fileName"].startswith("PDO-FR")]
i, n = map(int, sys.argv[1].split('/')) if len(sys.argv) > 1 else (0, 1)
todo = todo[i::n]
print("todo", len(todo), flush=True)
for k, r in enumerate(todo):
    f = OUT / f"{r['fileName']}.json"
    if f.exists(): continue
    det = get(f"{API}/gi-applications/id/{r['id']}", params={"lang": "en"}); time.sleep(0.7)
    if det is None: print("detail failed", r["fileName"], flush=True); continue
    det = det.json(); docs = []
    for j, att in enumerate(det.get("productSpecifications") or []):
        url = f"{API}/v1/attachments/{att['uri']}"
        resp = get(url); time.sleep(0.7)
        if resp is None or not resp.content.startswith(b"%PDF"):
            docs.append({"title": att.get("text"), "uri": att["uri"], "url": url, "error": "not a PDF"}); continue
        try:
            with pdfplumber.open(io.BytesIO(resp.content)) as pdf:
                txt = "\n".join((p.extract_text() or "") for p in pdf.pages); pages = len(pdf.pages)
        except Exception as e:
            txt = f"[text extraction failed: {type(e).__name__}]"; pages = 0
        tf = OUT / f"{r['fileName']}_spec{j}.txt"; tf.write_text(txt)
        docs.append({"title": att.get("text"), "uri": att["uri"], "url": url, "accessed": TODAY, "pages": pages, "text_file": tf.name, "chars": len(txt)})
    f.write_text(json.dumps({"fileName": r["fileName"], "id": r["id"], "name": r["protectedName"], "docs": docs}, ensure_ascii=False, indent=1))
    if k % 20 == 0: print(k, r["fileName"], [x.get("chars") for x in docs], flush=True)
print("done", flush=True)
