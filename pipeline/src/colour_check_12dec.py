"""Record the 12 Dec 2026 search for berry colour of the grapes that had none.

Owner's ask (12 Dec 2026): update the data of the grapes with no berry colour from
the sources, then give them the colour drawing. Rule: no colour without a source.
Result of the search: VIVC (read in a browser, passport-data search of all 50
variety numbers) gives no berry colour for any of them; no other source checked
states a colour for these exact varieties, so none gets a drawing.
"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
G = ROOT / "data" / "grapes"
ACC = "2026-12-12"
VIVC_GRID = {"title": "VIVC passport-data search, all 50 variety numbers (berry colour column empty for every one)",
             "url": "https://www.vivc.de/index.php?r=passport%2Findex",
             "publisher": "Vitis International Variety Catalogue (VIVC), JKI Geilweilerhof", "accessed": ACC}
COMMON = ["VIVC passport data (12 Dec 2026)", "Wikidata (no colour statement)"]
EXTRA = {
    "amos": ["Hedrick, The Grapes of New York (1908): entry gives no colour"],
    "gamay-teinturier-desbaillet-garnier": ["INRAE grapevine collection and Italian Vitis Grinzane database: only other Gamay teinturiers listed"],
    "olmo-f-2-7": ["Olmo, California Agriculture (1980): selection not described"],
    "riparia-south-haven": ["Hedrick (1908) describes the species, not this selection"],
}
UTIL = {"new-york-10805": "WINE GRAPE, TABLE GRAPE"}  # VIVC passport-data search, 12 Dec 2026
OK = {"blanc", "noir", "rouge", "rose", "gris"}
n = 0
for f in sorted(G.glob("*.json")):
    if f.name == "index.json":
        continue
    g = json.loads(f.read_text())
    if g.get("berry_colour") in OK:
        continue
    g["berry_colour_search"] = {"accessed": ACC, "found": False,
                                "checked": COMMON + EXTRA.get(g["id"], []), "source": VIVC_GRID}
    if g["id"] in UTIL:
        g["utilization"] = UTIL[g["id"]]
        src = dict(VIVC_GRID, title="VIVC passport-data search: utilization wine grape and table grape", tier="scholarly")
        if src not in g.setdefault("identity_sources", []):
            g["identity_sources"].append(src)
    f.write_text(json.dumps(g, ensure_ascii=False, indent=1) + "\n")
    n += 1
print("updated", n)
