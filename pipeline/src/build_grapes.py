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
    index, ids = [], set()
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
        syn = p.get("synonyms", [])[: p.get("synonym_count", 0)]
        confirmed = p.get("Pedigree confirmed by markers")
        parents = []
        if confirmed:
            parents = [x for x in (parent(p.get("Prime name of parent 1")), parent(p.get("Prime name of parent 2"))) if x]
        year = p.get("Year of crossing")
        g = {
            "id": gid, "prime_name": p["Prime name"],
            "display_name": wd["label"] if wd and not re.fullmatch(r"Q\d+", wd["label"]) else p["Prime name"].title(),
            "vivc": vid, **({"wikidata": wd["wikidata"]} if wd else {}),
            "berry_colour": COLOUR.get((p.get("Color of berry skin") or "").upper()),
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
            "regions": [],
            "inclusion": {"reasons": ["wikidata_vivc_candidate"]},
            "completeness": {"phase": "index", "expert_reviewed": False,
                             "missing": ["commercial-use filter (VIVC area table / national catalogues)", "synonym curation",
                                         "viticulture", "wine", "regions", "area_by_country", "sommelier"]},
        }
        (OUT / f"{gid}.json").write_text(json.dumps(g, ensure_ascii=False, indent=1))
        index.append({"id": gid, "prime": g["prime_name"], "name": g["display_name"], "vivc": vid,
                      "colour": g["berry_colour"], "origin": g["origin"]["country"], "species": g["species_class"],
                      "syn": [s["name"] for s in g["synonyms"] if s["search"]]})
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    print("grapes:", len(index))


if __name__ == "__main__":
    main()
