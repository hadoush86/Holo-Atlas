"""Official descriptive texts for EU wine PDOs/PGIs from their eAmbrosia single documents.

Two sections of each single document (pipeline/raw/specs/*_sd0.txt):
  - section 2, the description of the wine(s): the official tasting description;
  - the "link with the geographical area" section: natural and human factors, history.
They are written in the language of the member state. Each is translated offline with Argos Translate
(open-source machine translation, no text leaves this machine) and stored with the original, labelled as a machine
translation of the official text. Croatian has no Argos model: those stay in Croatian.

Stage 1 (slow, cached): .venv/bin/python pipeline/src/official_texts.py translate [workers]
Stage 2 (writes regions): .venv/bin/python pipeline/src/official_texts.py apply
"""
import json, re, sys
from pathlib import Path
from multiprocessing import Pool

ROOT = Path(__file__).resolve().parents[2]
SPECS, OUT, REG = ROOT / "pipeline/raw/specs", ROOT / "pipeline/raw/specs_en", ROOT / "data/regions"
OUT.mkdir(exist_ok=True)
LANG = {"AT": "de", "DE": "de", "LU": "de", "IT": "it", "FR": "fr", "GR": "el", "CY": "el", "PT": "pt", "RO": "ro", "HU": "hu",
        "CZ": "cs", "SK": "sk", "SI": "sl", "BG": "bg", "NL": "nl", "DK": "da", "PL": "pl", "HR": None, "GB": "en", "MT": "en", "BE": None}
LIMIT = {"desc": 1400, "link": 2600}

LINK = re.compile(r"LINK|LIEN|LEGAME|COLLEGAMENTO|ZUSAMMENHANG|RELA[ÇC][ÃA]O|LIGA[ÇC][ÃA]O|LEG[ĂA]TUR|Δ[ΕΈ]ΣΜ|ΣΥΝΔ[ΕΈ]Σ|KAPCSOLAT|"
                  r"VAZBA|VAZB|S[ÚU]VISLOS|POVEZAN|ВРЪЗКА|VERBAND|SAMENHANG|FORBINDELSE|ZWI[ĄA]ZEK|VEZ", re.I)
DESC = re.compile(r"DESCRI|BESCHREIB|ΠΕΡΙΓΡΑΦ|LE[ÍI]R[ÁA]S|POPIS|OPIS|ОПИСАНИЕ|BESCHRIJVING|BESKRIVELSE|DESCRIEREA|DESCRIÇÃO", re.I)
NOISE = re.compile(r"(P[DG][OI]-[A-Z]{2}-[A-Z0-9]+|Ref\. Ares|^\d+\s*/\s*\d+$|TECHNISCHE UNTERLAGE|FASCICOLO TECNICO|DOSSIER TECHNIQUE|"
                   r"TECHNICAL FILE|ΤΕΧΝΙΚ[ΟΌ]Σ Φ[ΑΆ]ΚΕΛΟΣ|PROCESSO T[ÉE]CNICO|DOSAR TEHNIC|M[ŰU]SZAKI DOKUMENT|TECHNICK[ÁA] DOKUMENTACE|"
                   r"TECHNICK[ÁA] DOKUMENT|TEHNI[ČC]NA DOKUMENTACIJA|ТЕХНИЧЕСКО ДОСИЕ|TECHNISCH DOSSIER|TEKNISK DOSSIER|DOKUMENTACJA TECHNICZNA|"
                   r"^label\.|^Page \d|^Seite \d)", re.I)
HEAD = re.compile(r"^(\d{1,2})\.\s+(\S.*)$")


def sections(text):
    """Numbered top-level headings of the single document -> (number, title, body)."""
    lines = [l.rstrip() for l in text.splitlines()]
    heads = []
    for i, l in enumerate(lines):
        m = HEAD.match(l.strip())
        if m and l.strip() == l.strip().upper() and len(m.group(2)) > 6:  # headings are in capitals
            heads.append((i, int(m.group(1)), m.group(2)))
    out = []
    for k, (i, n, t) in enumerate(heads):
        j = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        out.append((n, t, lines[i + 1: j]))
    return out


def clean(body, limit):
    paras, cur = [], []
    for l in body:
        s = l.strip()
        if not s or NOISE.search(s):
            if cur and not s:
                paras.append(" ".join(cur)); cur = []
            continue
        cur.append(s)
    if cur:
        paras.append(" ".join(cur))
    txt = "\n\n".join(re.sub(r"\s+", " ", p).replace("- ", "-") for p in paras if len(p) > 2)
    txt = re.sub(r"(\w)- (\w)", r"\1\2", txt)
    if len(txt) > limit:  # cut at a sentence end
        cut = txt[:limit]
        k = max(cut.rfind(". "), cut.rfind(".\n"))
        txt = (cut[:k + 1] if k > limit * 0.5 else cut) + " …"
    return txt.strip()


def extract(f):
    secs = sections(f.read_text(errors="ignore"))
    desc = next((b for n, t, b in secs if n == 2 and DESC.search(t)), None) or next((b for n, t, b in secs if DESC.search(t)), None)
    link = next((b for n, t, b in secs if LINK.search(t) and n >= 6), None)
    return (clean(desc, LIMIT["desc"]) if desc else None), (clean(link, LIMIT["link"]) if link else None)


def detect_be(t):
    fr = len(re.findall(r"\b(le|la|les|des|et|du|vin)\b", t, re.I)); nl = len(re.findall(r"\b(de|het|een|van|en|wijn)\b", t, re.I))
    return "fr" if fr >= nl else "nl"


_tr = {}


def translate(text, lang):
    if lang in (None, "en") or not text:
        return text
    import argostranslate.translate as T
    if lang not in _tr:
        _tr[lang] = T.get_translation_from_codes(lang, "en")
    return "\n\n".join(_tr[lang].translate(p) for p in text.split("\n\n"))


def work(f):
    out = OUT / (f.stem.replace("_sd0", "") + ".json")
    if out.exists():
        return f.stem, "cached"
    cc = f.stem.split("-")[1]
    desc, link = extract(f)
    lang = LANG.get(cc, "xx")
    if cc == "BE":
        lang = detect_be((desc or "") + (link or ""))
    rec = {"file": f.name, "lang": {"HR": "hr"}.get(cc, lang), "desc": desc, "link": link,
           "desc_en": translate(desc, lang) if lang else None, "link_en": translate(link, lang) if lang else None,
           "translated": bool(lang and lang != "en")}
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    return f.stem, "ok"


LANGNAME = {"de": "German", "it": "Italian", "fr": "French", "el": "Greek", "pt": "Portuguese", "ro": "Romanian", "hu": "Hungarian", "cs": "Czech",
            "sk": "Slovak", "sl": "Slovenian", "bg": "Bulgarian", "nl": "Dutch", "da": "Danish", "pl": "Polish", "hr": "Croatian", "en": "English"}


# Fixed renderings of wine terms the offline model gets wrong (applied to the English text only, whole words).
GLOSSARY = [(r"\bquiet (red|white|rosé|rosy|wines?)\b", r"still \1"), (r"\bQuiet (red|white|rosé|rosy|wines?)\b", r"Still \1"), (r"\brosy wines?\b", "rosé wines"),
            (r"\brosy\b(?= and| or| wine)", "rosé"), (r"\bsparkling quality wines?\b", "quality sparkling wine")]


# Cleanup of slips the offline model makes (audit item 6): doubled bullets, a misspelt grape, "him/his" for a place,
# and words it repeats ("total total", "stone stone stone"); colour words are kept because "[white white]" renders
# a French term (blanc de blancs) that a cleanup would lose.
GLOSSARY += [(r"•\s*·|·\s*•|••", "•"), (r"\bGenache N\b", "Grenache N"),
             (r"\ballows him to express his\b", "allows it to express its"), (r"\bgives him\b", "gives it")]
KEEP_DOUBLE = {"white", "black", "red", "rosé"}


def fix_terms(t):
    for a, b in GLOSSARY:
        t = re.sub(a, b, t)
    t = re.sub(r"\b([a-z]{4,})(?: \1\b)+", lambda m: m.group(0) if m.group(1) in KEEP_DOUBLE else m.group(1), t)
    return t.replace("still rosy", "still rosé")


def apply():
    n = 0
    for p in REG.glob("*.json"):
        if p.name == "index.json":
            continue
        r = json.loads(p.read_text())
        m = re.match(r"(P[DG][OI]-[A-Z]{2}-[A-Z0-9]+)", r["classification"].get("register_id") or "")
        c = OUT / f"{m.group(1)}.json" if m else None
        if not c or not c.exists():
            continue
        t = json.loads(c.read_text())
        if not (t["desc"] or t["link"]):
            continue
        lang = LANGNAME.get(t["lang"], t["lang"])
        how = (f"Machine translation (Argos Translate, offline) of the official {lang} text; the original is shown alongside."
               if t["translated"] else f"Official text in {lang}" + ("" if t["lang"] == "en" else " (no offline translation model for this language)."))
        src = {"url": "https://ec.europa.eu/agriculture/eambrosia/geographical-indications-register/",
               "title": f"eAmbrosia single document {m.group(1)}", "publisher": "European Commission, eAmbrosia (EU geographical indications register)",
               "accessed": "2026-12-12", "tier": "official", "note": f"Text saved as pipeline/raw/specs/{t['file']}. {how}"}
        ot = {}
        if t["desc"]:
            ot["wine"] = {"text": fix_terms(t["desc_en"]) if t["desc_en"] else t["desc"], "original": t["desc"] if t["translated"] else None, "lang": t["lang"],
                          "machine_translated": t["translated"], "translated_by": "argos" if t["translated"] else None, "sources": [src]}
        if t["link"]:
            ot["link"] = {"text": fix_terms(t["link_en"]) if t["link_en"] else t["link"], "original": t["link"] if t["translated"] else None, "lang": t["lang"],
                          "machine_translated": t["translated"], "translated_by": "argos" if t["translated"] else None, "sources": [src]}
        r["official_texts"] = ot
        p.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
        n += 1
    print("regions with official texts:", n)


if __name__ == "__main__":
    if sys.argv[1] == "translate":
        files = sorted(SPECS.glob("*_sd0.txt"))
        with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 3) as pool:
            for i, (stem, st) in enumerate(pool.imap_unordered(work, files), 1):
                if i % 25 == 0:
                    print(i, "/", len(files), flush=True)
        print("done", flush=True)
    elif sys.argv[1] == "extract-test":
        for f in sys.argv[2:]:
            d, l = extract(SPECS / f)
            print("==", f, "\nDESC:", (d or "NONE")[:500], "\nLINK:", (l or "NONE")[:700])
    else:
        apply()
