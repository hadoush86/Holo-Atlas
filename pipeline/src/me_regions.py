"""Middle East wine areas. (1) Turkey's only nationally registered wine geographical indication (TÜRKPATENT).
(2) Wine-growing areas where no legal appellation system exists (Lebanon, Jordan, Palestine, Syria,
Egypt, Iraq). Israel is excluded by project rule.

None of these countries has a register of wine appellations that could be reached. Lebanon's Union Vinicole du
Liban is a producers' association without regulatory power; Jordan, Palestine, Syria, Egypt and Iraq have no wine
appellation law. So each record is a wine-growing area or producer site as named in secondary sources (encyclopedia,
news, trade press), tier "secondary", with status "unregulated". Locations are a single point at the GeoNames
feature the area or producer is named after (approximate, no outline); local names are the standard Arabic
spelling of the place name.

Run after build_regions.py: .venv/bin/python pipeline/src/me_regions.py   (then build_web as usual)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "data/regions"
GN = ROOT / "pipeline/raw/geonames"
ACC = "2026-12-12"


def src(url, title, publisher, note=None):
    s = {"url": url, "title": title, "publisher": publisher, "accessed": ACC, "tier": "secondary"}
    if note:
        s["note"] = note
    return s


W_LB = src("https://en.wikipedia.org/wiki/Lebanese_wine", "Lebanese wine", "Wikipedia")
W_JO = src("https://en.wikipedia.org/wiki/Jordanian_wine", "Jordanian wine", "Wikipedia")
W_ZU = src("https://en.wikipedia.org/wiki/Zumot_Winery", "Zumot Winery", "Wikipedia")
TOI = src("https://www.timesofisrael.com/from-bible-to-revival-meet-jordans-desert-winemakers/",
          "From Bible to revival: Meet Jordan's desert winemakers", "The Times of Israel (AFP)")
W_PS = src("https://en.wikipedia.org/wiki/Palestinian_wine", "Palestinian wine", "Wikipedia")
BOELL = src("https://ps.boell.org/en/2021/08/21/wine-palestine", "Wine in Palestine", "Heinrich Böll Stiftung, Palestine & Jordan office")
W_SY = src("https://en.wikipedia.org/wiki/Domaine_de_Bargylus", "Domaine de Bargylus", "Wikipedia")
DEC_SY = src("https://www.decanter.com/wine-news/first-syrian-wine-in-uk-32134/", "First Syrian wine to hit UK", "Decanter")
W_EG = src("https://en.wikipedia.org/wiki/Egyptian_wine", "Egyptian wine", "Wikipedia")
VOA = src("https://www.voanews.com/a/meet-kurdistan-s-queen-of-winemaking-/7031217.html",
          "Meet Kurdistan's queen of winemaking", "Voice of America")
KC = src("https://kurdistanchronicle.com/b/2661", "Kurdistan Chronicle feature on Shaqlawa wine", "Kurdistan Chronicle")

NO_LAW = {"LB": "Lebanon has no wine appellation law; the Union Vinicole du Liban (1997) is a producers' association "
                "without regulatory power. Area as named in secondary sources.",
          "JO": "Jordan has no wine appellation law. Vineyard area of the country's two commercial wineries, as named "
                "in secondary sources.",
          "PS": "Palestine has no wine appellation law. Producer site as named in secondary sources.",
          "SY": "Syria has no wine appellation law. Site of the country's only commercial vineyard (as of 2023) as "
                "named in secondary sources.",
          "EG": "Egypt has no wine appellation law. Vineyard area as named in secondary sources.",
          "IQ": "Iraq has no wine appellation law. Producer area in the Kurdistan Region as named in secondary sources."}

# id, English name, country, GeoNames (file, id), half-size of the framing box in degrees, level, what the sources say, sources
AREAS = [
    ("lb-bekaa-valley", "Bekaa Valley", "LB", ("LB", 280281), 0.35, "Wine-growing area",
     "High plain between the Mount Lebanon and Anti-Lebanon ranges; its eastern agricultural areas supply most of "
     "Lebanon's wine (Château Ksara's first vines were planted by Jesuits near Zahlé in 1857).", [W_LB]),
    ("lb-batroun", "Batroun", "LB", ("LB", 280328), 0.12, "Wine-growing area",
     "Batroun District, North Lebanon: one of the high-altitude areas named beside the Bekaa.", [W_LB]),
    ("lb-mount-lebanon", "Mount Lebanon", "LB", ("LB", 273607), 0.2, "Wine-growing area",
     "Mount Lebanon: one of the high-altitude areas named beside the Bekaa.", [W_LB]),
    ("lb-jezzine", "Jezzine", "LB", ("LB", 273360), 0.1, "Wine-growing area",
     "Southern Lebanon, particularly Jezzine: one of the high-altitude areas named beside the Bekaa.", [W_LB]),
    ("jo-mafraq", "Mafraq", "JO", ("JO", 250582), 0.15, "Wine-growing area",
     "Both Jordanian wineries (Zumot / Saint George and Haddad / Jordan River) have vineyards in Mafraq, northern "
     "Jordan.", [W_JO, TOI]),
    ("jo-madaba", "Madaba", "JO", ("JO", 248370), 0.1, "Wine-growing area",
     "Site of Zumot's first vineyard (1996), named after the Saint George church in Madaba.", [W_ZU, TOI]),
    ("jo-jerash", "Jerash", "JO", ("JO", 248875), 0.1, "Wine-growing area",
     "Zumot also sources grapes from vineyards in Jerash.", [W_ZU]),
    ("ps-cremisan", "Cremisan (Beit Jala)", "PS", ("PS", 284324), 0.06, "Producer site",
     "Cremisan, a Salesian monastery near Bethlehem (Beit Jala) making wine since 1885, the oldest winery in "
     "Palestine.", [W_PS, BOELL]),
    ("ps-taybeh", "Taybeh", "PS", ("PS", 7870314), 0.06, "Producer site",
     "Taybeh Winery (Khoury family, Taybeh Brewery), Ramallah governorate.", [W_PS, BOELL]),
    ("sy-jebel-ansariyeh", "Jebel Ansariyeh (Bargylus)", "SY", ("SY", 174027), 0.2, "Producer site",
     "Domaine de Bargylus (Saadé family, first vintage 2006) on the slopes of Jebel al-Ansariyeh, the coastal range "
     "near Latakia once called Mount Bargylus; Syria's only commercial vineyard as of 2023.", [W_SY, DEC_SY]),
    ("eg-alexandria", "Alexandria hinterland", "EG", ("EG", 361058), 0.2, "Wine-growing area",
     "Nestor Gianaclis founded Egypt's first modern vineyard south of Alexandria in 1882; Gianaclis Vineyards "
     "replanted vines around Alexandria from 2004.", [W_EG]),
    ("eg-beni-hasan", "Beni Hasan (Nile valley)", "EG", ("EG", 359244), 0.1, "Wine-growing area",
     "Koroum of the Nile grows its grapes by the Nile in central Egypt, near Beni Hasan.", [W_EG]),
    ("eg-luxor", "Luxor", "EG", ("EG", 360502), 0.12, "Wine-growing area",
     "Gianaclis Vineyards replanted vines around Luxor from 2004.", [W_EG]),
    ("iq-shaqlawa", "Shaqlawa", "IQ", ("IQ", 91083), 0.08, "Wine-growing area",
     "Small-scale grape wine made and sold in Shaqlawa, Kurdistan Region.", [VOA, KC]),
]

# Arabic names: standard Arabic spellings of the place names (the GeoNames country dumps carry no language tag on
# alternate names, so those are not used).
ARABIC = {"lb-bekaa-valley": "سهل البقاع", "lb-batroun": "البترون", "lb-mount-lebanon": "جبل لبنان", "lb-jezzine": "جزين",
          "jo-mafraq": "المفرق", "jo-madaba": "مادبا", "jo-jerash": "جرش", "ps-taybeh": "الطيبة",
          "eg-alexandria": "الإسكندرية", "eg-beni-hasan": "بني حسن", "eg-luxor": "الأقصر", "iq-shaqlawa": "شقلاوة"}


def geonames(cc, gid):
    for line in open(GN / f"{cc}.txt", encoding="utf-8"):
        f = line.split("\t")
        if f[0] == str(gid):
            return {"name": f[1], "lat": float(f[4]), "lon": float(f[5]), "code": f"{f[6]}.{f[7]}"}
    raise SystemExit(f"GeoNames {cc} {gid} not found")


def main():
    for rid, en, cc, (gcc, gid), half, level, what, sources in AREAS:
        g = geonames(gcc, gid)
        gsrc = src(f"https://download.geonames.org/export/dump/{gcc}.zip", f"GeoNames gazetteer ({gcc}.zip)", "GeoNames (CC BY 4.0)")
        name = {"local": ARABIC[rid], "en": en} if rid in ARABIC else {"local": en}
        rec = {
            "id": rid, "name": name, "country": cc, "parent": None, "children": [],
            "classification": {"scheme": "No legal appellation system (wine-growing area named in secondary sources)",
                               "level": level, "eu_type": None, "status": "unregulated",
                               "status_note": NO_LAW[cc] + " " + what, "governing_body": None},
            "identity_sources": sources,
            "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["boundary", "grapes", "all content groups"]},
            "location": {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                         "centroid": [round(g["lon"], 5), round(g["lat"], 5)],
                         "bbox": [round(g["lon"] - half, 5), round(g["lat"] - half, 5), round(g["lon"] + half, 5), round(g["lat"] + half, 5)],
                         "sources": sources + [gsrc],
                         "boundary_note": f"Point at the place the area is named after (GeoNames: {g['name']}, feature {g['code']}); "
                                          "no defined boundary exists."},
        }
        if cc == "PS":
            rec["political_note"] = ("West Bank, under Israeli occupation since 1967; part of the State of Palestine as "
                                     "recognised by most UN member states. The app records this note and takes no position.")
        (REG / f"{rid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n")
        print(rid, name["local"], g["name"], g["code"])


# Turkey: the TÜRKPATENT geographical-indication database (https://ci.turkpatent.gov.tr/cografi-isaretler), product
# group 44 "Biralar ve diğer alkollü içkiler" and a search for "şarabı"/"şarap", holds one Turkish wine GI (the other
# wine names there are foreign: Bordeaux, Douro, Champagne). The many "... Üzümü" GIs are table or drying grapes.
TP_SRC = {"url": "https://ci.turkpatent.gov.tr/cografi-isaretler/7002", "title": "Avşa Adakarası Şarabı, mahreç işareti No 1735 (registered 07.05.2025)",
          "publisher": "TÜRKPATENT (Turkish Patent and Trademark Office), geographical indications register", "accessed": ACC, "tier": "official",
          "note": "Registration document saved as pipeline/raw/tr_turkpatent/avsa_1735.pdf "
                  "(https://ci.turkpatent.gov.tr/files/legacy/GeographicalSigns/be78d42c-1b53-4376-921a-dac1c9fadb18.pdf)."}
TR_NOTE = ("English translation of the official Turkish text by the AI assistant that built this dataset (the offline machine "
           "translation was unusable); the Turkish original is authoritative.")
TR_TEXTS = {
    "wine": ("Avşa Adakarası Şarabı is the wine obtained by processing the Avşa Adakarası grape. Its total tannin content is "
             "3.47–5.99 g/l, a value that comes from the genetic make-up of the grape; the island's windiness and dry growing "
             "season have influenced the tannin content.\n\nWines made from the Avşa Adakarası grape are generally dry. Total "
             "acidity of 7.25–10.85 g/l and total tannin of 3.47–5.99 g/l are slightly higher than in an average red wine, "
             "owing to the variety, climate, soil and length of maceration.",
             "Avşa Adakarası Şarabı; Avşa Adakarası Üzümünün işlenmesi ile elde edilen şaraptır. Avşa Adakarası Şarabında bulunan "
             "toplam tanen miktarı 3,47-5,99 g/l aralığındadır. Bu değer Avşa Adakarası Üzümünün genetik yapısından kaynaklanır. "
             "Adanın rüzgârlı ve vejetasyon döneminin kuru olması tanen miktarını etkilemiştir.\n\nAvşa Adakarası Üzümünden üretilen "
             "şaraplar genel olarak sek şarap değerleri içerisinde bulunmuştur. Avşa Adakarası Şarabının belirlenen toplam asit miktarı "
             "7,25 - 10,85 g/l, toplam tanen miktarı 3,47 - 5,99 g/l aralığındadır. Tanen ve asit miktarları ortalama bir kırmızı "
             "şaraptan biraz yüksektir ve bu durum çeşit özelliği, iklim, toprak ve maserasyon süresi uygulamalarından kaynaklanır."),
    "link": ("The wine has an important place in the culinary culture and economy of Avşa island; for these reasons its "
             "reputation is linked to the geographical area.",
             "Avşa adasının mutfak kültüründe ve ekonomisinde önemli bir yere sahiptir. Bu sebeplerle coğrafi sınır ile ün bağı bulunur."),
}


def turkey():
    g = geonames("TR", 738613)  # Avşa Adası, T.ISL
    gsrc = src("https://download.geonames.org/export/dump/TR.zip", "GeoNames gazetteer (TR.zip)", "GeoNames (CC BY 4.0)")
    ts = dict(TP_SRC, note=TP_SRC["note"] + " " + TR_NOTE)
    rec = {
        "id": "tr-avsa-adakarasi-sarabi", "name": {"local": "Avşa Adakarası Şarabı", "en": "Avşa Adakarası wine"}, "country": "TR",
        "parent": None, "children": [],
        "classification": {"scheme": "Turkey: geographical indications under Industrial Property Law No 6769 (TÜRKPATENT)",
                           "level": "Mahreç işareti (geographical indication)", "eu_type": None, "register_id": "TÜRKPATENT 1735",
                           "status": "registered", "year_created": {"value": 2025, "unit": "year", "sources": [TP_SRC], "note": "Registered 07.05.2025, protected from 20.06.2022 (application C2022/000191)."},
                           "governing_body": "Erdek Ticaret Odası (Erdek Chamber of Commerce), registrant",
                           "status_note": "Turkey's only nationally registered wine geographical indication as of December 2026. "
                                          "Geographical area: Avşa island, Marmara district, Balıkesir province. Red dry wine from the Avşa Adakarası grape."},
        "identity_sources": [TP_SRC],
        "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["boundary", "all content groups"]},
        "grapes": {"unresolved": [{"name": "Avşa Adakarası"}],
                   "note": "Single variety: Avşa Adakarası (as named in the registration); not yet matched to a VIVC record in this dataset.",
                   "sources": [TP_SRC]},
        "official_texts": {k: {"text": en, "original": orig, "lang": "tr", "machine_translated": True, "translated_by": "assistant",
                               "sources": [ts]} for k, (en, orig) in TR_TEXTS.items()},
        "location": {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                     "centroid": [round(g["lon"], 5), round(g["lat"], 5)],
                     "bbox": [round(g["lon"] - 0.05, 5), round(g["lat"] - 0.04, 5), round(g["lon"] + 0.05, 5), round(g["lat"] + 0.04, 5)],
                     "sources": [TP_SRC, gsrc],
                     "boundary_note": "The registered area is the whole of Avşa island; shown as the GeoNames island point (Avşa Adası, T.ISL), not an outline."},
    }
    (REG / f"{rec['id']}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n")
    print(rec["id"], g["name"])


if __name__ == "__main__":
    main()
    turkey()
