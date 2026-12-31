"""Tests nb_alt.py on the saved logs: python3 nb_alt_test.py. Needs no network."""
import csv, datetime as dt, os, shutil, tempfile
import nb_alt as N
REAL = N.DATA; bad = []
def ok(n, c): print('ok  ' if c else 'BAD ', n); c or bad.append(n)
S = N.table('stations', '2026-12-01T00:00'); T0 = dt.datetime(2026, 12, 31, 18)            # the last hour with all 34 areas logged
last = lambda now, k=1: {s: {h: v * k for h, v in d.items() if (now - dt.timedelta(hours=30)).strftime(N.F) <= h <= now.strftime(N.F)} for s, d in S.items()}
tmp = tempfile.mkdtemp()
def cutdata(day):      # the logs as they stood when that day began
    d = tempfile.mkdtemp(dir=tmp)
    for f in ('stations', 'areas'):
        os.makedirs(os.path.join(d, f))
        for m in os.listdir(os.path.join(REAL, f)):
            R = list(csv.reader(open(os.path.join(REAL, f, m), newline='')))
            csv.writer(open(os.path.join(d, f, m), 'w', newline='')).writerows([R[0]] + [r for r in R[1:] if r[0] < day])
    return d
# 1. Never saw 31 Dec: how close to GISTDA's own numbers that day?
A = N.table('areas', '2026-12-31T00:00'); N.DATA = cutdata('2026-12-31T00:00'); miss = []
for h in (9, 12, 15, 18):
    now = dt.datetime(2026, 12, 31, h); j, why = N.make(now, last(now)); ok(f'31 Dec {h}:00 made ({why})', j)
    for r in (j or {'tb': [], 'am': []})['tb'] + (j or {'am': []})['am']:
        y = N.six(A[str(r['id'])], j['at']) if len([1 for k in A[str(r['id'])] if k <= j['at']]) >= 6 else None
        if y is not None: miss.append(abs(r['a6'] - y))
ok(f'31 Dec, unseen: average miss {sum(miss) / len(miss):.1f} over {len(miss)}', sum(miss) / len(miss) < 7)
N.DATA = REAL
# 2. Shape and scale
a, _ = N.make(T0, last(T0)); b, _ = N.make(T0, last(T0, 5))
ok('16 subdistricts and 18 districts, marked alt', len(a['tb']) == 16 and len(a['am']) == 18 and a['alt'] == 1)
ok('names in both languages', all(r['en'] and r['th'] for r in a['tb'] + a['am']))
ok('five times the smoke gives five times the estimate', all(abs(y['a6'] - 5 * x['a6']) < .5 for x, y in zip(a['tb'] + a['am'], b['tb'] + b['am'])))
# 3. When it must say no
g = last(T0); ok('no city station: not used', N.make(T0, {k: v for k, v in g.items() if k != '57t'})[0] is None)
ok('one station only: not used', N.make(T0, {'57t': g['57t']})[0] is None)
ok('two stations: used', N.make(T0, {k: g[k] for k in ('57t', '70t')})[0])
ok('old readings: not used', N.make(T0 + dt.timedelta(hours=8), g)[0] is None)
L = T0 + dt.timedelta(days=31); ok('GISTDA silent over 30 days: not used', N.make(L, {s: {(L - dt.timedelta(hours=i)).strftime(N.F): 30 for i in range(8)} for s in N.ST})[0] is None)
N.DATA = tmp; ok('no logs: not used', N.make(T0, g)[0] is None); N.DATA = REAL
shutil.rmtree(tmp); print('all good' if not bad else f'{len(bad)} BAD'); raise SystemExit(bool(bad))
