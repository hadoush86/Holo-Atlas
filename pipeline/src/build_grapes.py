"""Build the Phase-1 grape index (identity records) from cached VIVC passports.

Identity facts (prime name, berry colour, species, origin, DNA-confirmed parentage, breeder, year) come only from VIVC.
Wikidata supplies the candidate list and the common display label (secondary).
VIVC synonym lists are stored as `source: vivc` and are NOT yet curated (see expert_review.md, section E).
"""
import json
import pathlib
import re

from unidecode import unidecode

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw"
OUT = ROOT / "data" / "grapes"

WD = json.loads((RAW / "wikidata_vivc.json").read_text())
COLOUR = {"BLANC": "blanc", "GRIS": "gris", "ROSE": "rose", "ROUGE": "rouge", "NOIR": "noir"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unidecode(s).lower()).strip("-")


def species_class(sp):
    if not sp:
        return None
    s = sp.upper()
    if "INTERSPECIFIC" in s:
        return "interspecific"
    if s.startswith("VITIS VINIFERA"):
        return "vinifera"
    return "non_vinifera"


def _keys(name):
    """Comparable forms: unaccented upper case, and German-style transliteration (ü -> UE)."""
    up = name.upper()
    de = up.replace("Ü", "UE").replace("Ö", "OE").replace("Ä", "AE").replace("ß", "SS")
    return {re.sub(r"[^A-Z0-9]", "", unidecode(x)) for x in (up, de)}


def display_name(wd_label, prime, syn):
    """Use the Wikidata label only when VIVC itself knows that name (prime or synonym); else VIVC prime in title case."""
    base = re.sub(r"\s+(WEISS|BLANC|NOIR|ROUGE|GRIS|TINTO|TINTA|BRANCO|BIANCO|NERO|GRUEN|ROT|BLAU|GRAU|BELI|CRNI|FEHER|KEK)$", "", prime)
    known = set().union(*[_keys(x) for x in [prime, base] + syn])
    if wd_label and not re.fullmatch(r"Q\d+", wd_label) and _keys(wd_label) & known:
        return wd_label, "wikidata label matching a VIVC name"
    return prime.title(), "VIVC prime name"


def synonym(s, vid, own):
    other = [v for v in own.get(s.upper(), []) if v != vid]
    if other:
        return {"name": s, "source": "vivc", "search": False, "conflicts_with": f"VIVC {other[0]}",
                "curated_note": "Identical to the prime name of a distinct VIVC variety; historical misnomer or local usage. "
                                "Excluded from search pending expert curation."}
    return {"name": s, "source": "vivc", "search": True, "curated_note": "uncurated VIVC synonym"}


def parent(p):
    if not p or p.strip() in ("?", ""):
        return None
    return p.strip()


def main():
    # Map of every variety's own names (prime + display), to stop synonyms pointing at a DIFFERENT variety.
    own = {}
    for f in (RAW / "vivc").glob("*.json"):
        rec = json.loads(f.read_text())
        pp = rec.get("passport") or {}
        if pp.get("Prime name"):
            own.setdefault(pp["Prime name"].upper(), []).append(int(rec["vivc"]))
    labels = {}
    for r in WD["rows"]:
        labels.setdefault(r["vivc"], r)
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.json"):
        f.unlink()
    # varieties named in appellation rules (always included) and region back-links
    named = set()
    res_f = RAW / "eu_variety_resolution.json"
    if res_f.exists():
        named = {v["vivc"] for v in json.loads(res_f.read_text()).values() if v.get("vivc")}
    nat_f = RAW / "national_variety_resolution.json"  # varieties named in non-EU specifications (e.g. Georgia)
    if nat_f.exists():
        named |= {v["vivc"] for v in json.loads(nat_f.read_text()).values() if v.get("vivc")}
    back = {}
    for rf in (ROOT / "data" / "regions").glob("*.json"):
        if rf.name == "index.json":
            continue
        rr = json.loads(rf.read_text())
        for gid in (rr.get("grapes") or {}).get("permitted", []):
            back.setdefault(gid, []).append(rr["id"])
    wd_ids = {int(r["vivc"]) for r in WD["rows"] if r["vivc"].isdigit()}
    index, ids, skipped = [], set(), []
    for f in sorted((RAW / "vivc").glob("*.json"), key=lambda p: int(p.stem)):
        rec = json.loads(f.read_text())
        p = rec.get("passport")
        if not p or not p.get("Prime name"):
            continue
        vid = int(rec["vivc"])
        src = {"url": rec["url"], "title": f"VIVC passport {vid} — {p['Prime name']}",
               "publisher": "Vitis International Variety Catalogue (VIVC), JKI Geilweilerhof", "accessed": rec["accessed"],
               "tier": "scholarly"}
        wd = labels.get(str(vid))
        wd_src = {"url": f"https://www.wikidata.org/wiki/{wd['wikidata']}", "title": "Wikidata item (candidate list, display label)",
                  "publisher": "Wikidata", "accessed": WD["accessed"], "tier": "secondary"} if wd else None
        gid = slug(p["Prime name"])
        if gid in ids:
            gid = f"{gid}-{vid}"
        ids.add(gid)
        raw_syn = p.get("synonyms", [])
        syn = raw_syn[: p.get("synonym_count", 0)]
        util = None
        if "Utilization" in raw_syn:
            util = raw_syn[raw_syn.index("Utilization") + 1] if raw_syn.index("Utilization") + 1 < len(raw_syn) else None
        wild_species = p["Prime name"].startswith("VITIS ")
        is_named = vid in named
        if not is_named and vid not in wd_ids:
            continue  # fetched while resolving names but not selected; not a candidate on its own
        if not is_named and ((util is not None and "WINE" not in util.upper()) or wild_species):
            skipped.append((vid, p["Prime name"], util or ("wild Vitis species" if wild_species else None)))
            continue
        confirmed = p.get("Pedigree confirmed by markers")
        parents = []
        if confirmed:
            parents = [x for x in (parent(p.get("Prime name of parent 1")), parent(p.get("Prime name of parent 2"))) if x]
        year = p.get("Year of crossing")
        g = {
            "id": gid, "prime_name": p["Prime name"],
            "display_name": display_name(wd["label"] if wd else None, p["Prime name"], syn)[0],
            "vivc": vid, **({"wikidata": wd["wikidata"]} if wd else {}),
            "berry_colour": COLOUR.get((p.get("Color of berry skin") or "").upper()),
            "utilization": util,
            "species": p.get("Species"), "species_class": species_class(p.get("Species")), "piwi": None,
            "synonyms": [synonym(s, vid, own) for s in syn],
            "origin": {"country": p.get("Country or region of origin of the variety"),
                       "parents": parents,
                       "pedigree_confirmed_by_markers": True if confirmed else (None if not p.get("Pedigree as given by breeder/bibliography") else False),
                       "pedigree_as_given": p.get("Pedigree as given by breeder/bibliography"),
                       "breeder": p.get("Breeder"),
                       "year_crossed": int(year) if year and year.isdigit() else None,
                       "sources": [src]},
            "identity_sources": [src] + ([wd_src] if wd_src else []),
            "regions": sorted(back.get(gid, [])),
            "inclusion": {"reasons": (["wikidata_vivc_candidate"] if vid in wd_ids else []) + (["named_in_appellation"] if is_named else [])
                          + ([] if util else ["utilization_unknown"])},
            "completeness": {"phase": "index", "expert_reviewed": False,
                             "missing": ["commercial-use filter (VIVC area table / national catalogues)", "synonym curation",
                                         "viticulture", "wine", "regions", "area_by_country", "sommelier"]},
        }
        (OUT / f"{gid}.json").write_text(json.dumps(g, ensure_ascii=False, indent=1))
        index.append({"id": gid, "prime": g["prime_name"], "name": g["display_name"], "vivc": vid,
                      "colour": g["berry_colour"], "origin": g["origin"]["country"], "species": g["species_class"],
                      "syn": [s["name"] for s in g["synonyms"] if s["search"]], "n_regions": len(g["regions"])})
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    (ROOT / "pipeline" / "grapes_excluded_non_wine.json").write_text(json.dumps(
        [{"vivc": v, "prime": n, "vivc_utilization": u} for v, n, u in skipped], ensure_ascii=False, indent=0))
    print("grapes:", len(index), "| excluded (VIVC utilization not wine / unknown):", len(skipped))


if __name__ == "__main__":
    main()
