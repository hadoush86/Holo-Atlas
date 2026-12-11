"""Polite Wikimedia Commons / Wikidata API client: generic user agent, pauses between calls, waits on HTTP 429."""
import time
import requests

UA = "TerroirAtlas-pipeline/0.1 (open-data research)"
_S = requests.Session()
_S.headers["User-Agent"] = UA
_last = [0.0]


def get(url, params, pause=3.0, tries=10):
    params = {"format": "json", "maxlag": 5, **params}
    for i in range(tries):
        wait = _last[0] + pause - time.time()
        if wait > 0:
            time.sleep(wait)
        r = _S.get(url, params=params, timeout=120)
        _last[0] = time.time()
        if r.status_code == 429 or (r.status_code == 200 and not r.text.startswith("{")):
            w = int(r.headers.get("Retry-After", 30)) + 15 * i
            print("  rate limited, waiting", w, "s", flush=True)
            time.sleep(w)
            continue
        r.raise_for_status()
        d = r.json()
        if "error" in d:  # e.g. maxlag: servers busy
            print("  API error", d["error"].get("code"), "- waiting", 20 + 10 * i, flush=True)
            time.sleep(20 + 10 * i)
            continue
        return d
    raise RuntimeError("Commons API kept refusing: " + url)


def commons(params, **kw):
    return get("https://commons.wikimedia.org/w/api.php", {"action": "query", **params}, **kw)
