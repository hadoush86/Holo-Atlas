"""Deterministic romanisation for search and slugs (never shown as an official name).

- Greek: ELOT 743 / ISO 843 (type 1, transcription) — the standard used by Greek and EU administrations.
- Bulgarian: Bulgarian Streamlined System (Transliteration Act 2009), incl. final -ия -> -ia.
"""
import re
import unicodedata

_GR_DI = [("ου", "ou"), ("γγ", "ng"), ("γξ", "nx"), ("γχ", "nch"), ("μπ", "mp"), ("ντ", "nt"), ("γκ", "gk"),
          ("θ", "th"), ("χ", "ch"), ("ψ", "ps")]
_GR = dict(zip("αβγδεζηικλμνξοπρσςτυφω", ["a", "v", "g", "d", "e", "z", "i", "i", "k", "l", "m", "n", "x", "o", "p",
                                           "r", "s", "s", "t", "y", "f", "o"]))
_VOICELESS = set("θκξπσςτφχψ")


def _strip(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def greek(s):
    out, words = [], re.split(r"(\s+|-)", s)
    for w in words:
        lw = _strip(w.lower())
        # αυ/ευ/ηυ: av/ev/iv before voiced or vowel, af/ef/if before voiceless or at end
        def au(m):
            nxt = m.string[m.end():m.end() + 1]
            base = {"α": "a", "ε": "e", "η": "i"}[m.group(1)]
            return base + ("f" if (not nxt or nxt in _VOICELESS) else "v")
        lw = re.sub(r"([αεη])υ", au, lw)
        if lw.startswith("μπ"):
            lw = "b" + lw[2:]
        if lw.startswith("ντ"):
            lw = "d" + lw[2:]
        for a, b in _GR_DI:
            lw = lw.replace(a, b)
        lw = "".join(_GR.get(c, c) for c in lw)
        out.append(lw.capitalize() if w[:1].isupper() else lw)
    return "".join(out)


_BG = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k",
       "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h",
       "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sht", "ъ": "a", "ь": "y", "ю": "yu", "я": "ya"}


def bulgarian(s):
    def word(w):
        lw = w.lower()
        lw = re.sub(r"ия$", "ia", lw)
        r = "".join(_BG.get(c, c) for c in lw)
        return r.capitalize() if w[:1].isupper() else r
    return "".join(word(w) for w in re.split(r"(\s+|-)", s))


def romanise(s, lang=None):
    if re.search(r"[Ͱ-Ͽἀ-῿]", s):
        return greek(s)
    if re.search(r"[Ѐ-ӿ]", s):
        return bulgarian(s)
    return None


if __name__ == "__main__":
    for t in ["Τριφυλία", "Ραψάνη", "Μαυροδάφνη Πατρών", "Νεμέα", "Σαντορίνη", "Ευβοια", "Μαντινεία", "Μπαμπάτσα",
              "Мелник", "Тракийска низина", "Дунавска равнина", "Сакар", "Свищов"]:
        print(t, "->", romanise(t))
