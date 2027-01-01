"""A stand-in for GISTDA's area estimates while GISTDA does not answer, or answers with numbers over four hours old (1 Jan 2027). Writes nb_alt.json, or removes it. Runs after nb_fetch.py.
nb.json stays GISTDA's alone: nothing here is ever logged as GISTDA's, so the stand-in can never learn from itself.

How: each area is worked out from the official Air4Thai stations (city 57t, Mae Sai 73t, Chiang Khong o68, Phayao 70t). The weights are learnt on
every run from our own logs: 6-hour averages at the stations against GISTDA's 6-hour average for the area, over the last 45 days. Weights are never
negative and there is no constant, so when the stations double the estimate doubles. That matters: a fitted line with a constant looked better on
average but read 11 too low on bad air.
Tested 1 Jan 2027 on days the weights had not seen: 12 areas 18 to 31 Dec, average miss 3.6; all 34 areas 27 to 31 Dec, 4.2. This is the distance to
GISTDA's estimate, not to the truth. Not tested in smoke season: no log yet reaches it. DustBoy sensors did worse (5.9 after correction).
Not used when: the city station has no recent reading, fewer than two stations answer, the logs hold under 4 days, GISTDA has been silent for over
30 days, or the newest logged days do not fit (see check). A problem here never stops the build and never prints the word the workflow stops on.
Test: python3 nb_alt_test.py"""
import csv, datetime as dt, json, os, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('NB_DATA', os.path.join(HERE, '..', 'data'))
ST = ['57t', '73t', 'o68', '70t']
LEARN_D, SILENT_D, MIN_ROWS, MIN_DAYS = 45, 30, 72, 4
TH = {570101: "เวียง", 570102: "รอบเวียง", 570103: "บ้านดู่", 570104: "นางแล", 570105: "แม่ข้าวต้ม", 570106: "แม่ยาว", 570107: "สันทราย", 570111: "แม่กรณ์",
      570112: "ห้วยชมภู", 570113: "ห้วยสัก", 570114: "ริมกก", 570115: "ดอยลาน", 570116: "ป่าอ้อดอนชัย", 570118: "ท่าสาย", 570120: "ดอยฮาง", 570121: "ท่าสุด",
      5701: "เมืองเชียงราย", 5702: "เวียงชัย", 5703: "เชียงของ", 5704: "เทิง", 5705: "พาน", 5706: "ป่าแดด", 5707: "แม่จัน", 5708: "เชียงแสน", 5709: "แม่สาย",
      5710: "แม่สรวย", 5711: "เวียงป่าเป้า", 5712: "พญาเม็งราย", 5713: "เวียงแก่น", 5714: "ขุนตาล", 5715: "แม่ฟ้าหลวง", 5716: "แม่ลาว", 5717: "เวียงเชียงรุ้ง", 5718: "ดอยหลวง"}
F = '%Y-%m-%dT%H:00'


def names():
    """The English names, read from nb_fetch.py's own lists without running it."""
    import ast
    out = {}
    for n in ast.parse(open(os.path.join(HERE, 'nb_fetch.py'), encoding='utf-8').read()).body:
        if isinstance(n, ast.Assign) and n.targets[0].id in ('TB', 'AM'): out[n.targets[0].id] = ast.literal_eval(n.value)
    return out['TB'], out['AM']


def num(v):
    try: x = float(v)
    except (TypeError, ValueError): return None
    return x if 0 <= x < 1000 else None


def table(folder, since):
    """{column: {hour: value}} from the monthly logs."""
    out, d = {}, os.path.join(DATA, folder)
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith('.csv') or f[:7] < since[:7]: continue
        for r in csv.DictReader(open(os.path.join(d, f), newline='')):
            if r['hour'] < since: continue
            for k, v in r.items():
                if k != 'hour' and num(v) is not None: out.setdefault(k, {})[r['hour']] = num(v)
    return out


def six(d, h):
    """Average of the six hours ending at h; at least four must be there."""
    t = dt.datetime.fromisoformat(h); v = [d[k] for k in ((t - dt.timedelta(hours=i)).strftime(F) for i in range(6)) if k in d]
    return sum(v) / len(v) if len(v) >= 4 else None


def fit(X, Y):
    """Least squares with no negative weight and no constant (coordinate descent)."""
    n = len(X[0]); G = [[sum(r[i] * r[j] for r in X) for j in range(n)] for i in range(n)]; b = [sum(r[i] * y for r, y in zip(X, Y)) for i in range(n)]; w = [0.0] * n
    for _ in range(3000):
        m = 0
        for i in range(n):
            if G[i][i] <= 0: continue
            z = max(0.0, (b[i] - sum(G[i][j] * w[j] for j in range(n) if j != i)) / G[i][i]); m = max(m, abs(z - w[i])); w[i] = z
        if m < 1e-7: break
    return w


dot = lambda w, x: sum(a * b for a, b in zip(w, x))


def live(now):
    """The stations' newest hours, straight from Air4Thai; a station that does not answer is left out."""
    import a4ssl
    out = {}
    for s in ST:
        u = f"https://air4thai.pcd.go.th/webV2/history/api/data.php?stationID={s}&param=PM25&type=hr&stime=00&etime=23&sdate={(now - dt.timedelta(days=1)).date()}&edate={now.date()}"
        try:
            j = json.load(a4ssl.urlopen(urllib.request.Request(u, headers={"User-Agent": "chiangraitoday.org community page"}), timeout=40))
            out[s] = {x['DATETIMEDATA'][:13].replace(' ', 'T') + ':00': num(x.get('PM25')) for x in j['stations'][0]['data'] if num(x.get('PM25')) is not None}
        except Exception: pass
    return out


def make(now, got):
    """(answer, why not). got: {station: {hour: value}} for the last hours."""
    top = now.strftime(F); got = {s: {h: v for h, v in d.items() if h <= top} for s, d in got.items()}
    if not got.get('57t'): return None, 'no city station'
    at = max(got['57t'])
    if (now - dt.datetime.fromisoformat(at)).total_seconds() > 4 * 3600: return None, 'city station too old'
    x = {s: six(got[s], at) for s in ST if s in got}; use = [s for s in ST if x.get(s) is not None]
    if '57t' not in use or len(use) < 2: return None, 'too few stations'
    since = (now - dt.timedelta(days=LEARN_D)).strftime(F); S, A = table('stations', since), table('areas', since)
    if not A or (now - dt.datetime.fromisoformat(max(max(d) for d in A.values()))).days >= SILENT_D: return None, 'nothing recent to learn from'
    X6 = {}
    for h in S.get('57t', {}):
        r = [six(S.get(s, {}), h) for s in use]
        if None not in r: X6[h] = r
    TB, AM = names(); out, miss, base = {}, [], []
    for i in list(TB) + list(AM):
        P = [(h, X6[h], y) for h in sorted(A.get(str(i), {})) if h in X6 and (y := six(A[str(i)], h)) is not None]; days = sorted({p[0][:10] for p in P})
        if len(P) < MIN_ROWS or len(days) < MIN_DAYS: return None, 'logs too short'
        # check: learn without the newest fifth of the days, then see how far off those days come out
        cut = days[-max(1, len(days) // 5)]; old = [p for p in P if p[0][:10] < cut]; w = fit([p[1] for p in old], [p[2] for p in old])
        for p in P:
            if p[0][:10] >= cut: miss.append(abs(dot(w, p[1]) - p[2])); base.append(p[2])
        out[i] = round(dot(fit([p[1] for p in P], [p[2] for p in P]), [x[s] for s in use]), 1)
    m = sum(miss) / len(miss); lim = max(8, .25 * sum(base) / len(base))
    if m > lim: return None, f'does not fit the newest days (average miss {m:.1f}, limit {lim:.1f})'
    row = lambda i, n: {"id": i, "en": n[i], "th": TH[i], "avg": out[i], "now": None, "a6": out[i]}
    return {"at": at[:16], "alt": 1, "tb": [row(i, TB) for i in TB], "am": [row(i, AM) for i in AM]}, f'{len(use)} stations, average miss {m:.1f} on the newest logged days'


def main():
    p = os.path.join(HERE, 'nb_alt.json')
    if os.path.exists(p): os.remove(p)
    if os.path.exists(os.path.join(HERE, 'nb.json')): return
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=7)
    j, why = make(now, live(now))
    if j: json.dump(j, open(p, 'w'), ensure_ascii=False)
    print('nb stand-in for', j['at'] + ':' if j else 'GISTDA not used:', why)


if __name__ == '__main__':
    try: main()
    except Exception as e: print('nb stand-in skipped:', type(e).__name__)
