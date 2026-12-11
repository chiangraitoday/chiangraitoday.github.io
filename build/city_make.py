# One-off: turns an OpenStreetMap export into city.json, the small map of the Kok River through Chiang Rai city.
# Run again only when the shapes need refreshing:  python3 city_make.py export.geojson
# The export is an Overpass query for rivers, main roads and road bridges around Mueang Chiang Rai.
# Map data: (c) OpenStreetMap contributors, ODbL.
import json, math, sys
from shapely.geometry import LineString, Point, box
from shapely.ops import linemerge, unary_union

LON0, LON1, LAT0, LAT1 = 99.775, 99.875, 19.897, 19.940
W = 705
KX, KY = 111.32 * math.cos(math.radians(19.92)), 110.9          # km per degree here
H = round(W * (LAT1 - LAT0) * KY / ((LON1 - LON0) * KX))
px = lambda lon, lat: ((lon - LON0) / (LON1 - LON0) * W, (LAT1 - lat) / (LAT1 - LAT0) * H)
km = lambda c: [(x * KX, y * KY) for x, y in c]                   # flat km, good enough over 10 km
GAUGE = (99.81826, 19.92195)                                      # ThaiWater station 479230, Kok at Mae Fah Luang Bridge
BRIDGES = {                                                       # names shown, by OSM name:en or route ref
    'Chiang Rai Bypass Road': ('Bypass road bridge (Route 131)', 'สะพานถนนเลี่ยงเมือง (ทล.131)'),
    'Mae Fah Luang Bridge': ('Mae Fah Luang Bridge', 'สะพานแม่ฟ้าหลวง'),
    'Phayamangrai Bridge': ('Phaya Mangrai Bridge', 'สะพานพญามังราย'),
    'Phahon Yothin Road': ('Highway 1 bridge (Phahonyothin Road)', 'สะพานถนนพหลโยธิน (ทล.1)'),
    'Chaloemphrakiat Bridge': ('Chaloem Phra Kiat Bridge', 'สะพานเฉลิมพระเกียรติ'),
}
PLACES = [   # lon, lat, English, Thai, label (0 right, 1 above, or [dx, dy, anchor] in text heights), 1 = leave out on a phone
    (99.83096, 19.90715, 'Clock Tower', 'หอนาฬิกา', 0, 0),
    (99.84187, 19.92340, 'Blue Temple', 'วัดร่องเสือเต้น', 1, 0),
    (99.79475, 19.91680, 'Chiang Rai Beach', 'หาดเชียงราย', [-2.2, 1.5, 'start'], 0),
    (99.84015, 19.91042, 'King Mangrai Monument', 'อนุสาวรีย์พ่อขุนเม็งราย', 0, 1),
]

F = json.load(open(sys.argv[1], encoding='utf-8'))['features']
view = box(LON0 - .002, LAT0 - .002, LON1 + .002, LAT1 + .002)

def path(geom, tol):
    geom = geom.intersection(view)
    parts = [geom] if geom.geom_type == 'LineString' else list(getattr(geom, 'geoms', []))
    d = ''
    for g in parts:
        if g.geom_type != 'LineString' or g.is_empty: continue
        p = LineString([px(*c) for c in g.coords]).simplify(tol)
        if p.length < 6: continue
        d += 'M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in p.coords)
    return d

rivers = [(f['properties'], LineString(f['geometry']['coordinates'])) for f in F if f['properties'].get('waterway')]
kok = max((l for p, l in rivers if p.get('name:en') == 'Kok River'), key=lambda l: l.length)
others = linemerge(unary_union([l for p, l in rivers if p.get('name:en') != 'Kok River']))
roads = linemerge(unary_union([LineString(f['geometry']['coordinates']) for f in F
                               if f['properties'].get('highway') in ('trunk', 'primary') and not f['properties'].get('waterway')]))

kk = LineString(km(kok.coords))
along = lambda lon, lat: kk.project(Point(lon * KX, lat * KY))
g0 = along(*GAUGE)
seen, br = {}, []
for f in F:
    p = f['properties']
    if not p.get('bridge') or p.get('name:en') not in BRIDGES: continue
    l = LineString(f['geometry']['coordinates'])
    if l.distance(kok) > 0.0003 or p['name:en'] in seen: continue      # only bridges over the Kok; one of a twin pair
    seen[p['name:en']] = 1
    hit = l.intersection(kok)
    c = hit if hit.geom_type == 'Point' else l.interpolate(.5, normalized=True)
    a, b = px(*l.coords[0]), px(*l.coords[-1])
    x, y = px(c.x, c.y)
    en, th = BRIDGES[p['name:en']]
    br.append([round(x), round(y), en, th, round(along(c.x, c.y) - g0, 1), [round(v) for v in a + b]])
br.sort(key=lambda b: b[0])
gx, gy = px(*GAUGE)
out = {'w': W, 'h': H, 'kok': path(kok, .7), 'riv': path(others, 1.2), 'road': path(roads, 1.2), 'br': br,
       'lab': [110, H - 28], 'g': {'479230': [round(gx), round(gy)]}, 'pl': [[round(v) for v in px(a, b)] + [en, th, side, wide] for a, b, en, th, side, wide in PLACES]}
json.dump(out, open('city.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(H, len(json.dumps(out, ensure_ascii=False)), [(b[2], b[4]) for b in br])
