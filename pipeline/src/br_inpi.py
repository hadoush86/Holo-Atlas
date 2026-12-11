"""Brazil: wine geographical indications registered by INPI (Instituto Nacional da Propriedade Industrial).

Source: INPI's technical sheets of registered geographical indications ("Fichas técnicas de indicações geográficas",
https://www.gov.br/inpi/pt-br/servicos/indicacoes-geograficas/fichas-tecnicas-de-indicacoes-geograficas). All 173 sheets were
downloaded (pipeline/raw/br_inpi/fichas/, index.json) and filtered by the product they name; 13 are wine (vinho, espumante).
Each sheet gives the name, kind (IP = indicação de procedência, DO = denominação de origem), registration number, grant date,
product and the delimitation of the area in words.

Locations (all from IBGE's official meshes, servicodados.ibge.gov.br, cached in pipeline/raw/br_inpi/ibge/):
  - where the sheet says the limits ARE municipal limits (Santa Catarina, Vale do São Francisco, Bituruna): the union of those
    municipalities, not flagged approximate
  - Campanha Gaúcha: the municipalities and districts it names in full; the two districts it includes only in part
    (Torquato Severo, Joca Tavares) are left out, so the outline is flagged approximate
  - otherwise (limits drawn by watersheds, altitude or field survey): the municipalities named, clipped to the box of the
    extreme coordinates the sheet states where it states them; flagged approximate

Permitted varieties are set in each IG's "Caderno de Especificações Técnicas" (linked from the sheet) and are not parsed yet.

Run after build_regions.py: .venv/bin/python pipeline/src/br_inpi.py   (then build_web as usual)
"""
import json, math, re, subprocess, time, unicodedata
from pathlib import Path
import requests
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline/raw/br_inpi"
IBGE = RAW / "ibge"
REG = ROOT / "data/regions"
BND = ROOT / "data/boundaries/br"
ACC = "2026-12-11"
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
SHEETS = "https://www.gov.br/inpi/pt-br/servicos/indicacoes-geograficas/fichas-tecnicas-de-indicacoes-geograficas"
IBGE_SRC = {"url": "https://servicodados.ibge.gov.br/api/docs/malhas?versao=3", "title": "IBGE municipal meshes (API v3); districts from the 2022 census district shapefile (geoftp.ibge.gov.br)",
            "publisher": "IBGE, Instituto Brasileiro de Geografia e Estatística", "accessed": ACC, "tier": "official"}

# sheet file -> our id, and the area as the sheet states it
WINE = {
    "copy_of_ValedosVinhedosIP.pdf": {"id": "br-vale-dos-vinhedos-ip", "uf": "RS", "mun": ["Bento Gonçalves", "Garibaldi", "Monte Belo do Sul"],
                                      "box": (-51.65, -29.25, -51.5, -29.13),
                                      "box_note": "The sheet's extreme coordinates are garbled (\"20º38’ e 29º15’ Oeste\"), so the municipalities are clipped to the box the DO sheet states (29°08'–29°15'S, 51°30'–51°39'W), widened by about 1 km; the IP (81 km²) is slightly larger than the DO (72 km²)."},
    "ValedosVinhedosDO.pdf": {"id": "br-vale-dos-vinhedos", "uf": "RS", "mun": ["Bento Gonçalves", "Garibaldi", "Monte Belo do Sul"],
                              "box": (-51.65, -29.25, -51.5, -29.1333)},
    "PintoBandeira.pdf": {"id": "br-pinto-bandeira", "uf": "RS", "mun": ["Pinto Bandeira"],
                          "note": "The sheet places the area in Bento Gonçalves (7,418 ha) and Farroupilha (543 ha); the district of Pinto Bandeira became its own municipality in 2013, so the outline is that municipality."},
    "AltosdePintoBandeira.pdf": {"id": "br-altos-de-pinto-bandeira", "uf": "RS", "mun": ["Pinto Bandeira", "Farroupilha", "Bento Gonçalves"]},
    "AltosMontes.pdf": {"id": "br-altos-montes", "uf": "RS", "mun": ["Flores da Cunha", "Nova Pádua"],
                        "box": (-51.3833, -29.0833, -51.15, -28.9333)},
    "MonteBelo.pdf": {"id": "br-monte-belo", "uf": "RS", "mun": ["Monte Belo do Sul", "Bento Gonçalves", "Santa Tereza"]},
    "Farroupilha.pdf": {"id": "br-farroupilha", "uf": "RS", "mun": ["Farroupilha"], "no_clip": True,
                         "note": "The sheet's area (379 km², given by its extreme points) includes the whole municipality of Farroupilha (about 360 km²) and a little land around it; the outline is the municipality."},
    "CampanhaGachaalteracao27maio25.pdf": {"id": "br-campanha-gaucha", "uf": "RS",
        "mun": ["Aceguá", "Barra do Quaraí", "Candiota", "Hulha Negra", "Itaqui", "Quaraí", "Rosário do Sul", "Santana do Livramento", "Uruguaiana"],
        "dist": {"Alegrete": ["Alegrete"], "Bagé": ["Bagé", "Piraí", "José Otávio"], "Dom Pedrito": ["Dom Pedrito"], "Lavras do Sul": ["Ibaré"],
                 "Maçambará": ["Maçambará", "Bororé", "Encruzilhada"]},
        "note": "The districts of Torquato Severo (Dom Pedrito) and Joca Tavares (Bagé) are included only in part and are left out of the outline."},
    "SantaCatarina.pdf": {"id": "br-santa-catarina", "uf": "SC", "municipal": True, "mun": [
        "Água Doce", "Anitápolis", "Arroio Trinta", "Bom Jardim da Serra", "Bom Retiro", "Brunópolis", "Caçador", "Campo Belo do Sul",
        "Capão Alto", "Cerro Negro", "Curitibanos", "Fraiburgo", "Frei Rogério", "Iomerê", "Lages", "Macieira", "Painel", "Pinheiro Preto",
        "Rancho Queimado", "Rio das Antas", "Salto Veloso", "São Joaquim", "São José do Cerrito", "Tangará", "Treze Tílias", "Urubici",
        "Urupema", "Vargem Bonita", "Videira"]},
    "ValedoSoFrancisco.pdf": {"id": "br-vale-do-sao-francisco", "uf": ["PE", "PE", "PE", "BA", "BA"], "municipal": True,
                              "mun": ["Lagoa Grande", "Petrolina", "Santa Maria da Boa Vista", "Casa Nova", "Curaçá"]},
    "Bituruna.pdf": {"id": "br-bituruna", "uf": "PR", "municipal": True, "mun": ["Bituruna"]},
    "SuldeMinas.pdf": {"id": "br-sul-de-minas", "uf": "MG", "mun": ["São João da Mata", "Cordislândia", "São Gonçalo do Sapucaí", "Três Corações",
                                                                      "Três Pontas", "Campos Gerais", "Boa Esperança", "Bom Sucesso", "Ibituruna", "Ijaci"],
                       "note": "Only land at 800 m or higher within these municipalities qualifies (4,240 km², discontinuous)."},
    "ValesdaUvaGoethealt..pdf": {"id": "br-vales-da-uva-goethe", "uf": "SC", "mun": ["Urussanga", "Pedras Grandes", "Morro da Fumaça", "Cocal do Sul",
                                                                                      "Treze de Maio", "Orleans", "Nova Veneza", "Içara"],
                                 "note": "The legal limits follow the watersheds of the Urussanga and Tubarão rivers within these municipalities."},
}
for k, e in WINE.items():
    e.setdefault("note", "")


def n(s):
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip()


def get_json(url, cache):
    f = IBGE / cache
    if f.exists():
        return json.loads(f.read_text())
    for i in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            r.raise_for_status()
            break
        except requests.RequestException:
            time.sleep(3 * (i + 1))
    else:
        raise RuntimeError(url)
    f.write_text(r.text)
    time.sleep(0.3)
    return r.json()


ALIAS = {"santana do livramento": "sant ana do livramento"}


def municipalities(uf):
    return {n(m["nome"]): m["id"] for m in get_json("https://servicodados.ibge.gov.br/api/v1/localidades/estados/%s/municipios" % uf, "mun_%s.json" % uf)}


def mesh(kind, code):
    g = get_json("https://servicodados.ibge.gov.br/api/v3/malhas/%s/%s?formato=application/vnd.geo%%2Bjson&qualidade=maxima" % (kind, code),
                 "%s_%s.geojson" % (kind, code))
    return unary_union([shape(f["geometry"]) for f in g["features"]])


_DIST = {}


def district(uf, mun, name):
    """District polygon from IBGE's 2022 census district shapefile (the mesh API has no districts)."""
    if uf not in _DIST:
        import shapefile, zipfile
        z = IBGE / ("%s_distritos_CD2022.zip" % uf)
        if not z.exists():
            r = requests.get("https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_de_setores_censitarios__divisoes_intramunicipais/"
                             "censo_2022/distritos/shp/UF/%s_distritos_CD2022.zip" % uf, headers=UA, timeout=300)
            r.raise_for_status()
            z.write_bytes(r.content)
        d = IBGE / ("%s_dist" % uf.lower())
        zipfile.ZipFile(z).extractall(d)
        rd = shapefile.Reader(str(next(d.glob("*.shp"))))
        _DIST[uf] = {(n(rec["NM_MUN"]), n(rec["NM_DIST"])): shape(sh.__geo_interface__) for sh, rec in zip(rd.shapes(), rd.records())}
    return _DIST[uf].get((n(mun), n(name)))


def dms(s):
    """'29º03’18”S' / '8°19’45” de latitude Sul' -> decimal degrees (negative S/W)."""
    m = re.match(r"(\d+)\s*[º°]\s*(\d+)\s*['’]\s*(?:(\d+(?:[.,]\d+)?)\s*[\"”']{0,2})?", s.strip())
    d, mi, se = int(m.group(1)), int(m.group(2)), float((m.group(3) or "0").replace(",", "."))
    return -(d + mi / 60 + se / 3600)


def extreme_box(area):
    pairs = re.findall(r"(\d+\s*[º°]\s*\d+\s*['’]\s*\d*[.,]?\d*\s*[\"”']{0,2})\s*(?:S|de latitude [Ss]ul)\s*(?:e|,)\s*(?:a\s+)?"
                       r"(\d+\s*[º°]\s*\d+\s*['’]\s*\d*[.,]?\d*\s*[\"”']{0,2})\s*(?:W|de longitude oeste)", area)
    if len(pairs) < 2:
        return None
    lats = [dms(a) for a, b in pairs]
    lons = [dms(b) for a, b in pairs]
    return (min(lons), min(lats), max(lons), max(lats))


def sheet(fn):
    t = subprocess.run(["pdftotext", "-layout", str(RAW / "fichas" / fn), "-"], capture_output=True, text=True).stdout
    flat = re.sub(r"\s+", " ", t)
    g = lambda pat: (re.search(pat, flat) or [None, None])[1]
    kind = "DO" if re.search(r"Espécie:\s*\(\s*\)\s*IP\s*\(\s*[Xx]\s*\)", flat) else "IP"
    return {"name": g(r"Nome da Indicação Geográfica: (.*?) Espécie"), "kind": kind,
            "reg_no": g(r"Número do registro no Brasil: (\S+)"), "date": g(r"Data de concessão do registro: (\d\d/\d\d/\d{4})"),
            "caderno": (g(r"Caderno de Especificações Técnicas: (https?://\S+(?: \S+\.pdf)?)") or "").replace(" ", ""),
            "product": g(r"Natureza: .*? Nome:? (.*?) Especificações"),
            "area": g(r"Delimitação da área geográfica: (.*?) 5\. DESCRIÇÃO"), "text": flat}


def main():
    index = {s["file"]: s for s in json.loads((RAW / "index.json").read_text())["sheets"]}
    BND.mkdir(parents=True, exist_ok=True)
    report = []
    for fn, e in WINE.items():
        s = sheet(fn)
        url = index[fn]["url"]
        src = {"url": url, "title": "INPI technical sheet of the registered geographical indication %s (%s)" % (s["name"], s["reg_no"]),
               "publisher": "INPI, Instituto Nacional da Propriedade Industrial (Brazil)", "accessed": ACC, "tier": "official",
               "note": "Listed on %s; saved as pipeline/raw/br_inpi/fichas/%s." % (SHEETS, fn)}
        f = REG / (e["id"] + ".json")
        r = json.loads(f.read_text()) if f.exists() else {
            "id": e["id"], "name": {"local": s["name"]}, "country": "BR", "parent": None, "children": [], "identity_sources": [],
            "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["all content groups", "grapes"]}}
        if e["id"] == "br-vale-dos-vinhedos-ip":
            r["name"] = {"local": "Vale dos Vinhedos", "alt": ["Vale dos Vinhedos (IP)"]}
        if e["id"] == "br-santa-catarina":
            r["name"] = {"local": "Vinhos de Altitude de Santa Catarina", "alt": ["Santa Catarina"]}
        if e["id"] == "br-sul-de-minas":
            r["name"] = {"local": "Vinhos de Inverno Sul de Minas", "alt": ["Sul de Minas"]}
        eu = [x for x in r.get("identity_sources", []) if "eambrosia" in x["url"]]
        y = int(s["date"][-4:])
        r["classification"] = {
            "scheme": "Brazil: geographical indications registered by INPI (Lei 9.279/1996, Portaria INPI 4/2022)",
            "level": "DO (denominação de origem)" if s["kind"] == "DO" else "IP (indicação de procedência)",
            "eu_type": "PDO" if eu else None, "register_id": "INPI %s" % s["reg_no"], "status": "registered",
            "year_created": {"value": y, "unit": "year", "sources": [src], "note": "Year INPI granted the registration (%s)." % s["date"]},
            "governing_body": "INPI (register); the applicant association manages the specification",
            "status_note": "Granted %s. Product: %s." % (s["date"], (s["product"] or "").strip())
                           + (" Also protected in the EU (eAmbrosia, from 2007, under the earlier indication of provenance)." if eu else "")}
        if eu:
            r["classification"]["eu_protection_date"] = (r.get("classification") or {}).get("eu_protection_date", "2007-05-10")
        r["identity_sources"] = [src] + [x for x in r.get("identity_sources", []) if "gov.br/inpi" not in x["url"]]
        if s["caderno"]:
            r["identity_sources"].insert(1, dict(src, url=s["caderno"], title="INPI: Caderno de Especificações Técnicas of %s" % s["name"],
                                                 note="Linked from the technical sheet; sets the permitted varieties and production rules."))
        # outline
        ufs = e["uf"] if isinstance(e["uf"], list) else [e["uf"]] * len(e["mun"])
        parts, missing = [], []
        for m_name, uf in zip(e["mun"], ufs):
            code = municipalities(uf).get(ALIAS.get(n(m_name), n(m_name)))
            (parts.append(mesh("municipios", code)) if code else missing.append(m_name))
        for mun, dists in e.get("dist", {}).items():
            for d in dists:
                g = district("RS", mun, d)
                (parts.append(g) if g is not None else missing.append(d + " (district)"))
        geom = unary_union(parts)
        bx = e.get("box") or extreme_box(s["area"] or "")
        clipped = False
        if bx and not e.get("municipal") and not e.get("no_clip"):
            pad = 0.01
            geom = geom.intersection(box(bx[0] - pad, bx[1] - pad, bx[2] + pad, bx[3] + pad))
            clipped = True
        approx = not e.get("municipal")
        how = ("union of the municipalities the sheet names, whose limits are the legal limit" if e.get("municipal") else
               "municipalities%s the sheet names%s" % (" and districts" if e.get("dist") else "", ", clipped to the box of the extreme coordinates it states" if clipped else ""))
        fnb = "boundaries/br/%s.geojson" % e["id"]
        (ROOT / "data" / fnb).write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {
            "id": e["id"], "approx": approx, "method": how + " (IBGE meshes)"}, "geometry": mapping(geom)}]}))
        note = ("Outline: %s (IBGE)." % how) + (" " + e["note"] if e["note"] else "") + (" " + e.get("box_note", "") if e.get("box_note") else "")
        if approx:
            note += " Approximate: the sheet describes the legal limit in words; this outline only follows administrative lines."
        c = geom.representative_point()
        km2 = geom.area * (111.32 ** 2) * math.cos(math.radians(c.y))
        st = re.search(r"([\d.]+(?:,\d+)?)\s*km\s*[²2]", s["area"] or "")
        sha = re.search(r"totaliza ([\d.]+(?:,\d+)?) ha", s["area"] or "")
        stated = float(st.group(1).replace(".", "").replace(",", ".")) if st else (float(sha.group(1).replace(".", "").replace(",", ".")) / 100 if sha else None)
        if stated:
            note += " The sheet gives %s km²; this outline covers about %s km²." % (f"{stated:,.0f}", f"{km2:,.0f}")
        r["location"] = {"boundary_file": fnb, "boundary_source_tier": "approx" if approx else "official", "approx": approx,
                         "resolution": "approx" if approx else "municipality", "centroid": [round(c.x, 5), round(c.y, 5)],
                         "bbox": [round(v, 5) for v in geom.bounds], "sources": [src, IBGE_SRC], "boundary_note": note,
                         "area_text": (s["area"] or "")[:1200]}
        miss = r.get("completeness", {}).get("missing", [])
        r.setdefault("completeness", {})["missing"] = [m for m in miss if m not in ("boundary", "hierarchy", "national level (AOC/DOCG/DOC/IGT...)")] + \
            (["legal boundary"] if approx and "legal boundary" not in miss else []) + (["grapes"] if "grapes" not in miss else [])
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
        report.append((e["id"], s["kind"], s["reg_no"], s["date"], "approx" if approx else "municipal", "~%d km2" % km2, "stated %s" % stated, missing or ""))
    for x in report:
        print(*x)


if __name__ == "__main__":
    main()
