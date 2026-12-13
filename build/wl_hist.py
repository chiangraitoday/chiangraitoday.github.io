"""The city gauge's own past: the highest level in a year, from ThaiWater's history for one gauge (record starts 24 Sep 2019).
Used two ways: wl_years_make.py freezes a finished year into wl_years.json; wl_fetch.py rebuilds this year's highest if the page lost it."""
import json, urllib.request, datetime
G = "https://api-v3.thaiwater.net/api/v1/thaiwater30/public/waterlevel_graph?station_type=tele_waterlevel&station_id={sid}&start_date={a}&end_date={b}"

def _get(sid, a, b):
    for i in range(2):
        try:
            req = urllib.request.Request(G.format(sid=sid, a=a, b=b), headers={"User-Agent": "chiangraitoday.org community page"})
            return [(x["datetime"], float(x["value"])) for x in json.load(urllib.request.urlopen(req, timeout=90))["data"]["graph_data"] if x.get("value") is not None]
        except Exception: pass
    return None

def scan(sid, year, upto=None):
    """Highest reading of the year as {"msl", "at", "n"}, or None if any part of the year could not be read.
    A single reading more than 30 cm from both its neighbours is treated as a sensor glitch and ignored."""
    end = upto or datetime.date(year, 12, 31); best = None; n = 0
    for a, b in ((datetime.date(year, 1, 1), datetime.date(year, 4, 30)), (datetime.date(year, 5, 1), datetime.date(year, 8, 31)), (datetime.date(year, 9, 1), datetime.date(year, 12, 31))):
        if a > end: break
        v = _get(sid, a.isoformat(), min(b, end).isoformat())
        if v is None: return None
        n += len(v)
        for i in range(1, len(v) - 1):
            x = v[i][1]
            if min(abs(x - v[i - 1][1]), abs(x - v[i + 1][1])) > 0.3: continue      # no neighbour within 30 cm: a glitch
            if best is None or x > best[0]: best = (x, v[i][0][:10])
    return best and {"msl": round(best[0], 2), "at": best[1], "n": n}
