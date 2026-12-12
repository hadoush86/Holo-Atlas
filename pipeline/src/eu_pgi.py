"""EU wine PGIs and French DGCs: fill grapes and approximate locations from official texts already on disk.

1. PGIs: each eAmbrosia single document (pipeline/raw/specs/PGI-*_sd0.txt, fetched by fetch_specs.py) has
   - section 6, the main wine grape varieties, and
   - a NUTS block in section 5 (the NUTS areas the demarcated area lies in).
   Varieties are matched to VIVC grapes already in the atlas by exact name (prime name, EU resolution, or a
   synonym that belongs to one grape only); anything else is kept, unmatched, in `unresolved`.
   The location is the union of the named NUTS areas (GISCO, matched by code and name across NUTS versions),
   flagged approximate: the demarcated area can be smaller than the NUTS areas that contain it.
2. French DGCs (premiers crus, named villages and other complementary geographical names): their parent
   appellation's specification governs them, so they take the parent's permitted varieties, said plainly.

Usage: .venv/bin/python pipeline/src/eu_pgi.py
"""
import json, re, sys, unicodedata
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
RAW, REG, BND = ROOT / "pipeline" / "raw", ROOT / "data" / "regions", ROOT / "data"
SPECS, NUTS = RAW / "specs", RAW / "gisco" / "nuts"
TODAY = "2026-12-12"
VERSIONS = ["2021", "2016", "2013", "2010", "2006"]
NUTS_CC = {"GR": "(?:EL|GR)", "GB": "UK"}  # Greek documents use the pre-2010 GR codes


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()
    s = s.replace("ß", "SS")
    return re.sub(r"[^A-Z0-9]+", " ", s).strip()


# ---------------------------------------------------------------- grape names
def grape_index():
    """Name -> grape id. Two tiers, used in order: the EU variety resolution (names from EU specifications already
    verified against VIVC for the PDO lists), then exact VIVC prime names. VIVC synonyms are not used on their own:
    many are shared or loose (e.g. Asprinio), so a synonym-only name stays unresolved."""
    by_vivc = {}
    prime = {}
    for f in (ROOT / "data" / "grapes").glob("*.json"):
        g = json.loads(f.read_text())
        if isinstance(g, dict) and g.get("vivc"):  # (skips index files)
            by_vivc[g["vivc"]] = g["id"]
            prime.setdefault(norm(g["prime_name"]), set()).add(g["id"])
    eu = {}
    for k, v in json.loads((RAW / "eu_variety_resolution.json").read_text()).items():
        if v.get("vivc") and v["vivc"] in by_vivc:
            for key in (k, v.get("base") or ""):
                if key:
                    eu.setdefault(norm(re.sub(r"\s+(N|B|RS|G|RG|GR|NR)\.?$", "", key)), set()).add(by_vivc[v["vivc"]])
    return eu, prime


COLOUR = r"(?:\s+(?:N|B|RS|R|G|RG|GR|NR|BL)\.?)+$"  # colour codes only, never words such as gris or blanc


def clean_variety(line):
    s = re.sub(r"^[\s*•\-–]+|^\d{1,3}\s+", "", line).strip()
    s = re.sub(r"\((?:MAIN|OIV)\)", "", s, flags=re.I).strip()
    s = re.sub(r"\(.*?\)", "", s).strip()  # synonyms given in brackets
    s = re.sub(COLOUR, "", s, flags=re.I).strip(" .,;:")
    return s


SKIP = re.compile(r"^(?:[a-z]\.\s|TECHNISCHE|FASCICOLO|DOSSIER|TECHNICAL|ΤΕΧΝΙΚ|TEHNIC|MŰSZAKI|TECHNICK|DOCUMENTA|PROCESSO|"
                  r"Aktenzeichen|Numero|Numéro|File|label\.|Nome del|Descri|Inventa|Variet|Rebsort|Vitign|Castas|Soiur|Fajt|Rassen|"
                  r"Druiv|Odrůd|Odrod|Sort|Ποικιλ|Κύρι|Principa|Main|wine grape)", re.I)


def varieties(text):
    m = re.search(r"^6\.\s.*$", text, re.M)
    if not m:
        return None
    end = re.search(r"^7\.\s", text[m.end():], re.M)
    block = text[m.end(): m.end() + end.start()] if end else text[m.end(): m.end() + 6000]
    out = []
    for line in block.splitlines():
        line = line.strip()
        if not line or SKIP.match(line) or len(line) > 70:
            continue
        for part in re.split(r"[,;]|\s+(?:o|ou|oder|ή|sau|ou bien)\s+", line):  # "Ansonica o Inzolia": alternates
            v = clean_variety(part)
            if 2 < len(v) < 45 and not re.search(r"\d{2,}|/\s*\d", v):
                out.append(v)
    return list(dict.fromkeys(out))


def resolve(names, eu, prime):
    ok, bad = [], []
    for n in names:
        k = norm(n)
        hit = eu.get(k) or prime.get(k)
        if hit and len(hit) == 1:
            ok.append(next(iter(hit)))
        else:
            bad.append({"name": n, "why": "ambiguous" if hit else "no exact match to a VIVC prime name in the atlas grape list"})
    return list(dict.fromkeys(ok)), bad


# ---------------------------------------------------------------- NUTS
def nuts_codes(text, cc):
    m = re.search(r"^.*NUTS.*$", text, re.M)
    if not m:
        return []
    codes = []
    for line in text[m.end():].splitlines()[:60]:
        line = line.strip()
        if not line:
            continue
        mm = re.match(rf"^({cc}[0-9A-Z]{{0,3}})\s+(.+)$", line) or re.match(rf"^({cc}[0-9A-Z]{{0,3}})$", line)
        if mm:
            codes.append((mm.group(1), mm.group(2).strip() if mm.lastindex and mm.lastindex > 1 else ""))
        elif codes or re.match(r"^(?:[b-z]\.|\d+\.)\s", line):
            break
    # keep the most specific: drop a code when a longer listed code starts with it
    return [(c, n) for c, n in codes if not any(o != c and o.startswith(c) for o, _ in codes)]


_nuts = {}


def nuts_layer(v):
    if v not in _nuts:
        d = json.loads((NUTS / f"NUTS_RG_03M_{v}_4326.geojson").read_text())
        _nuts[v] = {f["properties"]["NUTS_ID"]: f for f in d["features"]}
    return _nuts[v]


def name_ok(given, props):
    if not given:
        return True
    a = norm(given)
    for k in ("NAME_LATN", "NUTS_NAME", "NAME_ENGL"):
        b = norm(props.get(k) or "")
        if b and (a[:6] == b[:6] or a in b or b in a):
            return True
    return False


def nuts_geom(codes):
    geoms, used = [], []
    for c, n in codes:
        found = None
        for v in VERSIONS:  # newest first; the name must agree, as codes are reused between versions
            f = nuts_layer(v).get(c) or (nuts_layer(v).get("EL" + c[2:]) if c.startswith("GR") else None) or \
                (nuts_layer(v).get("GR" + c[2:]) if c.startswith("EL") else None)
            if f and name_ok(n, f["properties"]):
                found = (v, f); break
        if not found:
            for v in VERSIONS:  # code alone, when the document gives no name
                f = nuts_layer(v).get(c)
                if f and not n:
                    found = (v, f); break
        if not found:
            return None, used, c
        geoms.append(shape(found[1]["geometry"]).buffer(0)); used.append((c, found[0], found[1]["properties"].get("NAME_LATN")))
    return unary_union(geoms), used, None


# ---------------------------------------------------------------- main
def main():
    exact, syn = grape_index()
    regions = {p.stem: (p, json.loads(p.read_text())) for p in REG.glob("*.json") if p.name != "index.json"}
    st = {"pgi": 0, "pgi_grapes": 0, "pgi_loc": 0, "unresolved": 0, "no_nuts": [], "nuts_fail": [], "dgc": 0}
    for rid, (p, r) in regions.items():
        cl = r["classification"]
        if cl.get("eu_type") != "PGI":
            continue
        m = re.match(r"(PGI-[A-Z]{2}-[A-Z0-9]+)", cl.get("register_id") or "")
        f = SPECS / f"{m.group(1)}_sd0.txt" if m else None
        if not f or not f.exists():
            continue
        st["pgi"] += 1
        text = f.read_text(errors="ignore")
        src = {"url": f"https://ec.europa.eu/agriculture/eambrosia/geographical-indications-register/details/{cl.get('eambrosia_id') or m.group(1)}"
               if cl.get("eambrosia_id") else "https://ec.europa.eu/agriculture/eambrosia/geographical-indications-register/",
               "title": f"eAmbrosia single document {m.group(1)}", "publisher": "European Commission, eAmbrosia (EU geographical indications register)",
               "accessed": TODAY, "tier": "official", "note": f"Text saved as pipeline/raw/specs/{f.name}."}
        names = varieties(text)
        if names and not (r.get("grapes") or {}).get("permitted"):
            ok, bad = resolve(names, exact, syn)
            if ok:
                r["grapes"] = {"permitted": ok, "unresolved": bad,
                               "note": "Main wine grape varieties as listed in section 6 of the single document; the full product "
                                       "specification can permit further varieties.", "sources": [src]}
                st["pgi_grapes"] += 1; st["unresolved"] += len(bad)
        if not r.get("location"):
            cc = NUTS_CC.get(r["country"], r["country"])
            codes = nuts_codes(text, cc)
            if not codes:
                st["no_nuts"].append(rid)
            else:
                g, used, fail = nuts_geom(codes)
                if g is None or g.is_empty:
                    st["nuts_fail"].append((rid, fail))
                else:
                    g = g.simplify(0.002, preserve_topology=True)
                    bf = BND / "boundaries" / r["country"].lower() / f"{rid}.geojson"
                    bf.parent.mkdir(parents=True, exist_ok=True)
                    bf.write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"id": rid},
                        "geometry": json.loads(json.dumps(mapping(g)), parse_float=lambda x: round(float(x), 5))}]}, separators=(",", ":")))
                    c = g.representative_point()
                    r["location"] = {"boundary_file": f"boundaries/{r['country'].lower()}/{rid}.geojson", "boundary_source_tier": "approx",
                        "approx": True, "resolution": "approx", "centroid": [round(c.x, 5), round(c.y, 5)],
                        "bbox": [round(x, 5) for x in g.bounds],
                        "boundary_note": "Drawn as the NUTS areas the single document names ("
                            + ", ".join(f"{c} {n}" for c, _, n in used) + "). The demarcated area lies within them and can be smaller.",
                        "sources": [src, {"url": "https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics",
                            "title": "GISCO NUTS boundaries 1:3 million (versions " + ", ".join(sorted({v for _, v, _ in used})) + ")",
                            "publisher": "Eurostat GISCO (EuroGeographics for the administrative boundaries)", "accessed": TODAY, "tier": "official"}]}
                    st["pgi_loc"] += 1
        p.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
    # DGCs inherit their parent appellation's permitted varieties
    for rid, (p, r) in regions.items():
        if "DGC" not in (r["classification"].get("level") or "") or (r.get("grapes") or {}).get("permitted"):
            continue
        par = regions.get(r.get("parent") or "")
        pg = (par[1].get("grapes") or {}) if par else {}
        if not pg.get("permitted"):
            continue
        pn = par[1]["name"].get("en") or par[1]["name"]["local"]
        r["grapes"] = {"permitted": pg["permitted"], "unresolved": pg.get("unresolved", []),
                       "note": f"As permitted for {pn}: this complementary geographical name is governed by that appellation's "
                               "product specification, which can restrict a named unit further (for example to one colour).",
                       "sources": pg["sources"]}
        p.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
        st["dgc"] += 1
    print({k: (v if not isinstance(v, list) else len(v)) for k, v in st.items()})
    print("no NUTS block:", st["no_nuts"][:20]); print("NUTS not matched:", st["nuts_fail"][:20])


if __name__ == "__main__":
    main()
