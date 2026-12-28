"""Keeps data that cannot be downloaded again later (data audit, 27 Dec 2026). Nothing here reaches the page and no message is sent.
Called at the end of nasa_log.py, so the workflow needs no change. A problem in one part never stops the others or the build.
Five parts, each writing under ../data (the workflow's "git add data" saves them):

  stations  Hourly PM2.5 at the four official stations (city 57t, Mae Sai 73t, Chiang Khong o68, Phayao 70t), from Air4Thai's
            history feed. Why: on 27 Dec 2026 that feed answered from 1 Oct 2026 only (September and March came back empty),
            so "Air4Thai still has it later" is not safe. Asks at most every 6 hours, from each station's last kept hour.
            ../data/stations/YYYY-MM.csv: hour, then one column per station.
  areas     GISTDA's hourly estimate for all 16 city subdistricts and 18 districts. GISTDA keeps 24 hours; dustboy.csv keeps
            only the 12 areas that sit beside a sensor (not Rim Kok, not Ban Du). Asks at most every 6 hours, 34 small calls.
            ../data/areas/YYYY-MM.csv: hour, then one column per area id. These are estimates, not sensors.
  archive   Six logs delete their own old rows (fcsnap, card_log, week_card and eve_trial after 120 rows; nasa_cf, silam and
            gistda_fc after 150 days; log.json after 120 days). Before that happens, rows older than 35 days are copied to
            ../data/archive/<name>/YYYY-MM.<csv|jsonl>. The live files are not touched, so nothing that reads them changes.
  gauges    Rain in the last hour at every ThaiWater rain gauge within 45 km of the clock tower (about 110 of them; rain_24h
            feed, province 57, no key). The feed holds only each gauge's newest reading, so this asks on every build and
            an hour with no build is lost. Why: measured rain on the ground, kept to test radar and a rain line for riders
            (desk idea "dry window", 28 Dec 2026). ../data/gauges/YYYY-MM.csv: hour, then one column per gauge id, in mm.
            ../data/gauges/stations.json names each gauge: name, place, distance and direction from the clock tower.
  tap       The waterworks figure in river.json is replaced by hand when a newer one is published. Each new version is added
            to ../data/tap_log.jsonl with the day it was first seen, so the earlier figures are not lost.

Times are Bangkok time, like the other logs. A value already kept is never replaced by an empty one.
Test: python3 keep_test.py. Replay: KEEP_DATA=/tmp/d KEEP_NOW=2027-03-01T08:00 python3 keep_log.py"""
import csv, json, math, os, ssl, urllib.request, concurrent.futures
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('KEEP_DATA', os.path.join(HERE, '..', 'data'))
UA = {"User-Agent": "chiangraitoday.org community page"}
STATIONS = ['57t', '73t', 'o68', '70t']
ST_FIRST = '2026-10-01'            # the feed's first day when this was written
EVERY_H, CHUNK_D, BACK_D = 6, 15, 60
TB = [570101, 570102, 570103, 570104, 570105, 570106, 570107, 570111, 570112, 570113, 570114, 570115, 570116, 570118, 570120, 570121]
AM = [5701 + i for i in range(18)]
AGE_D = 35
GAUGE_KM, TOWER = 45, (19.9072, 99.8310)      # the clock tower, as in city_make.py
TRIMMED = ['fcsnap.jsonl', 'card_log.jsonl', 'week_card.jsonl', 'eve_trial.jsonl', 'nasa_cf.csv', 'silam.csv', 'gistda_fc.csv']


def now_bk():
    s = os.environ.get('KEEP_NOW')
    return datetime.fromisoformat(s) if s else datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=7)


def num(v):
    try: x = float(v)
    except (TypeError, ValueError): return None
    return x if 0 <= x < 1000 else None


# ---- wide monthly tables (stations, areas): one row per hour, one column per id ----
def months(folder):
    d = os.path.join(DATA, folder)
    return sorted(f[:7] for f in os.listdir(d) if f.endswith('.csv')) if os.path.isdir(d) else []


def read_month(folder, month, cols):
    p, out = os.path.join(DATA, folder, month + '.csv'), {}
    if os.path.exists(p):
        with open(p, newline='') as f:
            for r in csv.DictReader(f): out[r['hour']] = {c: r.get(c, '') or '' for c in cols}
    return out


def last_hours(folder, cols):
    """The newest kept hour with a value, for each column; looks at the two newest months."""
    last = {}
    for m in months(folder)[-2:]:
        for h, r in read_month(folder, m, cols).items():
            for c in cols:
                if r[c] != '' and h > last.get(c, ''): last[c] = h
    return last


def merge(folder, cols, got):
    """got: {hour: {col: value}}. Adds to the monthly files; never empties a cell. Returns how many cells were new."""
    added, by = 0, {}
    for h, r in got.items(): by.setdefault(h[:7], {})[h] = r
    for m, rows in sorted(by.items()):
        cur = read_month(folder, m, cols); n0 = added
        for h, r in rows.items():
            row = cur.setdefault(h, {c: '' for c in cols})
            for c, v in r.items():
                if v is not None and row[c] == '': row[c] = ('%.1f' % v).rstrip('0').rstrip('.'); added += 1
        if added > n0:
            os.makedirs(os.path.join(DATA, folder), exist_ok=True)
            p = os.path.join(DATA, folder, m + '.csv')
            with open(p + '.tmp', 'w', newline='') as f:
                w = csv.writer(f); w.writerow(['hour'] + cols); w.writerows([h] + [cur[h][c] for c in cols] for h in sorted(cur))
            os.replace(p + '.tmp', p)
    return added


def head_cols(folder):
    """Every column already in the folder's monthly files, oldest first."""
    out = []
    for m in months(folder):
        with open(os.path.join(DATA, folder, m + '.csv'), newline='') as f:
            out += [c for c in next(csv.reader(f), [])[1:] if c not in out]
    return out


def due(last, now):
    """True when the newest kept hour of any column is EVERY_H or more hours old (or nothing is kept)."""
    if not last: return True
    return (now - datetime.fromisoformat(max(last.values()))).total_seconds() >= EVERY_H * 3600


# ---- stations ----
def _ctx():
    c = ssl.create_default_context()
    try:   # Air4Thai leaves two certificates out; le-chain.pem holds them (see obs_fetch.py). Checking stays on.
        c.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN; c.load_verify_locations(os.path.join(HERE, 'le-chain.pem'))
    except Exception: pass
    return c


def st_get(sid, a, b):
    u = f"https://air4thai.pcd.go.th/webV2/history/api/data.php?stationID={sid}&param=PM25&type=hr&stime=00&etime=23&sdate={a}&edate={b}"
    j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40, context=_ctx()))
    return {x['DATETIMEDATA'][:13].replace(' ', 'T') + ':00': num(x.get('PM25')) for x in j['stations'][0]['data']}


def stations(now, get=st_get):
    last = last_hours('stations', STATIONS)
    if not due(last, now): return 'stations: nothing due'
    got, bad = {}, []
    for sid in STATIONS:
        a = max(datetime.fromisoformat(last[sid]).date() - timedelta(days=1), now.date() - timedelta(days=BACK_D)) if sid in last \
            else datetime.fromisoformat(ST_FIRST).date()
        try:
            while a <= now.date():                      # ranges over a month come back empty, so ask in chunks
                b = min(a + timedelta(days=CHUNK_D - 1), now.date())
                for h, v in get(sid, a, b).items():
                    if num(v) is not None and h <= now.strftime('%Y-%m-%dT%H:00'): got.setdefault(h, {})[sid] = num(v)
                a = b + timedelta(days=1)
        except Exception as e:
            bad.append(f'{sid} {type(e).__name__}')
    n = merge('stations', STATIONS, got)
    return f'stations: {n} new readings' + (', not answered: ' + ', '.join(bad) if bad else '')


# ---- areas ----
def ar_get(kind, i):
    path = 'getPM25byTambon24hrs?tb_idn=' if kind == 'tb' else 'getPM25byAmphoe24hrs?ap_idn='
    j = json.load(urllib.request.urlopen(urllib.request.Request('https://pm25.gistda.or.th/rest/' + path + str(i), headers=UA), timeout=30))
    if j.get('status') != 200: raise ValueError('no history')
    return {x[1][:13] + ':00': num(x[0]) for x in j.get('graphHistory24hrs') or [] if x and x[1]}   # GISTDA's Z times are Bangkok time


def areas(now, get=ar_get):
    cols = [str(i) for i in TB + AM]
    if not due(last_hours('areas', cols), now): return 'areas: nothing due'
    got, bad, top = {}, 0, (now + timedelta(hours=1)).strftime('%Y-%m-%dT%H:00')
    def one(k):
        try: return k[1], get(*k)
        except Exception: return k[1], None
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        for i, h in ex.map(one, [('tb', i) for i in TB] + [('am', i) for i in AM]):
            if h is None: bad += 1; continue
            for t, v in h.items():
                if num(v) is not None and t <= top: got.setdefault(t, {})[str(i)] = round(num(v), 1)
    n = merge('areas', cols, got)
    return f'areas: {n} new values' + (f', {bad} of {len(cols)} areas not answered' if bad else '')


# ---- gauges ----
def ga_get():
    u = 'https://api-v3.thaiwater.net/api/v1/thaiwater30/public/rain_24h?province_code=57'
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))['data']


def gauges(now, get=ga_get):
    p = os.path.join(DATA, 'gauges', 'stations.json')
    known = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    got, new, seen = {}, 0, set()
    lo, hi = (now - timedelta(hours=48)).strftime('%Y-%m-%dT%H:00'), (now + timedelta(hours=1)).strftime('%Y-%m-%dT%H:00')
    for x in get():
        s = x.get('station') or {}
        try: sid, la, lon = str(int(s['id'])), float(s['tele_station_lat']), float(s['tele_station_long'])
        except (KeyError, TypeError, ValueError): continue
        dy, dx = (la - TOWER[0]) * 110.9, (lon - TOWER[1]) * 111.32 * math.cos(math.radians(TOWER[0]))
        km, v = math.hypot(dx, dy), num(x.get('rain_1h'))
        try: h = (datetime.fromisoformat(str(x.get('rainfall_datetime') or '').replace(' ', 'T')) + timedelta(minutes=30)).strftime('%Y-%m-%dT%H:00')
        except ValueError: continue      # to the nearest hour: a reading at 12:50 (rain since 11:50) sits with the 13:00 readings
        if km > GAUGE_KM or v is None or not lo <= h <= hi: continue
        if sid not in known:
            g = x.get('geocode') or {}
            known[sid] = {"name": (s.get('tele_station_name') or {}).get('th') or '', "amphoe": (g.get('amphoe_name') or {}).get('en') or '',
                          "agency": ((x.get('agency') or {}).get('agency_shortname') or {}).get('en') or '', "lat": round(la, 4), "lon": round(lon, 4),
                          "km": round(km, 1), "from": ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][round(math.degrees(math.atan2(dx, dy)) / 45) % 8]}
            new += 1
        got.setdefault(h, {})[sid] = v; seen.add(sid)
    n = merge('gauges', list(dict.fromkeys(head_cols('gauges') + list(known))), got)      # the files' own columns first: a lost stations.json cannot drop a kept gauge
    if new:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(known, f, ensure_ascii=False, indent=0)
        os.replace(p + '.tmp', p)
    wet = sum(1 for r in got.values() for v in r.values() if v > 0)
    return f'gauges: {n} new readings from {len(seen)} gauges' + (f', {wet} with rain' if wet else '') + (f', {new} gauges new' if new else '')


# ---- archive ----
def _key(name, line):
    if name.endswith('.csv'): return line.split(',', 1)[0]
    r = json.loads(line); return str(r.get('d') or r.get('at') or '')


def archive(now):
    cut, total = (now - timedelta(days=AGE_D)).strftime('%Y-%m-%d'), 0
    for name in TRIMMED + ['log.json']:
        try:
            p = os.path.join(DATA, name)
            if not os.path.exists(p): continue
            if name == 'log.json': head, lines, ext = None, [json.dumps(e, sort_keys=True, separators=(',', ':')) for e in json.load(open(p))], 'jsonl'
            else:
                L = [l.rstrip('\n') for l in open(p, encoding='utf-8') if l.strip()]
                head, lines, ext = (L[0], L[1:], 'csv') if name.endswith('.csv') else (None, L, 'jsonl')
            by = {}
            for l in lines:
                k = _key('x.jsonl' if name == 'log.json' else name, l)
                if len(k) >= 10 and k[:10] < cut: by.setdefault(k[:7], []).append(l)
            for m, rows in sorted(by.items()):
                d = os.path.join(DATA, 'archive', name.split('.')[0]); q = os.path.join(d, f'{m}.{ext}')
                have = set(l.rstrip('\n') for l in open(q, encoding='utf-8')) if os.path.exists(q) else set()
                new = [l for l in rows if l not in have]
                if not new: continue
                os.makedirs(d, exist_ok=True)
                with open(q, 'a', encoding='utf-8') as f:
                    if head and not have: f.write(head + '\n')
                    f.write('\n'.join(new) + '\n')
                total += len(new)
        except Exception as e:
            print(f'keep: archive of {name} skipped,', type(e).__name__)
    return f'archive: {total} rows copied'


# ---- tap ----
def tap(now):
    tp = json.load(open(os.path.join(HERE, 'river.json'), encoding='utf-8')).get('tap')
    if not tp: return 'tap: no figure in river.json'
    p = os.path.join(DATA, 'tap_log.jsonl')
    L = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else []
    if L and L[-1]['tap'] == tp: return 'tap: unchanged'
    with open(p, 'a', encoding='utf-8') as f: f.write(json.dumps({'seen': now.strftime('%Y-%m-%d'), 'tap': tp}, ensure_ascii=False, separators=(',', ':')) + '\n')
    return 'tap: new figure kept'


def run():
    now = now_bk(); os.makedirs(DATA, exist_ok=True)
    for part in (stations, areas, gauges, archive, tap):
        try: print('keep:', part(now))
        except Exception as e: print(f'keep: {part.__name__} skipped,', type(e).__name__)   # never the word the workflow treats as a stop


if __name__ == '__main__':
    run()
