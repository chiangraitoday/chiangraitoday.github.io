"""Builds nbmap.json: outlines for the "Air by neighbourhood" card. Two maps: the 18 districts of Chiang Rai, and the 16 subdistricts of Mueang Chiang Rai.
Run by hand, once: python3 nb_make.py districts.geojson subdistricts.geojson
districts.geojson: geoBoundaries-THA-ADM2_simplified.geojson from geoboundaries.org (Royal Thai Survey Department, OCHA ROAP), CC BY 3.0 IGO.
subdistricts.geojson: the 16 shapes with adm2_srcid TH5701 from the Thailand admin-3 layer on data.humdata.org (Royal Thai Survey Department, CC BY-IGO),
saved as GeoJSON with properties.id set to the six-digit code (570114 is Rim Kok). The page credits both."""
import json, math, sys
N = {"Mueang Chiang Rai": 5701, "Wiang Chai": 5702, "Chiang Khong": 5703, "Thoeng": 5704, "Phan": 5705, "Pa Daet": 5706, "Mae Chan": 5707, "Chiang Saen": 5708, "Mae Sai": 5709,
     "Mae Suai": 5710, "Wiang Pa Pao": 5711, "Phaya Mengrai": 5712, "Wiang Kaen": 5713, "Khun Tan": 5714, "Mae Fa Luang": 5715, "Mae Lao": 5716, "Wiang Chiang Rung": 5717, "Doi Luang": 5718}
W, PAD, K = 360, 6, math.cos(math.radians(19.8))
def rings(g): return [p[0] for p in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']])]      # outer rings only
am = {}
for f in json.load(open(sys.argv[1]))['features']:
    n = f['properties']['shapeName']; r = rings(f['geometry'])
    if n in N and 99.2 < r[0][0][0] < 100.7 and 19.0 < r[0][0][1] < 20.6: am[N[n]] = r
tb = {f['properties']['id']: rings(f['geometry']) for f in json.load(open(sys.argv[2]))['features']}
assert len(am) == 18 and len(tb) == 16, (len(am), len(tb))
def dp(pts, tol):                                         # Douglas-Peucker
    if len(pts) < 3: return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]; L = math.hypot(bx - ax, by - ay) or 1e-9
    d = [abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / L for x, y in pts[1:-1]]
    i = max(range(len(d)), key=d.__getitem__)
    return dp(pts[:i + 2], tol)[:-1] + dp(pts[i + 1:], tol) if d[i] > tol else [pts[0], pts[-1]]
def area_c(r):
    a = cx = cy = 0
    for (x, y), (u, v) in zip(r, r[1:] + r[:1]):
        k = x * v - u * y; a += k; cx += (x + u) * k; cy += (y + v) * k
    return abs(a) / 2, cx / (3 * a), cy / (3 * a)
def label(r):                                             # the point deepest inside the shape, so the number never lands outside it
    xs, ys = [p[0] for p in r], [p[1] for p in r]; E = list(zip(r, r[1:] + r[:1])); best = (-1, 0, 0)
    def inside(x, y): return sum(1 for (a, b), (u, v) in E if (b > y) != (v > y) and x < a + (y - b) * (u - a) / (v - b)) % 2 == 1
    def dist(x, y):
        m = 1e9
        for (a, b), (u, v) in E:
            L = (u - a) ** 2 + (v - b) ** 2; t = max(0, min(1, ((x - a) * (u - a) + (y - b) * (v - b)) / L)) if L else 0
            m = min(m, math.hypot(x - a - t * (u - a), y - b - t * (v - b)))
        return m
    y = min(ys) + 1
    while y < max(ys):
        x = min(xs) + 1
        while x < max(xs):
            if inside(x, y): best = max(best, (dist(x, y), x, y))
            x += 2
        y += 2
    return round(best[1], 1), round(best[2], 1), round(best[0], 1)             # x, y, and how much room there is around it
ST = {"57t": (99.823467, 19.909217), "73t": (99.883842, 20.427325), "o68": (100.4025, 20.2575)}      # official Air4Thai stations: lon, lat
def make(fs, sts):
    al = [p for rs in fs.values() for r in rs for p in r]
    x0, x1, y0, y1 = min(p[0] for p in al), max(p[0] for p in al), min(p[1] for p in al), max(p[1] for p in al)
    s = (W - 2 * PAD) / ((x1 - x0) * K); H = round((y1 - y0) * s + 2 * PAD)
    px = lambda p: (PAD + (p[0] - x0) * K * s, PAD + (y1 - p[1]) * s)
    d, c = {}, {}
    for i, rs in fs.items():
        rs = [[px(p) for p in r] for r in rs]; big = max(rs, key=lambda r: area_c(r)[0]); out = []
        for r in rs:
            if area_c(r)[0] < 4: continue
            h = len(r) // 2; q = dp(r[:h + 1], .8)[:-1] + dp(r[h:], .8)
            out.append('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in q[:-1]) + 'Z')
        d[i] = ''.join(out); c[i] = list(label(dp(big[:len(big) // 2 + 1], .8)[:-1] + dp(big[len(big) // 2:], .8)))
    return {"w": W, "h": H, "d": d, "c": c, "st": {k: [round(v, 1) for v in px(ST[k])] for k in sts}}
out = {"am": make(am, ["57t", "73t", "o68"]), "tb": make(tb, ["57t"])}
json.dump(out, open('nbmap.json', 'w'), separators=(',', ':'))
print('nbmap', [(k, v['h'], sum(len(x) for x in v['d'].values())) for k, v in out.items()])
