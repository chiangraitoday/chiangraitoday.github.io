"""One-off maker for the earthquake card. Writes eqmap.json (country outlines for the wider map) and eq_hist.json (strong quakes since 1976).
Run again only to bring the history up to date after a strong quake: cd build && python3 eq_make.py
History: US Geological Survey catalogue, magnitude 5.5 or more inside the map box. Outlines: the same geo.json the fire map uses."""
import json, os, math, urllib.request, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from eq_geo import BOX, km, compass
L0, L1, B0, B1 = BOX; W = 705; H = round(W * (B1 - B0) / ((L1 - L0) * math.cos(math.radians(20.3))))
px = lambda lo, la: (round((lo - L0) / (L1 - L0) * W, 1), round((B1 - la) / (B1 - B0) * H, 1))
def ring(r):
    pts = [px(x, y) for x, y in r if L0 - 2 < x < L1 + 2 and B0 - 2 < y < B1 + 2]
    if len(pts) < 3: return ''
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > 1.2: out.append(p)
    return 'M' + 'L'.join(f'{a} {b}' for a, b in out) + 'Z'
paths = {}
for k, g in json.load(open('geo.json')).items():
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    paths[k] = ''.join(ring(p[0]) for p in polys)
json.dump({"W": W, "H": H, "box": list(BOX), "paths": paths}, open('eqmap.json', 'w'), separators=(',', ':'))
u = f"https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&minlongitude={L0}&maxlongitude={L1}&minlatitude={B0}&maxlatitude={B1}&minmagnitude=5.5&starttime=1976-01-01&orderby=time-asc"
f = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "chiangraitoday.org community page"}), timeout=90))['features']
hist = []
for x in f:
    p, c = x['properties'], x['geometry']['coordinates']
    hist.append([datetime.datetime.fromtimestamp(p['time'] / 1000, datetime.timezone.utc).strftime('%Y-%m-%d'), round(p['mag'], 1), round(c[1], 3), round(c[0], 3), round(km(c[1], c[0])), compass(c[1], c[0])])
json.dump({"from": 1976, "made": datetime.date.today().isoformat(), "ev": hist}, open('eq_hist.json', 'w'), separators=(',', ':'))
print('map', W, H, 'strong quakes', len(hist))
