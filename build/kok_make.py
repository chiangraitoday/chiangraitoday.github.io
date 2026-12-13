# One-off: draws the Kok River from the Myanmar border to the Mekong for the arsenic map. Writes kokmap.json.
# Run again only if the shapes or the test points change:  python3 kok_make.py export.geojson
# River shape: (c) OpenStreetMap contributors, ODbL. Test point positions: Pollution Control Department report, in river_pts.json.
import json, math, sys
from shapely.geometry import LineString
LON0, LON1, LAT0, LAT1 = 99.31, 100.18, 19.845, 20.305
W = 705; KX, KY = 111.32 * math.cos(math.radians(20.05)), 110.9
H = round(W * (LAT1 - LAT0) * KY / ((LON1 - LON0) * KX))
P2 = lambda lon, lat: [round((lon - LON0) / (LON1 - LON0) * W), round((LAT1 - lat) / (LAT1 - LAT0) * H)]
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
       # landmarks: lon, lat, English, Thai, text anchor, label offset x and y in text heights, 1 = draw a mark, then (optional) short English and Thai names for narrow phones
       'lab': [[*P2(lo, la), *rest] for lo, la, *rest in [
           (99.335, 20.135, 'Myanmar', 'เมียนมา', 'start', 0, 0, 0),
           (99.3598, 20.0605, 'Tha Ton', 'ท่าตอน', 'start', 0.2, 2.6, 1),
           (99.7049, 19.9616, 'Ruammit elephant village', 'หมู่บ้านช้างรวมมิตร', 'end', -0.2, 2.2, 1, 'Ruammit', 'รวมมิตร'),
           (99.8791, 19.9543, 'Airport', 'สนามบิน', 'middle', 0, -1.0, 1),
           (99.8310, 19.9071, 'Chiang Rai centre', 'ตัวเมืองเชียงราย', 'middle', 0, 1.9, 1),
           (100.0794, 20.2735, 'Chiang Saen', 'เชียงแสน', 'end', -0.9, 0.35, 1),
           (100.129, 20.227, 'Mekong', 'แม่น้ำโขง', 'end', -1.3, 0.35, 0)]]}
json.dump(out, open('kokmap.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(H, len(json.dumps(out)), tail, {p['c']: round(line.distance(Point(*pts[p['c']])), 1) for p in P})
