"""Silent trial, days 5 and 6 of the air forecast (the owner's yes, 24 Dec 2026; GUIDE step 77). Nothing here reaches the page and no message is
sent. Called at the end of nasa_log.py, so the workflow needs no change; a problem here never stops the build.
Once a day, the first build after 07:00, it appends one line to ../data/week_log.jsonl: the forecast day average (PM2.5) for each of the
next six days, from the recipe in week_fit.json (frozen 24 Dec 2026; tests/lead47_us.py and tests/lead47_autumn.py in the lab): the station's last 24 hours, last 7 days,
last 30 days, and the weather forecast (rain, wind, humidity, heat). Beside it, the page's own day average as far as it reaches (all 24 hours), and "same as today".
From 24 Dec 2026 also Mae Sai ("ms"): the official station 73t, own weights in week_fit_ms.json, with the usual level for the date in place of the last 30 days
(tests/maesai_fit.py). If its station feed fails, the line is saved without it. The mixed city forecast, sqrt(page x new), is scored from the same line (GUIDE 78).
Score it with tests/week_score.py in the lab. Review: 15 Jan 2027. Replay: WEEK_OUT=/tmp/x.jsonl WEEK_PAGE=index.html python3 week_log.py"""
import datetime as dt, json, math, os, ssl, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('WEEK_OUT', os.path.join(HERE, '..', 'data', 'week_log.jsonl'))
V = ('precipitation', 'wind_speed_10m', 'relative_humidity_2m', 'temperature_2m')
S73 = 'https://air4thai.pcd.go.th/webV2/history/api/data.php?stationID=73t&param=PM25&type=hr&stime=00&etime=23&sdate=%s&edate=%s'
URL = 'https://api.open-meteo.com/v1/forecast?latitude=19.91&longitude=99.83&hourly=' + ','.join(V) + '&past_days=7&forecast_days=8&timezone=Asia%2FBangkok'


def recipe(k, d, base, g, w):
    """Day average for the k-th day (2 is tomorrow) from three levels of the station, the weather forecast g and the weights w."""
    r = [g(V[0], d + dt.timedelta(i)) for i in range(k)]; f = [math.log(x) for x in base] + [1, math.log1p(sum(r)), float(max(r[-2:]) >= 2)]
    for v in V[1:]:
        y = sum(g(v, d - dt.timedelta(i)) for i in range(1, 7)) / 6; x = g(v, d + dt.timedelta(k - 1)); f += [(x - y) / 10, x / 10]
    return round(math.exp(sum(a * b for a, b in zip(f, w))), 1)


def maesai(d, now, g):
    ctx = ssl.create_default_context(); ctx.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN; ctx.load_verify_locations(os.path.join(HERE, 'le-chain.pem'))   # as obs_fetch.py
    q = urllib.request.Request(S73 % (d - dt.timedelta(8), d), headers={'User-Agent': 'ChiangRaiToday community page'})
    P = {dt.datetime.fromisoformat(x['DATETIMEDATA']): x['PM25'] for x in json.load(urllib.request.urlopen(q, timeout=60, context=ctx))['stations'][0]['data'] if x.get('PM25') is not None and 0 <= x['PM25'] < 1000}
    h1 = max(P)
    if now.replace(tzinfo=None) - h1 > dt.timedelta(hours=6): raise ValueError('station too old')
    ob = [P[t] for i in range(24) if (t := h1 - dt.timedelta(hours=i)) in P]; days = []
    for i in range(2, 8):
        v = [P[t] for h in range(24) if (t := dt.datetime.combine(d - dt.timedelta(i), dt.time(h))) in P]
        if len(v) >= 18: days.append(sum(v) / len(v))
    if len(ob) < 20 or len(days) < 4: raise ValueError('not enough readings')
    F = json.load(open(os.path.join(HERE, 'week_fit_ms.json'))); last = max(sum(ob) / len(ob), 1); a7 = (last + sum(days)) / (len(days) + 1); new = {}
    for k in range(2, 8):
        T = d + dt.timedelta(k); new[str(d + dt.timedelta(k - 1))] = recipe(k, d, (last, a7, F['usual'][f'{T.month:02d}-{min(T.day, 28):02d}']), g, F['w'][str(k)])
    return {'obs': h1.isoformat(timespec='minutes'), 'same': round(last, 1), 'a7': round(a7, 1), 'new': new}


def run():
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))); d = now.date()
    if now.hour < 7: return
    if os.path.exists(OUT):
        L = open(OUT).read().strip().splitlines()
        if L and json.loads(L[-1])['d'] >= str(d): return
    s = open(os.environ.get('WEEK_PAGE', os.path.join(HERE, 'index.html')), encoding='utf-8').read()
    D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]; A, Y = D['aq'], D['year']
    P = dict(zip(A['time'], A['pm'])); h1 = dt.datetime.fromisoformat(A['obsUntil'])
    if now.replace(tzinfo=None) - h1 > dt.timedelta(hours=6): return print('week_log: station too old')
    ob = [P.get((h1 - dt.timedelta(hours=k)).strftime('%Y-%m-%dT%H:00')) for k in range(24)]; ob = [v for v in ob if v is not None]
    d0 = dt.date.fromisoformat(Y['d0']); past = [Y['pm'][i] if 0 <= (i := (d - dt.timedelta(k) - d0).days) < len(Y['pm']) else None for k in range(2, 31)]   # from the day before yesterday: the last 24 hours already hold yesterday, as in the test
    w, m = [v for v in past[:6] if v is not None], [v for v in past if v is not None]
    if len(ob) < 20 or len(w) < 4 or len(m) < 15: return print('week_log: not enough station data')
    last = sum(ob) / len(ob); a7 = (last + sum(w)) / (len(w) + 1); a30 = (last + sum(m)) / (len(m) + 1)
    H = json.load(urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'chiangraitoday.org community page'}), timeout=60))['hourly']
    G = {}
    for i, t in enumerate(H['time']):
        for v in V:
            if H[v][i] is not None: G.setdefault((v, t[:10]), []).append(H[v][i])
    def g(v, day):
        x = G[v, str(day)]
        if len(x) < 20: raise ValueError(f'{v} {day}: {len(x)} hours')
        return sum(x) if v == V[0] else max(x) if v == V[3] else sum(x) / len(x)
    W = json.load(open(os.path.join(HERE, 'week_fit.json')))['w']; new, page = {}, {}
    for k in range(2, 8):   # k = 2 is tomorrow, 6 is five days from today, 7 is six
        T = d + dt.timedelta(k - 1); new[str(T)] = recipe(k, d, (last, a7, a30), g, W[str(k)])
        hv = [P[t] for h in range(24) if P.get(t := f'{T}T{h:02d}:00') is not None]
        if len(hv) == 24: page[str(T)] = round(sum(hv) / 24, 1)
    try: ms = maesai(d, now, g)
    except Exception as e: ms = None; print('week_log: Mae Sai skipped,', type(e).__name__, str(e)[:60])
    with open(OUT, 'a') as o: o.write(json.dumps({'d': str(d), 'at': now.isoformat(timespec='minutes'), 'obs': A['obsUntil'], 'same': round(last, 1), 'a7': round(a7, 1), 'a30': round(a30, 1), 'new': new, 'page': page, **({'ms': ms} if ms else {})}) + '\n')
    print('week_log:', d, new, '| Mae Sai', ms and ms['new'])


if __name__ == '__main__': run()
