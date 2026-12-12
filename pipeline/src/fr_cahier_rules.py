"""French AOC rules from the cahiers des charges (eAmbrosia attachments, fetched by fetch_fr_cahiers.py into
pipeline/raw/fr_cahiers/): base yield (rendement) and ceiling (rendement butoir) per wine, grape roles (principal,
complementary, accessory) and irrigation (prohibited, or may be authorised under art. D. 645-5 of the Rural Code).

Only exact pattern matches are used; a section the reader does not understand is left out and the page keeps what it
had (wine-expert review E3 and E4, additions 2 and 4). French wine labels are kept as written and given an English
label only when every word is in the small glossary below; otherwise the app shows the French words.
Run after fr_tiers / extract_specs, before apply_content.
"""
import json
import pathlib
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[2]
CAH = ROOT / "pipeline" / "raw" / "fr_cahiers"
REG = ROOT / "data" / "regions"
NUM = r"(\d{1,3}(?:[.,]\d)?)"
HA = r" hectolitres (?:par |à l'|a l')hectare"
WINE = r"pour les vins? ([^,]{3,160}?),? (?:est fixé )?à " + NUM + HA

GLOSS = {"vins": "wines", "vin": "wine", "blancs": "white", "blanc": "white", "rouges": "red", "rouge": "red", "rosés": "rosé",
         "rosé": "rosé", "et": "and", "secs": "dry", "sec": "dry", "demi-secs": "medium-dry", "moelleux": "medium-sweet",
         "doux": "sweet", "liquoreux": "sweet", "autres": "other", "mousseux": "sparkling", "tranquilles": "still",
         "primeurs": "primeur", "gris": "gris (pale rosé)", "pétillants": "semi-sparkling", "pétillant": "semi-sparkling", "primeur": "primeur", "ou": "or", "nouveaux": "nouveau", "les": "", "des": "", "de": "", "à": ""}


def en_label(fr):
    if not fr:
        return "all wines"
    m = re.fullmatch(r"(?:(.*?) )??(?:susceptibles de )?bénéfici(?:er|ant) de la mention « ?([^»]+?) ?»", fr.strip())
    if m:
        head = en_label(m.group(1)) if m.group(1) else "wines"
        return None if head is None else f'{head} labelled "{m.group(2)}"'
    words = re.findall(r"[\w-]+|,", fr.lower())
    if not all(w in GLOSS or w == "," for w in words):
        return None
    out = " ".join(GLOSS.get(w, w) for w in words).replace(" ,", ",")
    out = re.sub(r"\s+", " ", out).strip()
    out = re.sub(r"^wines? (.*)$", r"\1 wines", out) if not out.startswith(("other", "all")) else out
    return out if re.search(r"\bwines?\b", out) else out + " wines"


def norm(t):
    return re.sub(r"[ \t]+", " ", t.replace("’", "'").replace(" ", " "))


def section(t, start_re, end_re):
    m = re.search(start_re, t)
    if not m:
        return None
    e = re.search(end_re, t[m.end():])
    return t[m.end(): m.end() + (e.start() if e else 3000)]


def yields_of(sec):
    out = []
    if not sec:
        return out
    s = re.sub(r"\s+", " ", sec)
    # "Le rendement [butoir] visé à l'article D. 645-7 ... est fixé[, pour les vins X,] à N hectolitres par hectare"
    for m in re.finditer(r"Le rendement (?:butoir )?visé à l'article D\. ?645-7 [^.:]{0,80}?est fixée?,? (?:pour les vins? ([^,]{3,160}?),? )?à "
                         + NUM + HA, s):
        out.append(((m.group(1) or "").strip(), float(m.group(2).replace(",", "."))))
    if not out and re.search(r"\(hectolitres (?:par |à l.)hectare\)", s):
        grp = ""
        for line in sec.split("\n"):
            l = line.strip()
            m = re.match(r"^((?:Vins?|Autres vins|Blancs?|Rouges?|Rosés?|AOC|Appellation|Dénominations? géographiques?|Mention)[^0-9]{0,140}?) (\d{2,3}(?:,\d)?)$", l)
            if m:
                lab = m.group(1).strip()
                if re.match(r"(AOC|Appellation|Dénomination|Mention)", lab):
                    out.append((lab, float(m.group(2).replace(",", "."))))
                    grp = ""
                else:
                    out.append(((grp + " — " if grp else "") + lab, float(m.group(2).replace(",", "."))))
            elif re.match(r"^(AOC|Appellation d|Dénominations? géographiques?|Mention)", l) and not re.search(r"\d", l):
                grp = l
            elif re.match(r"^(APPELLATION|RENDEMENT|DÉNOMINATION|COULEUR|TYPE|\(hectolitres)", l) or not l or re.match(r"^\d+$", l):
                continue
            elif out:
                return []  # a line the table reader does not understand: leave the whole section to the cahier
    return out


def split(x):
    x = re.sub(r"\([^)]*\)", "", x).strip(" ;.")
    return [re.sub(r"\s+(?:B|N|G|Rs|R)$", "", p.strip()).strip() for p in re.split(r",| et ", x) if p.strip()]


def roles_of(sec):
    if not sec:
        return []
    s = re.sub(r"\n(?![a-z]\) ?-|[-–] ?c|[-–] ?v)(?=[a-zé«])", " ", sec)
    out, cur = [], None
    for line in s.split("\n"):
        l = line.strip()
        h = re.search(r"Les vins ?(.{0,120}?) sont issus (?:des|du seul|du) cépages?(?: suivants?)? ?:?(.*)", l)
        if h:
            cur = {"wine": h.group(1).strip(), "principal": [], "complementary": [], "accessory": [], "other": []}
            out.append(cur)
            rest = h.group(2).strip()
            if rest:
                cur["other"] = split(rest)
            continue
        m = re.match(r"[-–] ?cépages? (principal|principaux|complémentaires?|accessoires?) ?:(.*)", l, re.I)
        if m and cur is not None:
            k = m.group(1).lower()
            k = "principal" if k.startswith("princip") else "complementary" if k.startswith("compl") else "accessory"
            cur[k] += split(m.group(2))
    return [r for r in out if r["principal"] or r["accessory"] or r["complementary"]]


def proportion_rules(t):
    sec = section(t, r"\n2 ?[°o]? ?[-–]? ?Règles de proportion à l'exploitation ?:?\s*\n", r"\n(?:3 ?[°o]? ?[-–]? ?\w|VI\.? ?[-–−])")
    if not sec:
        return None
    s = re.sub(r"\s+", " ", re.sub(r"\n\d+\n", "\n", sec)).strip()
    return s if 20 < len(s) < 1500 and "JOURNAL OFFICIEL" not in s else None


def irrigation_of(t):
    s = re.sub(r"\s+", " ", t)
    m = re.search(r"Irrigation ?:? (L'irrigation .{0,200})", s)
    if not m:
        return None
    x = m.group(1)
    if re.match(r"L'irrigation est interdite", x):
        return "prohibited"
    if re.search(r"(peut|ne peut) être autorisée", x[:120]) and "645-5" in x:
        return "D645-5"
    return None


def parse(text):
    t = norm(text)
    return {"base": yields_of(section(t, r"\n1 ?[°o]? ?[-–]? ?Rendement ?:?\s*\n", r"\n2 ?[°o]? ?[-–]? ?Rendement butoir")),
            "ceiling": yields_of(section(t, r"\n2 ?[°o]? ?[-–]? ?Rendement butoir ?:?\s*\n", r"\n3 ?[°o]? ?[-–]? ?\w")),
            "roles": roles_of(section(t, r"\nV\.? ?[-–−]? ?Encépagements?\.?\s*\n", r"\nVI\.? ?[-–−]")),
            "proportions": proportion_rules(t), "irrigation": irrigation_of(t)}


def key(n):
    n = re.sub(r"[^\w]+", " ", n.lower())
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]+", " ", n).strip()


def cahier_name(text):
    m = re.search(r"appellation d.origine contr[ôo]l[ée]e\s*«\s*([^»]{2,80}?)\s*»", text[:3000], re.I)
    return m.group(1) if m else None


def same_name(cahier, register_name):
    """The cahier's own AOC name must be the register name (or one of its "/" alternatives), allowing for spelling
    slips (ratio >= 0.88) and for a name the cahier prefixes with its parent ("Minervois-La Livinière")."""
    import difflib
    c = key(cahier)
    for alt in register_name.split("/"):
        a = key(alt)
        if c == a or difflib.SequenceMatcher(None, c, a).ratio() >= 0.88 or (c.endswith(" " + a) and len(a) > 5):
            return True
    return False


def grape_ref(name, reg):
    g = reg.get("grapes") or {}
    names = {gid: g.get("spec_names", {}).get(gid, gid.replace("-", " ")) for gid in g.get("permitted", [])}
    k = key(name)
    for gid, n in names.items():
        if key(n) == k or key(gid) == k:
            return {"name": name[:1].upper() + name[1:], "id": gid}
    return {"name": name[:1].upper() + name[1:]}


def main():
    by_reg = {}
    for f in REG.glob("fr-*.json"):
        r = json.loads(f.read_text())
        rid = r["classification"].get("register_id")
        if rid:
            by_reg[rid] = f
    n_y = n_r = n_i = 0
    skipped, yield_conflicts, irr_conflicts = [], [], []
    for meta_f in sorted(CAH.glob("PDO-FR-*.json")):
        meta = json.loads(meta_f.read_text())
        f = by_reg.get(meta["fileName"])
        docs = [d for d in meta["docs"] if d.get("text_file")]
        if not f or not docs:
            continue
        doc = docs[-1]  # the newest specification listed
        text = (CAH / doc["text_file"]).read_text()
        cn = cahier_name(text)
        if not cn or not same_name(cn, meta["name"]):
            skipped.append((meta["fileName"], meta["name"], cn))  # eAmbrosia attached another AOC's cahier: do not use
            continue
        p = parse(text)
        v = re.search(r"homologu[ée]e?\s+par\s+(?:le\s+)?d[ée]cret\s+n°\s*[\d-]+\s+du\s+(\d{1,2}(?:er)?\s+\w+\s+\d{4})", text[:3000])
        ver = v.group(1) if v else None
        src = {"url": doc["url"], "title": f"Cahier des charges ({meta['fileName']}, eAmbrosia attachment {doc['uri']})",
               "publisher": "INAO / Ministère de l'Agriculture, via European Commission eAmbrosia", "accessed": doc["accessed"],
               "tier": "official"}
        r = json.loads(f.read_text())
        st = r.setdefault("styles", {"sources": []})
        ru = st.setdefault("rules", {})
        changed = False
        base, ceil = dict(p["base"]), dict(p["ceiling"])
        vals = set(base.values()) | set(ceil.values())
        mx = ru.get("max_yield_hl_ha")
        if p["base"] and p["ceiling"] and set(base) == set(ceil) and mx is not None and not any(abs(mx - v) < 0.5 for v in vals):
            yield_conflicts.append((r["id"], mx, p["base"], p["ceiling"]))  # the 2021 snapshot differs: maybe amended since; keep it
        elif p["base"] and p["ceiling"] and set(base) == set(ceil):
            ru["yields"] = [{"wine": w, "wine_en": en_label(w), "base_hl_ha": base[w], "ceiling_hl_ha": ceil[w]} for w, _ in p["base"]]
            ru["yields_source"] = {**src, "note": f"Version homologated by decree of {ver}; later amendments may change these figures." if ver
                                   else "Later amendments may change these figures."}
            n_y += 1
            changed = True
        if p["roles"]:
            g = r.setdefault("grapes", {"sources": []})
            g["roles"] = [{"wine": x["wine"], "wine_en": en_label(x["wine"]),
                           **{k: [grape_ref(n, r) for n in x[k]] for k in ("principal", "complementary", "accessory", "other") if x[k]}}
                          for x in p["roles"]]
            mapped = {x["id"] for role in g["roles"] for k in ("principal", "complementary", "accessory", "other") for x in role.get(k, []) if "id" in x}
            later = sorted(set(g.get("permitted", [])) - mapped)
            if later:  # permitted in the 2021 register snapshot but not named in this cahier version (added by amendment)
                g["roles_not_in_version"] = later
            else:
                g.pop("roles_not_in_version", None)
            g["roles_version"] = ver
            if p["proportions"]:
                g["proportion_rules"] = {"text": p["proportions"], "lang": "fr"}
            g["roles_source"] = src
            n_r += 1
            changed = True
        if p["irrigation"] and ru.get("irrigation") and (ru["irrigation"] == "prohibited") != (p["irrigation"] == "prohibited"):
            irr_conflicts.append((r["id"], ru["irrigation"], p["irrigation"]))  # the newer snapshot differs: keep it
        elif p["irrigation"]:
            ru["irrigation"] = "prohibited" if p["irrigation"] == "prohibited" else "allowed"
            ru["irrigation_rule"] = "prohibited" if p["irrigation"] == "prohibited" else "may_be_authorised_D645-5"
            ru["irrigation_source"] = src
            n_i += 1
            changed = True
        if changed:
            f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print("yields left as they were (the 2021 register snapshot has another figure):", yield_conflicts)
    print("irrigation left as it was (the newer snapshot differs):", irr_conflicts)
    print(f"France cahiers: yields {n_y}, grape roles {n_r}, irrigation {n_i}; skipped (cahier names another AOC or none):", skipped)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for fn in sys.argv[1:]:
            print(fn, json.dumps(parse(pathlib.Path(fn).read_text()), ensure_ascii=False))
    else:
        main()
