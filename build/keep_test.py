"""Checks keep_log.py without touching the network or ../data. Run: python3 keep_test.py"""
import csv, json, os, sys, tempfile, shutil
from datetime import datetime, timedelta
T = tempfile.mkdtemp(); os.environ['KEEP_DATA'] = T
import keep_log as K
ok = 0
def check(name, cond):
    global ok
    if not cond: print('WRONG:', name); shutil.rmtree(T); sys.exit(1)
    ok += 1
rd = lambda folder, m: list(csv.DictReader(open(os.path.join(T, folder, m + '.csv'))))

# stations: first run starts at the feed's first day, in chunks no longer than 15 days; bad values and future hours are left out
calls = []
def fake_st(sid, a, b):
    calls.append((sid, a, b)); out = {}; d = datetime(a.year, a.month, a.day)
    while d.date() <= b:
        for h in range(24): out[(d + timedelta(hours=h)).strftime('%Y-%m-%dT%H:00')] = None if h == 3 else (-1 if h == 4 else 10 + h)
        d += timedelta(days=1)
    if sid == 'o68': raise OSError('down')
    return out
now = datetime(2026, 11, 2, 8, 30)
msg = K.stations(now, fake_st)
check('chunks are 15 days or less', all((b - a).days < 15 for _, a, b in calls))
check('first call starts 1 Oct', str(calls[0][1]) == '2026-10-01')
octo, nov = rd('stations', '2026-10'), rd('stations', '2026-11')
check('October has 31 days x 22 good hours', len(octo) == 31 * 22 and octo[0]['hour'] == '2026-10-01T00:00')
check('no future hour', nov[-1]['hour'] == '2026-11-02T08:00')
check('a station that does not answer leaves its column empty and is named', all(r['o68'] == '' for r in octo) and 'o68' in msg)
check('values kept as given', octo[0]['57t'] == '10' and octo[5]['57t'] == '17')
# second run within 6 hours asks nothing; after 6 hours it asks from the day before the last kept hour
calls.clear(); K.stations(now + timedelta(hours=2), fake_st); check('nothing asked within 6 hours', calls == [])
K.stations(now + timedelta(hours=7), fake_st); check('later run starts the day before', str([c for c in calls if c[0] == '57t'][0][1]) == '2026-11-01')
# a kept value is never emptied or changed
K.merge('stations', K.STATIONS, {'2026-10-01T00:00': {'57t': 99.0, 'o68': 5.0}})
r0 = rd('stations', '2026-10')[0]; check('kept value not replaced, empty cell filled', r0['57t'] == '10' and r0['o68'] == '5')

# areas: all 34 columns, one row per hour, a missing area is counted
def fake_ar(kind, i):
    if i == 570114 and fake_ar.down: raise OSError('down')
    return {f'2026-11-02T{h:02d}:00': 20 + h + i % 7 + 0.04 for h in range(0, 9)}
fake_ar.down = True
msg = K.areas(now, fake_ar); a = rd('areas', '2026-11')
check('34 area columns', len(a[0]) == 35 and len(a) == 9)
check('missing area counted and left empty', '1 of 34' in msg and a[0]['570114'] == '')
check('rounded to one decimal', a[0]['570103'] == str(round(20 + 570103 % 7 + 0.04, 1)).rstrip('0').rstrip('.'))
fake_ar.down = False; K.areas(now + timedelta(hours=7), fake_ar); check('gap filled on a later run', rd('areas', '2026-11')[0]['570114'] != '')

# gauges: only those within 45 km of the clock tower, each reading in its own hour's row, a new gauge gets a column without losing the others
def G(i, la, lon, v, t, name='ก'):
    return {'rain_1h': v, 'rainfall_datetime': t, 'station': {'id': i, 'tele_station_lat': la, 'tele_station_long': lon, 'tele_station_name': {'th': name}},
            'geocode': {'amphoe_name': {'en': 'Mueang'}}, 'agency': {'agency_shortname': {'en': 'HII'}}}
feed = [G(1, 19.91, 99.83, 0, '2026-11-02 07:00'), G(2, 19.95, 99.60, 2.5, '2026-11-02 06:50'), G(3, 18.9, 99.0, 9, '2026-11-02 07:00'), G(4, 19.9, 99.9, None, '2026-11-02 07:00'),
        G(5, 19.9, 99.8, 1, '2026-11-02 10:00'), G(6, 19.9, 99.8, 1, '2026-10-20 07:00'), {'rain_1h': 1, 'station': {}}]
msg = K.gauges(now, lambda: feed); g = rd('gauges', '2026-11'); names = json.load(open(os.path.join(T, 'gauges', 'stations.json'), encoding='utf-8'))
check('far, empty, future and stale gauges left out', sorted(g[0].keys()) == ['1', '2', 'hour'] and '2 new readings from 2 gauges, 1 with rain, 2 gauges new' in msg)
check('reading at 06:50 sits with the 07:00 readings', [r['hour'] for r in g] == ['2026-11-02T07:00'] and g[0]['2'] == '2.5' and g[0]['1'] == '0')
check('gauge named with distance and side', names['2']['from'] == 'W' and 23 < names['2']['km'] < 26 and names['1']['km'] < 1)
check('same feed again adds nothing', 'gauges: 0 new readings' in K.gauges(now, lambda: feed))
feed2 = [G(1, 19.91, 99.83, 3, '2026-11-02 08:00'), G(7, 19.92, 99.85, 4, '2026-11-02 08:00')]
K.gauges(now, lambda: feed2); g = rd('gauges', '2026-11')
check('new gauge gets a column, earlier values stay', sorted(g[0].keys()) == ['1', '2', '7', 'hour'] and g[0]['2'] == '2.5' and g[1]['7'] == '4' and g[1]['1'] == '3' and g[1]['2'] == '')
os.remove(os.path.join(T, 'gauges', 'stations.json')); K.gauges(now, lambda: [G(7, 19.92, 99.85, 0, '2026-11-02 09:00')]); g = rd('gauges', '2026-11')
check('a lost list of names does not drop kept gauges', sorted(g[0].keys()) == ['1', '2', '7', 'hour'] and g[0]['2'] == '2.5' and g[2]['7'] == '0')

# archive: only rows older than 35 days, by month, never twice, live file untouched
open(os.path.join(T, 'fcsnap.jsonl'), 'w').write(''.join(json.dumps({'d': d, 'x': 1}) + '\n' for d in ('2026-08-30', '2026-09-02', '2026-09-27', '2026-10-20', '2026-11-01')))
open(os.path.join(T, 'nasa_cf.csv'), 'w').write('run,t,pm\n2026-09-01T16:30,a,1\n2026-09-01T16:30,b,2\n2026-10-30T16:30,c,3\n')
json.dump([{'d': '2026-09-03', 'f': {}, 'm': {}}, {'d': '2026-11-01', 'f': {}, 'm': {}}], open(os.path.join(T, 'log.json'), 'w'))
before = open(os.path.join(T, 'fcsnap.jsonl')).read()
m1 = K.archive(now); m2 = K.archive(now)
A = lambda *p: open(os.path.join(T, 'archive', *p)).read().splitlines()
check('rows copied once', m1 == 'archive: 6 rows copied' and m2 == 'archive: 0 rows copied')
check('split by month', len(A('fcsnap', '2026-08.jsonl')) == 1 and len(A('fcsnap', '2026-09.jsonl')) == 2)
check('28 Sep and later stay out (35 days before 2 Nov)', not os.path.exists(os.path.join(T, 'archive', 'fcsnap', '2026-10.jsonl')))
check('csv keeps its header', A('nasa_cf', '2026-09.csv') == ['run,t,pm', '2026-09-01T16:30,a,1', '2026-09-01T16:30,b,2'])
check('log.json entries kept', json.loads(A('log', '2026-09.jsonl')[0])['d'] == '2026-09-03')
check('live file untouched', open(os.path.join(T, 'fcsnap.jsonl')).read() == before)
K.archive(now + timedelta(days=30)); check('later rows join later, nothing twice', len(A('fcsnap', '2026-09.jsonl')) == 2 and len(A('fcsnap', '2026-10.jsonl')) == 1 and len(A('nasa_cf', '2026-09.csv')) == 3)

# tap: kept once, again only when it changes
check('tap kept, then unchanged', K.tap(now) == 'tap: new figure kept' and K.tap(now) == 'tap: unchanged')
shutil.rmtree(T); print(f'keep_test: all {ok} checks right')
