# One-off: draws the Kok River from the Myanmar border to the Mekong for the arsenic map. Writes kokmap.json.
# Run again only if the shapes or the test points change:  python3 kok_make.py export.geojson
# River shape: (c) OpenStreetMap contributors, ODbL. Test point positions: Pollution Control Department report, in river_pts.json.
import json, math, sys
from shapely.geometry import LineString
LON0, LON1, LAT0, LAT1 = 99.31, 100.18, 19.87, 20.27
W = 705; KX, KY = 111.32 * math.cos(math.radians(20.05)), 110.9
H = round(W * (LAT1 - LAT0) * KY / ((LON1 - LON0) * KX))
px = lambda lon, lat: ((lon - LON0) / (LON1 - LON0) * W, (LAT1 - lat) / (LAT1 - LAT0) * H)
F = json.load(open(sys.argv[1], encoding='utf-8'))['features']
kok = max((LineString(f['geometry']['coordinates']) for f in F if f['properties'].get('waterway') and f['properties'].get('name:en') == 'Kok River'), key=lambda l: l.length)
line = LineString([px(*c) for c in kok.coords]).simplify(.8)
P = json.load(open('river_pts.json', encoding='utf-8'))['pts']
pts = {p['c']: [round(v) for v in px(p['lon'], p['lat'])] for p in P}
end = line.coords[-1]                                   # the export stops east of the city: the last stretch is drawn straight through the test points
from shapely.geometry import Point
tail = [end] + [tuple(pts[p['c']]) for p in P if line.distance(Point(*pts[p['c']])) > 6]
out = {'w': W, 'h': H, 'kok': 'M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in line.coords), 'tail': 'M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in tail), 'pts': pts,
       'lab': [[*[round(v) for v in px(99.375, 20.045)], 'Tha Ton', 'ท่าตอน', 'start', 0, 1.6], [*[round(v) for v in px(99.83, 19.91)], 'Chiang Rai', 'เชียงราย', 'middle', 0.6, -1.5],
               [*[round(v) for v in px(100.129, 20.227)], 'Mekong', 'แม่น้ำโขง', 'end', -0.8, -0.9], [*[round(v) for v in px(99.335, 20.12)], 'Myanmar', 'เมียนมา', 'start', 0, -1.2]]}
json.dump(out, open('kokmap.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(H, len(json.dumps(out)), tail, {p['c']: round(line.distance(Point(*pts[p['c']])), 1) for p in P})
