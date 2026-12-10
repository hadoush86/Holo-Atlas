"""Fetch official non-EU wine GI registers that publish machine-readable data.

- New Zealand: IPONZ Geographical Indications register (wine GIs located in NZ).
Outputs go to pipeline/raw/. Geometry is kept as GeoJSON (EPSG:4326).
"""
import html
import json
import pathlib
import re
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
TODAY = time.strftime("%Y-%m-%d")

NZ_REGISTER = "https://www.iponz.govt.nz/get-ip/geographical-indications/register/"


def _flat(t):
    t = re.sub(r"(?s)<(script|style).*?</\1>", "", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t))


def fetch_new_zealand():
    r = requests.get(NZ_REGISTER, params={"location": "nz"}, headers=UA, timeout=120)
    r.raise_for_status()
    t = _flat(r.text)
    t = t[t.find("Filtered results"):]
    pat = re.compile(r"(?P<name>[^|]+?) (?P<status>Registered by statute|Registered) "
                     r"(?P<kind>Enduring|Wine|Spirits|Other) (?P<loc>[^|]*?)IP Number: (?P<ip>\d+) "
                     r"Registered: (?P<date>\d{1,2} \w+ \d{4})(?: Has (?P<n>\d+) local)?")
    rows = []
    for m in pat.finditer(t):
        d = m.groupdict()
        name = re.sub(r"^.*?(View full details|More about enduring geographical indications|Filtered results) ", "",
                      d["name"]).strip()
        rows.append({"name": name, "ip_number": int(d["ip"]), "status": d["status"],
                     "kind": d["kind"], "location": d["loc"].strip(" ,") or None,
                     "registered": d["date"], "local_gi_count": int(d["n"]) if d["n"] else 0,
                     "url": f"{NZ_REGISTER}?IPNumber={d['ip']}"})
    print("NZ", len(rows))
    (RAW / "nz_gi_register.json").write_text(json.dumps(
        {"source": NZ_REGISTER + "?location=nz", "publisher": "Intellectual Property Office of New Zealand (IPONZ)",
         "accessed": TODAY, "rows": rows}, ensure_ascii=False, indent=1))


def fetch_new_zealand_export():
    """Official full-register export (xlsx). Preferred over the HTML list for identity data."""
    r = requests.get(NZ_REGISTER + "downloadExport", params={"location": "nz"}, headers=UA, timeout=180)
    r.raise_for_status()
    (RAW / "nz_gi_register_export.xlsx").write_bytes(r.content)
    (RAW / "nz_gi_register_export.meta.json").write_text(json.dumps(
        {"source": NZ_REGISTER + "downloadExport", "publisher": "Intellectual Property Office of New Zealand (IPONZ)",
         "accessed": TODAY}, indent=1))
    print("NZ export", len(r.content))


if __name__ == "__main__":
    fetch_new_zealand()
    fetch_new_zealand_export()
