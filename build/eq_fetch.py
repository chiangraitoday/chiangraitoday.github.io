"""Recent earthquakes for the wider region. Writes eq.json: the last 30 days inside the map box: magnitude 2.5 or more, and smaller ones within 100 km of the city.
Source: the Thai Meteorological Department's daily seismic feed (public demo key), which lists small local quakes with place names.
If that feed does not answer, the US Geological Survey's list is used instead (about magnitude 4 and up here, no Thai names).
If neither answers, eq.json is removed, the card is left off the page and the build carries on."""
import json, os, re, urllib.request, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from eq_geo import BOX, km, compass, inbox
now = datetime.datetime.now(datetime.timezone.utc); since = now - datetime.timedelta(days=30)
def get(u, t=60):
    for i in range(2):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "chiangraitoday.org community page"}), timeout=t))
        except Exception: pass
    return None
row = lambda t, m, la, lo, dp, en, th: [(t + datetime.timedelta(hours=7)).strftime('%Y-%m-%dT%H:%M'), round(m, 1), round(la, 3), round(lo, 3), dp, round(km(la, lo)), compass(la, lo), en, th]
ev, src, newest = [], None, None
j = get("https://data.tmd.go.th/api/DailySeismicEvent/v1/?uid=api&ukey=api12345&format=json")
try:
    for e in j["DailyEarthquakes"]:
        try:
            t = datetime.datetime.fromisoformat(e["DateTimeUTC"][:19]).replace(tzinfo=datetime.timezone.utc); m, la, lo = float(e["Magnitude"]), float(e["Latitude"]), float(e["Longitude"])
        except Exception: continue
        if t > now + datetime.timedelta(hours=1): continue
        if newest is None or t > newest: newest = t
        if t < since or not inbox(la, lo) or (m < 2.5 and km(la, lo) > 100): continue          # small quakes are only drawn near the city
        o = (e.get("OriginThai") or "").strip(); mm = re.match(r"^(.*?)\s*\((.*)\)\s*$", o)
        th, en = (mm.group(1).strip(), mm.group(2).strip()) if mm else (o, "")
        en = re.sub(r"\bTambon\s+", "", en); en = re.sub(r"\bAmphoe\s+", "", en)
        try: dp = round(float(e.get("Depth")))
        except Exception: dp = None
        if km(la, lo) > 150 and m < 4: en = th = ''          # place names only where a reader would look them up: keeps the page small
        ev.append(row(t, m, la, lo, dp, en[:80], th[:80]))
    if newest and (now - newest).days <= 10: src = "tmd"
except Exception: pass
if not src:
    ev, newest = [], None
    L0, L1, B0, B1 = BOX
    j = get(f"https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&minlongitude={L0}&maxlongitude={L1}&minlatitude={B0}&maxlatitude={B1}&minmagnitude=2&starttime={since.strftime('%Y-%m-%d')}&orderby=time")
    try:
        for x in j["features"]:
            p, c = x["properties"], x["geometry"]["coordinates"]; t = datetime.datetime.fromtimestamp(p["time"] / 1000, datetime.timezone.utc)
            if newest is None or t > newest: newest = t
            ev.append(row(t, p["mag"], c[1], c[0], round(c[2]) if c[2] is not None else None, (p.get("place") or "")[:80], ""))
        src = "usgs"; newest = now          # this list is often empty for weeks here, so a good answer counts as fresh
    except Exception: pass
if src == "tmd":      # The US list sometimes has a larger quake first. Add any from the last two days that the Thai list does not have yet (same quake = within 3 minutes and 150 km).
    L0, L1, B0, B1 = BOX
    j = get(f"https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&minlongitude={L0}&maxlongitude={L1}&minlatitude={B0}&maxlatitude={B1}&minmagnitude=4&starttime={(now - datetime.timedelta(days=2)).strftime('%Y-%m-%dT%H:%M:%S')}", 30)
    try:
        have = [(datetime.datetime.fromisoformat(r[0]) - datetime.timedelta(hours=7), r[2], r[3]) for r in ev]
        for x in j["features"]:
            p, c = x["properties"], x["geometry"]["coordinates"]; t = datetime.datetime.fromtimestamp(p["time"] / 1000, datetime.timezone.utc)
            if any(abs((t.replace(tzinfo=None) - h[0]).total_seconds()) < 180 and km(c[1], c[0], h[1], h[2]) < 150 for h in have): continue
            ev.append(row(t, p["mag"], c[1], c[0], round(c[2]) if c[2] is not None else None, (p.get("place") or "")[:80], "")); print('added from the US list:', p["mag"], p.get("place"))
            if t > newest: newest = t
    except Exception: pass
if src:
    ev.sort(key=lambda r: r[0])
    json.dump({"src": src, "at": newest.isoformat(timespec='minutes'), "got": now.isoformat(timespec='seconds'), "ev": ev}, open('eq.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('earthquakes', src, len(ev), 'newest in the feed', newest.isoformat(timespec='minutes'))
else:
    if os.path.exists('eq.json'): os.remove('eq.json')
    try:                                                   # both lists down: keep the last page's list for up to 24 hours (19 Dec 2026)
        s0 = open('live.html', encoding='utf-8').read(); P = json.JSONDecoder().raw_decode(s0[s0.index('const D=') + 8:])[0].get('eq')
        got = datetime.datetime.fromisoformat(P['got'])
        if (now - got).total_seconds() > 86400: raise ValueError('older than 24 h')
        json.dump({**P, "reused": True}, open('eq.json', 'w'), ensure_ascii=False, separators=(',', ':'))
        print('earthquakes reused from the last page, fetched', P['got'])
    except Exception as e: print('earthquake list not available', type(e).__name__)
