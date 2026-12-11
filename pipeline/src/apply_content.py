"""Merge reviewed expert content files (pipeline/content/<region-id>.json) into region records.

Content files are written and reviewed by the lead wine authority; every block carries its own sources. Run last in
the data build (after link_eu_grapes.py), because build_regions.py rewrites region records.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
REG = ROOT / "data" / "regions"


def main():
    n = 0
    for f in sorted((ROOT / "pipeline" / "content").glob("*.json")):
        c = json.loads(f.read_text())
        rf = REG / f"{c['region']}.json"
        if not rf.exists():
            print("no region for", f.name)
            continue
        r = json.loads(rf.read_text())
        for k in ("soil", "topography", "history", "highlights", "food", "sommelier"):
            if k in c:
                r[k] = c[k]
        if "climate" in c:
            r["climate"] = {"dataset": "Product specification (official reference values)", **c["climate"]}
        if "styles" in c:
            st = r.get("styles") or {}
            st["rules"] = {**st.get("rules", {}), **c["styles"].get("rules", {})}
            st["sources"] = (st.get("sources") or []) + [s for s in c["styles"]["sources"] if s not in (st.get("sources") or [])]
            r["styles"] = st
        comp = r["completeness"]
        comp["phase"] = "partial"
        comp["expert_reviewed"] = True
        comp["reviewed_on"] = c["reviewed"]["on"]
        comp["missing"] = c.get("missing", [])
        rf.write_text(json.dumps(r, ensure_ascii=False, indent=1))
        n += 1
    print("content applied to", n, "regions")


if __name__ == "__main__":
    main()
