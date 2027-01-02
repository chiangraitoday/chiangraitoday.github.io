"""Build index.html from tpl.html and the fetched data.
Forecast method (tested 11 Dec 2026 on 64 days, see GUIDE.md): start from what the city station measured over
its last 24 hours, then add half of the change the global model expects. Past hours show station readings."""
import json, csv, datetime, os, re, math, statistics
import heat
from shapely.geometry import shape, Point
os.chdir(os.path.dirname(os.path.abspath(__file__)))
now = datetime.datetime.now(datetime.timezone.utc)
bk = now + datetime.timedelta(hours=7); today = bk.date().isoformat()
day = lambda k: (datetime.date.fromisoformat(today) + datetime.timedelta(days=k)).isoformat()
lvl = lambda v: 0 if v <= 15 else 1 if v <= 25 else 2 if v <= 37.5 else 3 if v <= 75 else 4
mean = lambda a: sum(a) / len(a)
w = json.load(open('wx.json')); a = json.load(open('aq.json'))
if 'hourly' not in w or 'hourly' not in a: raise SystemExit('no build: weather or air data missing (' + str(w.get('reason') or a.get('reason')) + ')')
h = w['hourly']; d = w['daily']
Mh = {t: v for t, v in zip(a['hourly']['time'], a['hourly']['pm2_5']) if v is not None}      # model, hourly
Oh = {}
if os.path.exists('obs.json'):
    o = json.load(open('obs.json')); Oh = dict(zip(o['t'], o['pm']))                           # station, hourly
    from readings import clean; Oh = clean(Oh, bk.replace(tzinfo=None))                           # drop what cannot be a reading (readings.py)
if not Oh and os.path.exists('live.html'):
    # Air4Thai did not answer at all: take the measured hours from our own last page, so one outage does not drop the page to the raw model
    try:
        s0 = open('live.html', encoding='utf-8').read(); q = json.JSONDecoder().raw_decode(s0[s0.index('const D=') + 8:])[0]['aq']
        if q.get('obsUntil'): Oh = {t: v for t, v in zip(q['time'], q['pm']) if t <= q['obsUntil'] and v is not None}
        print('station hours taken from the last page, until', q.get('obsUntil'))
    except Exception as e: print('last page not usable for station hours:', type(e).__name__)

def daily(src, need=18):
    g = {}
    for k, v in src.items(): g.setdefault(k[:10], []).append(v)
    return {k: mean(v) for k, v in g.items() if len(v) >= need}
Md, Od = {**a.get('md_cache', {}), **daily(Mh)}, daily(Oh)       # md_cache: only present when the forecast was reused
fcAt = min([x['reused'] for x in (w, a) if x.get('reused')] or [None])

# Station anchor: the last 24 station hours against the model for the same hours.
adj = None; T = None
if Oh:
    T = max(Oh); t0 = datetime.datetime.fromisoformat(T)
    win = [(t0 - datetime.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(24)]
    pairs = [(Oh[k], Mh[k]) for k in win if k in Oh and k in Mh]
    # When the station goes silent, its last level is a better guide than the raw world model for days. Smoke hours of 2024 to 2026, checked
    # twice (simulator and Fable, 24 Dec 2026; was 6 hours): the raw model showed over half of the red hours as less than red, the last level
    # 9 to 19% on the first day and about a third on the fourth. Rain clears the air, so after 2 mm the limit is 48 hours, not 96.
    wet = 0
    try:
        s0 = open('live.html', encoding='utf-8').read(); q = json.JSONDecoder().raw_decode(s0[s0.index('const D=') + 8:])[0]['year']
        d0 = datetime.date.fromisoformat(q['d0']); wet = sum(v or 0 for i, v in enumerate(q.get('rn') or []) if (d0 + datetime.timedelta(days=i)) >= t0.date())
        if q.get('rnp') and q['rnp'][0] >= T[:10]: wet += q['rnp'][1] or 0
    except Exception: pass
    fresh = (bk.replace(tzinfo=None) - t0).total_seconds() < (48 if wet >= 2 else 96) * 3600
    if len(pairs) >= 12 and fresh:   # 12 of 24 hours are enough for the level (18 until 24 Dec 2026)
        O24, M24 = mean([p[0] for p in pairs]), mean([p[1] for p in pairs])
        adj = {"off": round(O24 - M24, 1), "o24": round(O24, 1), "m24": round(M24, 1), "n": len(pairs)}
# Hour-by-hour shape (16 Dec 2026, GUIDE 6h): the city station's own typical day over the last 35 days, each hour
# against its day's mean (median, scaled to average 1). The world model's hourly shape misses the evening rise.
# Tested as live (tests/m4_roll.py, rolling 35 days, 57 mornings 20 Oct to 15 Dec) and checked independently on 17 Dec
# (tests/m4_check.py): hourly error 6.0 to 4.5, colour right 55% to 60%, orange-or-worse hours caught 0 to 12 of 39
# (false 4 to 10). The day level is the same as before.
P = None
if Oh:
    g = {}
    for k, v in Oh.items(): g.setdefault(k[:10], {})[int(k[11:13])] = v
    sd = [x for x, hs in g.items() if day(-35) <= x < today and len(hs) >= 20 and mean(list(hs.values())) > 0]
    r = {}
    for x in sd:
        m_ = mean(list(g[x].values()))
        for hh, v in g[x].items(): r.setdefault(hh, []).append(v / m_)
    if len(sd) >= 14 and len(r) == 24:
        med = {hh: statistics.median(v) for hh, v in r.items()}; s_ = mean(list(med.values()))
        P = {hh: v / s_ for hh, v in med.items()}
    if adj: adj["shape"] = len(sd) if P else 0
# Stopgap (22 Dec 2026, after the 23 Dec forecast fell to 1.1 on the 1.0 floor): when the model's last 24 h is over 2.5 times the
# station's, the half-change step can push the level below anything ever measured. Then the day level stays at the station's last
# 24 h (no model change) and the page and cards say the forecast is uncertain. Tested in the lab tests/stopgap_test.py: it fires
# on 5 of 355 smoke-season days and 0 of the last 33; Thai colour 237 -> 237, US 248 -> 249, MAE unchanged. 2.5 is a starting guess.
UNC = bool(adj) and adj["m24"] > 2.5 * adj["o24"]
if UNC: adj["unc"] = 1
def lv(k):                                    # the forecast's day level: station's last 24 h plus half the model's change
    if UNC: return adj["o24"]
    return max(1.0, adj["o24"] + 0.5 * (Md.get(k[:10], adj["m24"]) - adj["m24"]))
def fc(k):                                    # forecast for one future hour
    if not adj: return Mh[k]
    if not P: return adj["o24"] if UNC else max(1.0, adj["o24"] + (Mh[k] - adj["m24"]) - 0.5 * (Md.get(k[:10], adj["m24"]) - adj["m24"]))
    v = lv(k) * P[int(k[11:13])]
    if T in Oh:                               # the first hours start from the last measured hour, fading in 3 h
        hrs = (datetime.datetime.fromisoformat(k) - datetime.datetime.fromisoformat(T)).total_seconds() / 3600
        v += (Oh[T] - lv(T) * P[int(T[11:13])]) * math.exp(-hrs / 3)
    return max(1.0, v)
t_from = day(-7) + 'T00:00'
times = [t for t in a['hourly']['time'] if t >= t_from and t in Mh]
pm = [Oh[t] if (T and t <= T and t in Oh) else (round(fc(t), 1) if (not T or t > T) else round(Mh[t] + (adj["off"] if adj else 0), 1)) for t in times]
series = dict(zip(times, pm))
Fd = daily({t: v for t, v in series.items() if not T or t > T}, need=20)     # forecast daily means, full days only

# Forecast log. It travels inside the page: live.html is the page as last published.
log = []
for src in ('log.json', 'live.html'):
    try:
        txt = open(src).read()
        if src == 'live.html':
            m = re.search(r'"log":(\[.*?\]),"score"', txt, re.S); log = json.loads(m.group(1)) if m else []
        else: log = json.loads(txt)
        if log: break
    except Exception: pass
_newlog = bool(adj) and not any(e['d'] == today for e in log)   # True only in the build that takes today's entry
if _newlog:
    log.append({"d": today, "f": {day(k): round(Fd[day(k)], 1) for k in (1, 2, 3) if day(k) in Fd},
                "m": {day(k): round(Md[day(k)], 1) for k in (1, 2, 3) if day(k) in Md}})
log = log[-120:]; json.dump(log, open('log.json', 'w'))
# Level log (22 Dec 2026, independent review): when the forecast log takes today's entry (the first build after midnight), keep the
# inputs and the day level of each candidate method for the next 3 days, so the permanent method is chosen on live days.
# page = what the page shows; cur = half the model's change, no stopgap; half = o24 x sqrt(model / m24); same = the last full day
# measured (yesterday); o24 = the station's last 24 h. Appends to ../data/levels.jsonl. Nothing here reaches the page.
try:
    _LF = '../data/levels.jsonl'
    if _newlog and not (os.path.exists(_LF) and any(json.loads(l).get('d') == today for l in open(_LF) if l.strip())):
        _o, _m = adj["o24"], adj["m24"]; _y = Od.get(day(-1))
        _row = {"d": today, "at": bk.strftime('%Y-%m-%dT%H:%M'), "obs": T, "o24": _o, "m24": _m, "unc": int(UNC), "f": {}}
        for _k in (1, 2, 3):
            _x = day(_k)
            if _x in Md:
                _c = Md[_x]
                _row["f"][_x] = {"page": round(Fd[_x], 1) if _x in Fd else None, "model": round(_c, 1), "cur": round(max(1.0, _o + 0.5 * (_c - _m)), 1),
                                 "half": round(_o * math.sqrt(_c / _m), 1) if _m > 0 and _c > 0 else None, "same": round(_y, 1) if _y is not None else None, "o24": _o}
        open(_LF, 'a').write(json.dumps(_row, separators=(',', ':')) + '\n')
except Exception as e:
    print('levels log skipped:', type(e).__name__)
liveX = [(e['f'][x], e['m'].get(x), Od[x], x) for e in log for x in [(datetime.date.fromisoformat(e['d']) + datetime.timedelta(days=1)).isoformat()] if x in e['f'] and x in Od and x < today]
live = [r[:3] for r in liveX]   # liveX keeps the date of each checked day (weekly card's forecast check, 20 Dec 2026)
# Backtest on the station days we hold: yesterday's station level plus half the model's expected change.
bt = []; btd = []   # btd: the date of each backtest row, for the scorecard's day strip
for x in sorted(Od):
    b = (datetime.date.fromisoformat(x) - datetime.timedelta(days=1)).isoformat()
    if x < today and b in Od and b in Md and x in Md: bt.append((max(1.0, Od[b] + 0.5 * (Md[x] - Md[b])), Md[x], Od[x])); btd.append(x)
def tally(rows):
    if not rows: return None
    return {"n": len(rows), "hit": sum(lvl(f) == lvl(o) for f, m, o in rows), "mae": round(mean([abs(f - o) for f, m, o in rows]), 1),
            "mhit": sum(lvl(m) == lvl(o) for f, m, o in rows if m is not None), "mmae": round(mean([abs(m - o) for f, m, o in rows if m is not None] or [0]), 1)}
# liveDays: the live rows themselves, so the page can count them on either scale (Thai or US AQI, step 61, 20 Dec 2026).
score = {"live": tally(live), "back": tally(bt), "days": [[d, round(f, 1), round(m, 1), round(o, 1)] for d, (f, m, o) in zip(btd, bt)], "since": log[0]['d'] if log else None,
         "liveDays": [[round(f, 1), None if m is None else round(m, 1), round(o, 1), x] for f, m, o, x in liveX],
         "season": json.load(open('season_test.json')) if os.path.exists('season_test.json') else None}

# River levels (wl.json, from ThaiWater). The change per hour comes from the reading the last published page carried.
wl = json.load(open('wl.json', encoding='utf-8')) if os.path.exists('wl.json') else None
if wl:
    prev = {}
    try:
        s0 = open('live.html', encoding='utf-8').read()
        prev = {x['id']: x for x in ((json.JSONDecoder().raw_decode(s0[s0.index('const D=') + 8:])[0].get('wl') or {}).get('st') or [])}
    except Exception: pass
    for x in wl['st']:
        p = prev.get(x['id'])
        if p and p.get('at'):
            dh = (datetime.datetime.fromisoformat(x['at']) - datetime.datetime.fromisoformat(p['at'])).total_seconds() / 3600
            if 0.5 <= dh <= 6: x['ch'] = round((x['msl'] - p['msl']) / dh, 3)       # metres an hour; missing when there is nothing to compare

W, H = 705, 500
px = lambda lon, lat: (round((lon - 97.5) / 4.5 * W), round((21.5 - lat) / 3 * H))
geo = {k: shape(v) for k, v in json.load(open('geo.json')).items()}
seen = {}; newest_fire = None        # newest detection of any confidence in the two-day download, for the page's how-fresh list
# NASA not heard from for over 12 hours (fetch.sh kept the old list): nothing is counted from it, because the page counts the last 24 hours and an old list
# would read as "few fires". fstale is when NASA last answered; the page then says "no fire data since ..." (29 Dec 2026).
fat = [open(f'fat_{S}.txt').read().strip() for S in ('VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT') if os.path.exists(f'fat_{S}.txt')]
fstale = None
try:
    if fat and (now - datetime.datetime.fromisoformat(min(fat).replace('Z', '+00:00'))).total_seconds() > 12 * 3600: fstale = min(fat)
except Exception as e:
    print('fire list age not read:', type(e).__name__)
# The 24 hours run back from the newest satellite pass we have, not from the clock (2 Jan 2027, the owner's yes): the big pass is at about 13:44, and its
# fires used to drop out a day later while the new pass was still on its way from NASA (41 fires at 13:29, 7 at 15:15, with nothing put out).
# Never more than 30 hours old, so that a few days without any fire, or a silent satellite, cannot keep old ones on the page.
def fire_cut(now, rows):
    new = max((t for t in rows if t <= now), default=None)
    return max(new - datetime.timedelta(hours=24), now - datetime.timedelta(hours=30)) if new else now - datetime.timedelta(hours=24)
_ft = lambda r: datetime.datetime.strptime(r['acq_date'] + r['acq_time'].zfill(4), '%Y-%m-%d%H%M').replace(tzinfo=datetime.timezone.utc)
fcut = fire_cut(now, [_ft(r) for S in ('VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT') for r in csv.DictReader(open(f'f_{S}.csv'))])
for S in ('VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT'):
    for r in csv.DictReader(open(f'f_{S}.csv')):
        t = datetime.datetime.strptime(r['acq_date'] + r['acq_time'].zfill(4), '%Y-%m-%d%H%M').replace(tzinfo=datetime.timezone.utc)
        if newest_fire is None or t > newest_fire: newest_fire = t
        if t <= fcut or r.get('confidence') == 'l': continue
        lat, lon = float(r['latitude']), float(r['longitude'])
        key = (round(lat / 0.01), round(lon / 0.01))            # about 1 km cells: one fire seen twice counts once
        frp = float(r['frp'] or 0)
        if key not in seen or frp > seen[key][2]: seen[key] = (lat, lon, frp, t)
if fstale: seen = {}; print('fires: NASA last answered', fstale, '- nothing counted, the page says so')
# Nearest town for each fire, so a reader can tap a dot and see roughly where it is. towns.json: GeoNames (CC BY 4.0).
import math
towns = json.load(open('towns.json', encoding='utf-8')) if os.path.exists('towns.json') else []
def near(lat, lon):
    best = None
    for i, (en, th, tla, tlo) in enumerate(towns):
        dy = (lat - tla) * 111.2; dx = (lon - tlo) * 111.2 * math.cos(math.radians(tla)); d = math.hypot(dx, dy)
        if best is None or d < best[1]: best = (i, d, (math.degrees(math.atan2(dx, dy)) + 360) % 360)     # bearing from the town to the fire
    return best
by = {'TH': 0, 'MM': 0, 'LA': 0, 'CN': 0}; pts = []; used = {}
for lat, lon, frp, t in seen.values():
    p = Point(lon, lat); c = next((k for k, g in geo.items() if g.contains(p)), None)
    if c in by: by[c] += 1
    x, y = px(lon, lat); row = [x, y, 3 if frp < 5 else 4 if frp < 20 else 6]
    nb = near(lat, lon)
    if nb:
        i, dkm, brg = nb; lt = t + datetime.timedelta(hours=7)
        row += [used.setdefault(i, len(used)), round(dkm) if dkm < 10 else int(round(dkm / 5) * 5), int(round(brg / 45)) % 8, c or '', lt.strftime('%H:%M'), 0 if lt.date().isoformat() == today else 1]
    pts.append(row)
# Peak days bring thousands of fires, about 40 bytes each in the page. Keep every fire within 150 km (225 map units: the wind fan and the
# counts use them) and drop the weakest farther ones past MAXP. The totals by country are counted before this (24 Dec 2026).
MAXP = 7000; nfire = len(pts)
if len(pts) > MAXP:
    cx0, cy0 = px(99.83, 19.91); far = lambda r: math.hypot(r[0] - cx0, r[1] - cy0) > 230
    keep = [r for r in pts if not far(r)]; rest = sorted((r for r in pts if far(r)), key=lambda r: (-r[2], r[8]))
    pts = keep + rest[:max(0, MAXP - len(keep))]; print(f'fires: {nfire} found, {len(pts)} drawn')
# One-year view. year.json is a fixed starting record. After that the record travels inside the page, like the forecast log:
# each build reads the last published page, adds finished days, and keeps the latest 365. Fire days are UTC days.
yr = json.load(open('year.json')) if os.path.exists('year.json') else {}
# Rain travels the same way. Each build notes today's rain so far (rnp). The first build of the next day files it as that day's total.
rn = {}; rnp = None
try:
    s0 = open('live.html', encoding='utf-8').read(); py = json.JSONDecoder().raw_decode(s0[s0.index('const D=') + 8:])[0].get('year')
    if py:
        d0 = datetime.date.fromisoformat(py['d0'])
        for i, (p, f) in enumerate(zip(py['pm'], py['fi'])):
            k = (d0 + datetime.timedelta(days=i)).isoformat(); old = yr.get(k, [None, None])
            yr[k] = [p if p is not None else old[0], f if f is not None else old[1]]
        for i, v in enumerate(py.get('rn') or []):
            if v is not None: rn[(d0 + datetime.timedelta(days=i)).isoformat()] = v
        rnp = py.get('rnp')
        if rnp and rnp[0] < today: rn[rnp[0]] = rnp[1]; rnp = None
except Exception: pass
for k, v in Od.items():
    if k < today: yr[k] = [round(v, 1), yr.get(k, [None, None])[1]]
if today in d['time'] and d.get('precipitation_sum') and d['precipitation_sum'][d['time'].index(today)] is not None: rnp = [today, d['precipitation_sum'][d['time'].index(today)]]
uy = (now.date() - datetime.timedelta(days=1)).isoformat(); cells = set()
for S in ('VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT'):
    for r in csv.DictReader(open(f'f_{S}.csv')):
        if r['acq_date'] == uy and r.get('confidence') != 'l': cells.add((round(float(r['latitude']) / 0.01), round(float(r['longitude']) / 0.01)))
if not fstale and (not fat or min(fat)[:10] > uy) and (cells or uy not in yr or yr[uy][1] is None): yr[uy] = [yr.get(uy, [None, None])[0], max(len(cells), yr.get(uy, [None, 0])[1] or 0)]   # only from a list fetched after that UTC day ended, and never from an old one: no number is better than a low one
year = None
if yr:
    last = datetime.date.fromisoformat(max(yr)); ks = [(last - datetime.timedelta(days=364 - i)).isoformat() for i in range(365)]
    year = {"d0": ks[0], "pm": [yr.get(k, [None, None])[0] for k in ks], "fi": [yr.get(k, [None, None])[1] for k in ks], "rn": [rn.get(k) for k in ks], "rnp": rnp}
# Season card: past smoke seasons, kept in seasons.json (season_make.py adds each finished one). This season is read from the one-year record above.
ss = json.load(open('seasons.json')) if os.path.exists('seasons.json') else {}
sy = int(today[:4]); race = {"y": sy, "past": {k: v for k, v in ss.items() if int(k) < sy}} if str(sy - 1) in ss else None
# Fires by country, season by season. One satellite for every year: NOAA-20 from 22 Dec 2026 (../data/fire_years_n20.json; Suomi-NPP
# stopped 2 Nov 2026, and its 2019-2026 counts were within 4% of NOAA-20's each season). Falls back to Suomi-NPP if the NOAA-20 file
# is missing a season the Suomi-NPP file has. fire_years.py fills both. Totals only reach the page.
fy = None
_fp = '../data/fire_years_n20.json'
try:
    if not set(json.load(open('../data/fire_years.json')).get('years', {})) <= set(json.load(open(_fp)).get('years', {})): _fp = '../data/fire_years.json'
except Exception:
    _fp = '../data/fire_years.json'
if os.path.exists(_fp):
    try:
        _f = json.load(open(_fp))
        _y = {k: {c: sum(v[c]) for c in ('TH', 'MM', 'LA', 'CN')} | {"nrt": 'NRT' in v.get('src', ''), "empty": v.get('empty', 0), "gap": sum(1 for i in range(31, 120) if not any(v[c][i] for c in ('TH', 'MM', 'LA', 'CN')))} for k, v in sorted(_f.get('years', {}).items())}
        fy = {"y": _y} if len(_y) >= 3 else None
    except Exception as e:
        print('fire years not read:', e)
# Hill spots (hills.json): where each sits on the fire map, and how many fires were seen within 20 km in the last 24 hours.
hills = json.load(open('hills.json', encoding='utf-8')) if os.path.exists('hills.json') else None
if hills:
    for sp in hills['spots']:
        sp['x'], sp['y'] = px(sp['lon'], sp['lat'])
        sp['fires'] = None if fstale else sum(1 for la, lo, _, _ in seen.values() if math.hypot((la - sp['lat']) * 111.2, (lo - sp['lon']) * 111.2 * math.cos(math.radians(sp['lat']))) <= 20)   # None: not known
# Air by neighbourhood (nb.json from GISTDA): area estimates, plus the district outlines for the province map.
nb = json.load(open('nb.json', encoding='utf-8')) if os.path.exists('nb.json') else None
nb_at = nb and nb.get('at')                              # GISTDA's own time, for the health file: a stand-in must not hide that GISTDA is silent
if not nb and os.path.exists('nb_alt.json'): nb = json.load(open('nb_alt.json', encoding='utf-8'))   # estimates from the official stations (nb_alt.py), marked "alt"
if nb and os.path.exists('nbmap.json'): nb['map'] = json.load(open('nbmap.json'))
ftowns = [towns[i][:2] for i, _ in sorted(used.items(), key=lambda kv: kv[1])]
cities = [[*px(99.83, 19.91), 'Chiang Rai', 'เชียงราย', 1], [*px(98.99, 18.79), 'Chiang Mai', 'เชียงใหม่', 0], [*px(99.60, 21.29), 'Kengtung', 'เชียงตุง', 0], [*px(101.40, 20.95), 'Luang Namtha', 'หลวงน้ำทา', 0], [*px(99.90, 19.17), 'Phayao', 'พะเยา', 0], [*px(100.78, 18.78), 'Nan', 'น่าน', 0]]
mt = [t for t in a['hourly']['time'] if t >= t_from and t in Mh]
import code_id
D = {"gen": now.isoformat(timespec='seconds'), "code": code_id.code_id(), "fcAt": fcAt,
     "mdl": {"t": mt, "v": [Mh[t] for t in mt], "md": {k: round(v, 3) for k, v in sorted(Md.items())[-45:]}},
     "wx": {"time": h['time'], "temp": h['temperature_2m'], "pp": h['precipitation_probability'], "code": h['weather_code'], "ws": h['wind_speed_10m'], "wd": h['wind_direction_10m'], "uv": h.get('uv_index'),
            "blh": h.get('boundary_layer_height'), "cc": h.get('cloud_cover'), "t850": h.get('temperature_850hPa'),   # blh to t850: spike log only
            "hi": h.get('heat_index') or heat.row(h['temperature_2m'], h.get('relative_humidity_2m'))},   # heat index by the hour (heat.py): the Heat lane of "Best time outside"
     "aq": {"time": times, "pm": pm, "obsUntil": T, "obsPrev": bool(T and (datetime.datetime.fromisoformat(T) - datetime.timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M') in Oh), "adj": adj},
     "day": {"time": d['time'], "tmax": d['temperature_2m_max'], "tmin": d['temperature_2m_min'], "pp": d['precipitation_probability_max'], "rs": d.get('precipitation_sum'), "code": d['weather_code'], "uv": d['uv_index_max'], "rise": d['sunrise'], "set": d['sunset']},
     "fire": {"pts": pts, "by": by, "n": nfire, "towns": ftowns, **({"stale": fstale} if fstale else {})}, "st": (json.load(open('st.json')) if os.path.exists('st.json') else None),
     "river": (json.load(open('river.json')) if os.path.exists('river.json') else None), "riverPts": (json.load(open('river_pts.json', encoding='utf-8')) if os.path.exists('river_pts.json') else None), "kokmap": (json.load(open('kokmap.json', encoding='utf-8')) if os.path.exists('kokmap.json') else None), "wl": wl,
     "city": (json.load(open('city.json', encoding='utf-8')) if wl and os.path.exists('city.json') else None),
     "year": year, "race": race, "fy": fy, "hills": hills, "nb": nb, "log": log, "score": score, "map": {"paths": json.load(open('map.json')), "cities": cities}}
# The airport's hourly report (metar_fetch.py): measured visibility, temperature and wind for the "Right now" lines.
ap = json.load(open('metar.json')) if os.path.exists('metar.json') else None
D['ap'] = ap and {k: ap.get(k) for k in ('at', 'vis', 'wind', 'temp', 'wx', 'cov', 'pic', 'wdir', 'gust')}   # cov, pic, wdir and gust are for the front screen's picture
sat = json.load(open('sat.json')) if os.path.exists('sat.json') and os.path.exists('sat.jpg') else None; D['sat'] = sat and {'day': sat['day']}
# Alert sign-up (15 Dec 2026; corrected 22 Dec): @469kypvq is a Thailand account (LOG 15 Dec 23:10), so paid plans are available.
# LINE's own Thai price table (lineforbusiness.com/th/service/line-oa-features, read 22 Dec 2026): Free 300 messages a month,
# Basic 1,280 baht for 15,000 (extra 0.1 baht each), Pro 1,780 baht for 35,000 (extra 0.06), before 7% VAT. Messages count per
# follower reached. No follower cap (the owner, 23 Dec 2026; it was 6 on the free plan and 150 on a paid one): anyone can join. When the
# month's messages run low, alert.py keeps the last ones for red alerts, then stops LINE; Telegram has no limit and is listed first.
try:
    _ls = json.load(open('../data/line_stats.json'))
except Exception:
    _ls = {}
_free = not (_ls.get('type') == 'limited' and (_ls.get('limit') or 0) > 300)   # unknown counts as free, the safe side
_pu = json.load(open('../site.json')).get('push') or {}                 # phone notifications (push_send.py); left out until the key and the list exist
if _pu.get('key') and str(_pu.get('store', '')).startswith('https://script.google.com/macros/s/'): D['push'] = {"on": bool(_pu.get('on')), "key": _pu['key'], "store": _pu['store']}
D['subs'] = {"line": "@469kypvq", "lineOpen": True, "lineFree": _free, "tg": "chiangraitoday"}
# Earthquakes: the last 30 days (eq_fetch.py), the wider map's outlines and the strong quakes since 1976 (both made once by eq_make.py).
eq = json.load(open('eq.json', encoding='utf-8')) if os.path.exists('eq.json') else None
if eq and os.path.exists('eqmap.json'):
    D['eq'] = {k: eq[k] for k in ('src', 'at', 'ev', 'got') if k in eq}
    # The map outlines and the strong quakes since 1976 ride in the page since 29 Dec 2026 (about 8 KB more when packed). As a separate file they arrived just after
    # the first drawing and made the page draw every card again, about a third of a second on a slow phone. site.py still publishes eq_static.json for old copies of the page.
    D['eqs'] = {'map': json.load(open('eqmap.json')), 'hist': json.load(open('eq_hist.json')) if os.path.exists('eq_hist.json') else None}
# Health file, read by the outside timer. One entry per source: "at" is the time of its newest data (UTC), "limit" is how old
# that may get, in minutes, before the timer emails the owner. A source with no data at all has "at": null.
def _utc(t):          # times on the page are Chiang Rai clock time unless they carry a zone
    if not t: return None
    x = datetime.datetime.fromisoformat(t)
    if x.tzinfo is None: x = x.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=7)))
    return x.astimezone(datetime.timezone.utc).isoformat(timespec='minutes')
health = {"gen": D['gen'], "src": {
    "city station": {"at": _utc(D['st'] and D['st'].get('time')), "limit": 180},
    "station hourly record": {"at": _utc(T), "limit": 300},
    "weather and air forecast": {"at": _utc(fcAt) if fcAt else D['gen'], "limit": 720},
    "river levels": {"at": _utc(max((x.get('at') for x in (wl or {}).get('st', []) if x.get('at')), default=None)), "limit": 360},
    "air by neighbourhood": {"at": _utc(nb_at), "limit": 240},
    "hill spots": {"at": _utc(hills and hills.get('at')), "limit": 480},
    "airport report": {"at": _utc(ap and ap.get('at')), "limit": 180},
    "satellite photo": {"at": _utc(sat and sat.get('at')), "limit": 2160},
    "earthquake list": {"at": _utc(eq and eq.get('at')), "limit": 4320},
    "fires": {"at": _utc(min(fat).replace('Z', '+00:00')) if fat else None, "limit": 720}}}   # when NASA last gave us a list (29 Dec 2026): past 12 hours the page says "no fire data" and the outside timer tells the owner; a dead key looks the same   # the newest quake in the feed: the region has several a day, so three silent days means the feed has stalled
json.dump(health, open('health.json', 'w'), ensure_ascii=False, indent=1)
D['fresh'] = {k: [health['src'][n]['at'], health['src'][n]['limit']] for k, n in (('st', 'city station'), ('obs', 'station hourly record'), ('fc', 'weather and air forecast'), ('wl', 'river levels'), ('nb', 'air by neighbourhood'), ('hills', 'hill spots'), ('ap', 'airport report'), ('sat', 'satellite photo'), ('eq', 'earthquake list'))}   # the page's own "how fresh" list
if nb and nb.get('alt'): D['fresh']['nb'][0] = _utc(nb['at'])      # the page shows the stand-in's time; the health file keeps GISTDA's
D['fresh']['fire'] = [newest_fire.isoformat(timespec='minutes') if newest_fire else None, None]   # fires: no limit, an empty sky is not a fault
if fat and (now - datetime.datetime.fromisoformat(min(fat).replace('Z', '+00:00'))).total_seconds() > 1800: D['fresh']['fire'].append(min(fat))   # a reused list: when NASA was last really asked
s = json.dumps(D, separators=(',', ':'), ensure_ascii=False).replace('<', '\\u003c')
import tplsrc
open('index.html', 'w').write(tplsrc.read().replace('__DATA__', s))
print('health:', ', '.join(k + (' MISSING' if not v['at'] else '') for k, v in health['src'].items()))
print(len(s), 'bytes; fires', len(pts), by, '| station until', T, '| adjust', adj, '| log', len(log), '| score', score, '| forecast reused from ' + fcAt if fcAt else '')
