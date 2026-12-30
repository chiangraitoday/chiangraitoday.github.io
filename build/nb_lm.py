"""Adds landmarks to nbmap.json, so people who know places but not subdistrict names can find their bearings on the neighbourhood maps.
Run by hand after nb_make.py, or after editing LM: python3 nb_lm.py
Coordinates from Google Maps place pages (checked 15 Dec 2026). Each entry: English, Thai, lon, lat, label offset dx, dy (map units),
label anchor (s = text starts at the point, m = centred, e = ends at it), dot (0 where an official-station ring already marks the spot).
The projection is recovered from the map itself: the three Air4Thai stations fix the district map, and Mueang's outline on it fixes the
subdistrict map (checked: station 57t lands within 0.2 of where nb_make.py put it)."""
import json, math, re
LM = {"tb": [("Clock Tower", "หอนาฬิกา", 99.8309632, 19.9071489, -13, -5, "e", 0),
             ("Central", "เซ็นทรัล", 99.834704, 19.8864083, 5, 1, "s", 1),
             ("Blue Temple", "วัดร่องเสือเต้น", 99.8418735, 19.9233952, 5, -1, "s", 1),
             ("Airport", "สนามบิน", 99.8791495, 19.9542835, 5, 0, "s", 1),
             ("Black House", "บ้านดำ", 99.8607523, 19.992037, 5, 0, "s", 1),
             ("Mae Fah Luang Univ.", "ม.แม่ฟ้าหลวง", 99.8943462, 20.0449472, -5, 0, "e", 1),
             ("White Temple", "วัดร่องขุ่น", 99.7627085, 19.8232669, 0, 11, "m", 1),
             ("Singha Park", "สิงห์ปาร์ค", 99.7430214, 19.8530809, -5, 6, "e", 1)],
      "am": [("Chiang Rai city", "ตัวเมืองเชียงราย", 99.8309632, 19.9071489, -2, 14, "m", 0),
             ("Mae Sai border", "ด่านแม่สาย", 99.8808631, 20.4436342, 9, 3, "s", 0),
             ("Golden Triangle", "สามเหลี่ยมทองคำ", 100.0829541, 20.3529054, 5, 0, "s", 1),
             ("Laos bridge", "สะพานมิตรภาพ 4", 100.4522061, 20.2142556, -5, 4, "e", 1),
             ("Doi Mae Salong", "ดอยแม่สลอง", 99.6172222, 20.1663889, -5, 0, "e", 1),
             ("Doi Tung", "ดอยตุง", 99.8098294, 20.2883303, -5, 0, "e", 1),
             ("Phu Chi Fa", "ภูชี้ฟ้า", 100.4481966, 19.8506012, 0, 12, "m", 1)]}
# Places people run, ride and walk (30 Dec 2026), for the "Best time outside" card. Chosen with the owner from the Chiang Rai runners' group and
# his own knowledge; coordinates from Google Maps place pages (checked 30 Dec 2026). The subdistrict each one sits in is worked out below from
# the map outlines and must agree with the one typed beside it. Each entry in the file: x, y, English, Thai, subdistrict id.
# The last number is the subdistrict Google's address gives; the script stops if the outlines say otherwise (Rim Kok Park lies only about 90 m inside its outline).
RUN = [("Old Airport", "สนามบินเก่า", 99.8282274, 19.8883758, 570102), ("Provincial Stadium", "สนามกีฬากลางจังหวัด", 99.8558682, 19.9133484, 570102),
       ("Somdet Ya Park", "สวนสมเด็จพระศรีนครินทร์", 99.848418, 19.977765, 570103), ("Rim Kok Park", "สวนริมกก", 99.8536187, 19.9249049, 570114),
       ("Singha Park", "สิงห์ปาร์ค", 99.7430214, 19.8530809, 570111)]
ST = {"57t": (99.823467, 19.909217), "73t": (99.883842, 20.427325), "o68": (100.4025, 20.2575)}      # same as nb_make.py
W, PAD, K = 360, 6, math.cos(math.radians(19.8))
m = json.load(open('nbmap.json')); a = m['am']
pts = [(ST[k], a['st'][k]) for k in ST]; ss = []
for i in range(3):
    for j in range(i + 1, 3):
        (g1, p1), (g2, p2) = pts[i], pts[j]
        ss += [(p2[0] - p1[0]) / ((g2[0] - g1[0]) * K), -(p2[1] - p1[1]) / (g2[1] - g1[1])]
s = sum(ss) / len(ss)
x0 = sum(g[0] - (p[0] - PAD) / (K * s) for g, p in pts) / 3; y1 = sum(g[1] + (p[1] - PAD) / s for g, p in pts) / 3
n = [float(v) for v in re.findall(r'-?\d+\.?\d*', a['d']['5701'])]
tx0, ty1 = x0 + (min(n[0::2]) - PAD) / (K * s), y1 - (min(n[1::2]) - PAD) / s
tx1 = x0 + (max(n[0::2]) - PAD) / (K * s); t2 = (W - 2 * PAD) / ((tx1 - tx0) * K)
P = {"am": (s, x0, y1), "tb": (t2, tx0, ty1)}
def px(k, lo, la): s, x0, y1 = P[k]; return round(PAD + (lo - x0) * K * s, 1), round(PAD + (y1 - la) * s, 1)
chk = px("tb", *ST["57t"]); assert all(abs(u - v) < 1 for u, v in zip(chk, m['tb']['st']['57t'])), (chk, m['tb']['st']['57t'])
for k in LM: m[k]['lm'] = [[*px(k, lo, la), en, th, dx, dy, an, d] for en, th, lo, la, dx, dy, an, d in LM[k]]
def rings(d):
    out = []
    for part in re.split(r'(?=M)', d):
        v = [float(x) for x in re.findall(r'-?\d+\.?\d*', part)]
        if v: out.append(list(zip(v[0::2], v[1::2])))
    return out
def inside(p, r):
    x, y = p; c = False
    for i in range(len(r)):
        (xa, ya), (xb, yb) = r[i], r[i - 1]
        if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa: c = not c
    return c
m['tb']['run'] = []
for en, th, lo, la, want in RUN:
    p = px("tb", lo, la); hit = [int(k) for k, d in m['tb']['d'].items() if sum(inside(p, r) for r in rings(d)) % 2]
    assert hit == [want], (en, p, hit, want); m['tb']['run'].append([*p, en, th, hit[0]])
json.dump(m, open('nbmap.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('nb_lm', {k: len(v['lm']) for k, v in m.items()}, '57t check', chk, '| run spots', [(r[2], r[4]) for r in m['tb']['run']])
