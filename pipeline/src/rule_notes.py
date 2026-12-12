"""Add conditions to key rules (base vs ceiling yields, density conditions) from pipeline/config/rule_notes.json.
Sets styles.rules.note and adds the cited single document to styles.sources. Keeps each file's trailing newline."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
cfg = json.loads((ROOT / "pipeline/config/rule_notes.json").read_text())
n = 0
for rid, e in cfg.items():
    if rid.startswith("_"):
        continue
    f = ROOT / "data/regions" / f"{rid}.json"
    raw = f.read_text()
    r = json.loads(raw)
    st = r.setdefault("styles", {})
    st.setdefault("rules", {})["note"] = e["note"]
    srcs = st.setdefault("sources", [])
    srcs[:] = [s for s in srcs if s.get("url") != e["source"]["url"]] + [e["source"]]
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""))
    n += 1
print("rule notes:", n)
