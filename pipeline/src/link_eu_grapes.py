"""Link EU PDO permitted varieties and key rules to region records.

Source: Candiago et al. 2022 (Sci Data 9:394), PDO_EU_id.csv (CC0) - regulatory information extracted from the
eAmbrosia product specifications (snapshot 2021-11-04): permitted varieties (OIV names + colour code), maximum
yields (hl/ha, kg/ha), minimum planting density, irrigation.

Variety names are resolved to VIVC numbers:
  1. exact match of the normalised name to a VIVC prime name or synonym already cached (with berry-colour agreement);
  2. otherwise VIVC's own cultivar-name search (vivc.de), passport fetched and cached;
  3. ambiguous or not found -> kept as text in `grapes.unresolved` and listed in pipeline/grape_link_report.md.
Writes pipeline/raw/eu_variety_resolution.json (cache) and updates data/regions/*.json (grapes, styles.rules).
"""
import csv
import html
import json
import pathlib
import re
import sys
import time

import requests
from unidecode import unidecode

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import fetch_grapes_vivc as vivc  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw"
REG = ROOT / "data" / "regions"
CSV = RAW / "eu_pdo" / "PDO_EU_id.csv"
RES = RAW / "eu_variety_resolution.json"
UA = {"User-Agent": "Mozilla/5.0 TerroirAtlas-pipeline/0.1 (open-data research)"}
TODAY = time.strftime("%Y-%m-%d")
SRC = {"url": "https://doi.org/10.6084/m9.figshare.19312100.v1",
       "title": "Wine PDO regulatory information by PDO (PDO_EU_id.csv), Candiago et al. 2022, Sci Data 9:394",
       "publisher": "Candiago S. et al. (Eurac Research), figshare, CC0; extracted from eAmbrosia product specifications",
       "accessed": TODAY, "tier": "scholarly",
       "note": "Snapshot of specifications as of 2021-11-04; later amendments not reflected"}
# OIV colour codes -> VIVC berry colours that are compatible
COLOUR = {"B": {"BLANC"}, "N": {"NOIR", "ROUGE"}, "Rs": {"ROSE", "ROUGE", "GRIS"}, "G": {"GRIS", "ROSE"},
          "Rg": {"ROUGE", "ROSE", "NOIR"}, "R": {"ROUGE", "ROSE", "NOIR"}, "Gr": {"GRIS", "ROSE"}}


def key(s):
    s = s.upper().replace("Ü", "UE").replace("Ö", "OE").replace("Ä", "AE").replace("ß", "SS")
    return re.sub(r"[^A-Z0-9]+", " ", unidecode(s)).strip()


def key_plain(s):
    """Accents simply removed (ä -> A); used as a second spelling variant (e.g. 'Blaufrankisch')."""
    return re.sub(r"[^A-Z0-9]+", " ", unidecode(s.upper())).strip()


COLOUR_WORDS = r"(BLANC|BLANCHE|NOIR|ROUGE|GRIS|ROSE|WEISS|BLAU|ROT|GRUEN|GRAU|BIANCO|BIANCA|NERO|NERA|ROSSO|TINTO|TINTA|" \
               r"BRANCO|BRANCA|PRETO|CRNI|CRNA|BIJELI|BIJELA|BELI|BELA|FEHER|KEK|NEAGRA|ALBA|ROSIE|CERNY|BILY|MAVRO|ASPRO)"


def variants(name):
    k0 = key(name)
    out = {k0, key_plain(name), k0.replace("AE", "A").replace("OE", "O").replace("UE", "U")}
    for k in list(out):
        b = re.sub(r"\s+" + COLOUR_WORDS + r"$", "", k)
        if b and b != k:
            out.add(b)
    return out


def split(raw):
    """'Pinot Nero N' -> ('Pinot Nero', 'N'); names without a code keep colour None."""
    raw = raw.strip()
    m = re.match(r"^(.*?)\s+(B|N|Rs|G|Rg|R|Gr)$", raw)
    return (m.group(1).strip(), m.group(2)) if m else (raw, None)


def load_index():
    idx, info = {}, {}
    for f in (RAW / "vivc").glob("*.json"):
        rec = json.loads(f.read_text())
        p = rec.get("passport") or {}
        if not p.get("Prime name"):
            continue
        vid = int(rec["vivc"])
        info[vid] = {"prime": p["Prime name"], "colour": (p.get("Color of berry skin") or "").upper(),
                     "country": p.get("Country or region of origin of the variety")}
        for k in variants(p["Prime name"]):
            idx.setdefault(k, set()).add((vid, "prime"))
        for s in (p.get("synonyms") or [])[: p.get("synonym_count", 0)]:
            ks = key(s)
            for k in {ks, key_plain(s), ks.replace("AE", "A").replace("OE", "O").replace("UE", "U")}:
                idx.setdefault(k, set()).add((vid, "synonym"))
    return idx, info


def vivc_search(name):
    r = requests.get("https://www.vivc.de/index.php", headers=UA, timeout=60, params={
        "r": "cultivarname/index", "CultivarnameSearch[cultivarnames]": "cultivarn", "CultivarnameSearch[text]": name.upper()})
    r.raise_for_status()
    out = []
    for row in re.findall(r'(?s)<tr[^>]*data-key="[^"]*">(.*?)</tr>', r.text):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", c))).strip() for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", row)]
        ids = re.findall(r"passport%2Fview&(?:amp;)?id=(\d+)", row)
        if len(cells) >= 5 and ids:
            out.append({"name": cells[0], "prime": cells[1], "vivc": int(ids[0]), "colour": cells[4].upper()})
    time.sleep(1.0)
    return out


def pick(cands, code, info, country):
    """Choose one VIVC id from (vid, how) candidates using colour, then prime-name preference, then origin country."""
    if not cands:
        return None, "not found in VIVC"
    note = None
    c = [(v, h) for v, h in cands if code is None or info.get(v, {}).get("colour") in COLOUR.get(code, set())]
    if not c and code == "B":
        # The OIV code "B" marks varieties used for white wine; grey- and pink-skinned grapes (Grauburgunder,
        # Szürkebarát, Roter Veltliner, Souvignier Gris) are listed as B but VIVC records the skin as GRIS/ROSE.
        c = [(v, h) for v, h in cands if info.get(v, {}).get("colour") in {"GRIS", "ROSE"}]
        note = "listed as white (B); VIVC records a grey/pink skin"
    if not c:
        return None, "colour mismatch"
    ids = {v for v, _ in c}
    if len(ids) == 1:
        return ids.pop(), note
    primes = {v for v, h in c if h == "prime"}
    if len(primes) == 1:
        return primes.pop(), note
    same = {v for v in ids if (info.get(v, {}).get("country") or "") == country}
    if len(same) == 1:
        return same.pop(), note
    return None, f"ambiguous: {sorted(ids)}"


COUNTRY = {"AT": "AUSTRIA", "BE": "BELGIUM", "BG": "BULGARIA", "CY": "CYPRUS", "CZ": "CZECH REPUBLIC", "DE": "GERMANY",
           "DK": "DENMARK", "FR": "FRANCE", "GR": "GREECE", "EL": "GREECE", "HR": "CROATIA", "HU": "HUNGARY", "IT": "ITALY",
           "LU": "LUXEMBOURG", "MT": "MALTA", "NL": "NETHERLANDS", "PT": "PORTUGAL", "RO": "ROMANIA", "SI": "SLOVENIA",
           "SK": "SLOVAKIA", "GB": "UNITED KINGDOM", "UK": "UNITED KINGDOM"}


def resolve_all(rows):
    cache = json.loads(RES.read_text()) if RES.exists() else {}
    idx, info = load_index()
    names = {}
    for r in rows:
        for col in ("Varieties_OIV", "Varieties_Other"):
            for x in (r[col] or "").split("/"):
                x = x.strip()
                if x and x != "na":
                    names.setdefault(x, r["﻿Country"] if "﻿Country" in r else r["Country"])
    print("distinct names:", len(names), "cached:", sum(1 for n in names if n in cache), flush=True)
    changed = []
    for n, cc in sorted(names.items()):
        prev = cache.get(n) or {}
        if prev.get("verified") and prev.get("verified") != "curated":
            continue  # already checked against VIVC homonyms: keep
        base, code = split(n)
        cands = set()
        for k in {key(base), key_plain(base)}:
            cands |= idx.get(k, set())
        vid, why = pick(cands, code, info, COUNTRY.get(cc))
        how = "vivc cache"
        if vid is None and prev.get("how") == "vivc search" and prev.get("vivc"):
            continue  # keep an earlier exact-name VIVC search result
        if vid is not None and prev.get("vivc") not in (None, vid) and prev.get("verified") != "curated":
            changed.append((n, prev.get("prime"), info.get(vid, {}).get("prime")))
        if vid is None:
            try:
                hits = vivc_search(base)
            except requests.RequestException as e:
                cache[n] = {"vivc": None, "why": f"search failed: {e}"}
                continue
            new = {h["vivc"] for h in hits}
            for v in new - set(info):
                rec = vivc.fetch(str(v))
                p = (rec or {}).get("passport") or {}
                if p.get("Prime name"):
                    info[v] = {"prime": p["Prime name"], "colour": (p.get("Color of berry skin") or "").upper(),
                               "country": p.get("Country or region of origin of the variety")}
            cands = {(h["vivc"], "prime" if key(h["prime"]) == key(h["name"]) else "synonym") for h in hits
                     if {key(h["name"]), key_plain(h["name"])} & {key(base), key_plain(base)}}
            if not cands:  # search is a prefix/substring search; keep only exact names
                cands = set()
            vid, why = pick(cands, code, info, COUNTRY.get(cc))
            how = "vivc search"
        cache[n] = {"vivc": vid, "base": base, "colour_code": code, "how": how if vid else None, "why": why,
                    "searched": how == "vivc search",
                    "prime": info.get(vid, {}).get("prime") if vid else None}
        if len(cache) % 50 == 0:
            RES.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
            print(len(cache), n, "->", cache[n]["prime"], flush=True)
    RES.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    if changed:
        print("CHANGED resolutions (old -> new):", flush=True)
        for c in changed:
            print("  ", c, flush=True)
    return cache


def verify(cache):
    """For names matched via a synonym (not the prime name), check VIVC for homonyms of the same colour.
    A name used by more than one variety of compatible colour is marked ambiguous (expert curation needed)."""
    idx, info = load_index()
    n = 0
    for name, v in cache.items():
        if not v.get("vivc") or v.get("verified") is not None:
            continue
        base, code = split(name)
        if set(variants(v.get("prime") or "")) & {key(base), key_plain(base)}:
            v["verified"] = "prime-name match"
            continue
        try:
            hits = vivc_search(base)
        except requests.RequestException:
            continue
        holders = {h["vivc"]: h for h in hits if {key(h["name"]), key_plain(h["name"])} & {key(base), key_plain(base)}}
        same = [h for h in holders.values() if code is None or h["colour"] in COLOUR.get(code, set())]
        if len({h["vivc"] for h in same}) > 1:
            v.update({"vivc": None, "why": "ambiguous homonym in VIVC: " + "; ".join(f"{h['prime']} ({h['vivc']})" for h in same),
                      "how": None, "verified": "homonym"})
        else:
            v["verified"] = "unique in VIVC"
        n += 1
        if n % 50 == 0:
            RES.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
            print("verified", n, flush=True)
    RES.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    return cache


def resolve_homonyms_by_prime(cache):
    """Among same-colour VIVC holders of a name, a variety whose PRIME name is exactly that name is the strongest
    evidence; use it when there is exactly one such holder."""
    for name, v in cache.items():
        if v.get("verified") != "homonym":
            continue
        base, _ = split(name)
        cands = re.findall(r"([^;:]+?) \((\d+)\)", v["why"].split(":", 1)[1])
        exact = [(p.strip(), int(i)) for p, i in cands if {key(p), key_plain(p)} & {key(base), key_plain(base)}]
        if len(exact) == 1:
            v.update({"vivc": exact[0][1], "prime": exact[0][0], "how": "vivc search",
                      "why": "homonym resolved: the only same-colour VIVC variety with this exact prime name "
                             f"(others: {v['why'].split(':', 1)[1].strip()})", "verified": "homonym-prime"})
    return cache


def curate(cache):
    """Expert curation (pipeline/config/grape_curation.yaml): name -> VIVC id with a written rationale."""
    import yaml
    f = ROOT / "pipeline" / "config" / "grape_curation.yaml"
    if not f.exists():
        return cache
    for name, c in (yaml.safe_load(f.read_text()) or {}).items():
        if name in cache:
            cache[name].update({"vivc": c.get("vivc"), "how": "expert curation", "why": c.get("rationale"),
                                "prime": c.get("prime"), "verified": "curated"})
    return cache


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def apply(rows, cache):
    grapes_idx = {g["vivc"]: g["id"] for g in json.loads((ROOT / "data" / "grapes" / "index.json").read_text())}
    by_reg = {}
    for f in REG.glob("*.json"):
        if f.name == "index.json":
            continue
        r = json.loads(f.read_text())
        c = r["classification"]
        for k in [c.get("register_id")] + c.get("other_register_ids", []):
            if k:
                by_reg[k] = r["id"]
                by_reg[("PGI" if k.startswith("PDO") else "PDO") + k[3:]] = by_reg.get(("PGI" if k.startswith("PDO") else "PDO") + k[3:], r["id"])
    linked = unres = touched = 0
    report = []
    for row in rows:
        rid = by_reg.get(row["PDOid"])
        if not rid:
            continue
        f = REG / f"{rid}.json"
        r = json.loads(f.read_text())
        permitted, unresolved = [], []
        for col in ("Varieties_OIV", "Varieties_Other"):
            for x in (row[col] or "").split("/"):
                x = x.strip()
                if not x or x == "na":
                    continue
                res = cache.get(x, {})
                gid = grapes_idx.get(res.get("vivc"))
                if gid:
                    if gid not in permitted:
                        permitted.append(gid)
                else:
                    unresolved.append({"name": x, "why": res.get("why") or ("VIVC id not in encyclopedia" if res.get("vivc") else "not found")})
        linked += len(permitted)
        unres += len(unresolved)
        r["grapes"] = {"permitted": sorted(permitted), "unresolved": unresolved,
                       "note": "All varieties permitted by the product specification (principal/secondary split and blending "
                               "rules to be added from the specification text).", "sources": [SRC]}
        rules = {}
        y = num(row["Maximum_yield_hl"])
        if y is not None:
            rules["max_yield_hl_ha"] = y
        yk = num(row["Maximum_yield_kg"])
        if yk is not None:
            rules["max_yield_kg_ha"] = yk
        d = num(row["Minimum_planting_density"])
        if d is not None:
            rules["min_planting_density_vines_ha"] = d
        if row["Irrigation"] and row["Irrigation"] != "na":
            rules["irrigation"] = row["Irrigation"].lower()
        cats = [c.strip() for c in (row["Category_of_wine_product"] or "").split("/") if c.strip()]
        styles = r.get("styles") or {}
        styles["eu_categories"] = cats
        styles["rules"] = {**styles.get("rules", {}), **rules}
        styles["sources"] = [SRC]
        r["styles"] = styles
        r["completeness"]["phase"] = "partial"
        r["completeness"]["missing"] = [m for m in r["completeness"]["missing"] if m != "all content groups"] + \
            [m for m in ["grape principal/secondary split", "ageing and must-weight rules", "soil, history, highlights, food",
                         "sommelier layer"] if m not in r["completeness"]["missing"]]
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
        touched += 1
        if unresolved:
            report.append((rid, [u["name"] + " (" + u["why"] + ")" for u in unresolved]))
    lines = ["# Grape link report (EU PDOs)", "", f"Generated {TODAY}. Regions updated: {touched}; variety links: {linked}; "
             f"unresolved names: {unres}.", "", "Unresolved names are kept as text in `grapes.unresolved`; they need "
             "expert resolution (ambiguous synonyms, regional names, or names VIVC does not list).", ""]
    for rid, us in sorted(report):
        lines.append(f"- **{rid}**: " + "; ".join(us))
    (ROOT / "pipeline" / "grape_link_report.md").write_text("\n".join(lines) + "\n")
    print(f"regions updated {touched}, links {linked}, unresolved {unres}")


if __name__ == "__main__":
    rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig")))
    for r in rows:
        r.setdefault("Country", r.get("﻿Country"))
    cache = resolve_all(rows)
    if "--verify" in sys.argv:
        cache = verify(cache)
    cache = resolve_homonyms_by_prime(cache)
    cache = curate(cache)
    RES.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    if "--resolve-only" not in sys.argv:
        apply(rows, cache)
