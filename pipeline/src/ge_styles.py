"""Georgia: wine types, sweetness, yields and method from the official appellation specifications.

Reads the hand transcription in pipeline/config/ge_styles.json (each value checked against the National Wine
Agency's specification text in pipeline/raw/ge_nwa/) and writes `styles` on each ge-* region. The UK GI register
copy of the same specification (DEFRA, Open Government Licence v3.0) is cited too where the wine is on it.
Run after build_regions.py, which rewrites the region files.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / 'pipeline/config/ge_styles.json'
UKGI = ROOT / 'pipeline/raw/ukgi/ge_pages'
REG = ROOT / 'data/regions'
ACCESSED = '2026-12-12'
NWA = 'National Wine Agency of Georgia (LEPL, Ministry of Environmental Protection and Agriculture)'


def sources(rid, c, name):
    p = c['page']
    out = [{
        'url': f"https://wine.gov.ge/{'Ge' if c.get('ka') else 'En'}/Wine/{p}",
        'title': f'Appellation of origin specification: {name}',
        'publisher': NWA, 'accessed': ACCESSED, 'tier': 'official',
        'note': ('Georgian-language specification (PDF on this page); read in Georgian.' if c.get('ka')
                 else 'English specification (PDF on this page).')}]
    if c.get('ukgi'):
        page = json.loads((UKGI / f"{c['ukgi']}.json").read_text())
        pdf = next((a['url'] for a in page['details'].get('attachments', []) if a.get('content_type') == 'application/pdf'), None)
        out.append({
            'url': f"https://www.gov.uk/protected-food-drink-names/{c['ukgi']}",
            'title': f"{page['title']}: UK protected wine name and product specification",
            'publisher': 'Department for Environment, Food & Rural Affairs (UK GI register); Open Government Licence v3.0',
            'accessed': ACCESSED, 'tier': 'official',
            'note': 'Same specification as protected in the UK under the UK-Georgia agreement' + (f'; PDF: {pdf}' if pdf else '')})
    return out


def styles(rid, c, name):
    rules = {}
    if c.get('max_yield_kg_ha') is not None: rules['max_yield_kg_ha'] = c['max_yield_kg_ha']
    if c.get('by_variety'): rules['max_yield_by_variety'] = [{'variety': v, 'kg_ha': kg} for v, kg in c['by_variety']]
    for k in ('max_wine_l_per_t', 'max_wine_l_per_ha', 'min_alcohol', 'method', 'note'):
        if c.get(k) is not None: rules[k] = c[k]
    st = {'colours': c['colours'], 'types': c['types'], 'rules': rules, 'sources': sources(rid, c, name)}
    if c.get('sparkling'): st['sparkling'] = c['sparkling']
    if c.get('fortified'): st['fortified'] = True
    return st


def main():
    cfg = json.loads(CFG.read_text())['regions']
    n = 0
    for rid, c in cfg.items():
        f = REG / f'{rid}.json'
        if not f.exists():
            print('missing region', rid); continue
        raw = f.read_text()
        r = json.loads(raw)
        if not any(s.get('url', '').endswith(f"/Wine/{c['page']}") for s in r.get('identity_sources', [])):
            raise SystemExit(f'{rid}: page {c["page"]} is not among its identity sources')
        r['styles'] = styles(rid, c, r['name'].get('translit') or rid)
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
        n += 1
    print(f'ge_styles: {n} Georgian regions')


if __name__ == '__main__':
    main()
