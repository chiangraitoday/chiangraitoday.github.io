"""Silent trial of the smoke-season forecast (the owner's yes, 24 Dec 2026; GUIDE 84). Nothing here reaches the page and no message is sent.
Called at the end of nasa_log.py, so the workflow needs no change; a problem here never stops the build. Rules for judging it: future/smoke/PASS_2027.md in the lab.
Once a day, at the first build that holds the 09:00 report, it appends one line to ../data/smoke_log.jsonl: the 24-hour PM2.5 for the
three 24-hour windows from 09:00 to 09:00, from one fixed recipe (smoke_fit.json: the station's own past, the northern stations, yesterday's
and the last five days' fires by country, and the change in the weather forecast against the last 24 hours). Beside it: the page's own forecast
and the worldwide model for the same windows, and "same as the last 24 hours". The inputs are saved too, so a line can be checked later.
Weights may be refitted until 31 Jan 2027, then stay frozen. January is only a check that it runs."""
import csv, datetime as dt, io, json, math, os, ssl, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('SMOKE_OUT', os.path.join(HERE, '..', 'data', 'smoke_log.jsonl'))
D1 = dt.timedelta(1)
# northern stations by Air4Thai number (checked against its own list, 25 Dec 2026), nearest to the city station first, as in the test
NB = {'msa': '73t', 'cko': 'o68', 'pyo': '70t', 'hkn': '75t', 'cnx': '35t', 'smp': '36t', 'nan': '67t', 'bdg': '39t', 'lpn': '68t', 'mmo': '40t', 'lpg': '37t', 'spd': '38t', 'phr': '69t', 'mhs': '58t', 'utt': '92t', 'mst': '76t'}
V = ['precipitation', 'wind_speed_10m', 'wind_direction_10m', 'relative_humidity_2m', 'temperature_2m', 'pressure_msl', 'cloud_cover']
WX = 'https://api.open-meteo.com/v1/forecast?latitude=19.909&longitude=99.823&hourly=' + ','.join(V) + '&past_days=2&forecast_days=5&timezone=Asia%2FBangkok'
UA = {'User-Agent': 'ChiangRaiToday community page'}
lg = lambda v: math.log(max(v, 2))
mean = lambda z: sum(z) / len(z)


def weather():
    H = json.load(urllib.request.urlopen(urllib.request.Request(WX, headers=UA), timeout=60))['hourly']
    return {t: [H[v][i] for v in V] for i, t in enumerate(H['time'])}


def stations():
    """24-hour averages, as in the 09:00 reports: {id: PM2.5}."""
    ctx = ssl.create_default_context(); ctx.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN; ctx.load_verify_locations(os.path.join(HERE, 'le-chain.pem'))   # as obs_fetch.py
    q = urllib.request.Request('https://air4thai.pcd.go.th/forappV2/getAQI_JSON.php', headers=UA); o = {}; ids = {v: k for k, v in NB.items()}
    for s in json.load(urllib.request.urlopen(q, timeout=40, context=ctx))['stations']:
        k = ids.get(s.get('stationID'))
        try: v = float(s['AQILast']['PM25']['value'])
        except Exception: continue
        if k and v > 0: o[k] = v
    return o


def fires(d):
    """Fires by country on the five days before d (NOAA-20, the rules of fire_years.py): {country: [yesterday, day before, ...]}."""
    import fire_years as F
    if not F.K: raise ValueError('no NASA key')
    t = F.get(f'https://firms.modaps.eosdis.nasa.gov/api/area/csv/{F.K}/VIIRS_NOAA20_NRT/{F.BOX}/5/{d - 5 * D1}')
    if not t.startswith('latitude'): raise ValueError('NASA answer not readable')
    C = [{} for _ in range(5)]
    for r in csv.DictReader(io.StringIO(t)):
        i = (d - dt.date.fromisoformat(r['acq_date'])).days - 1
        if r.get('confidence') != 'l' and 0 <= i < 5: la, lo = float(r['latitude']), float(r['longitude']); C[i][(round(la / .01), round(lo / .01))] = (la, lo)
    o = {c: [0] * 5 for c in ('MM', 'LA', 'TH')}
    for i, cs in enumerate(C):
        for la, lo in cs.values():
            c = F.country(la, lo)
            if c in o: o[c][i] += 1
    return o


def win(G, a):
    """Weather of the 24 hours from a."""
    r, s, w, h, t, p, c = zip(*[G[(a + dt.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00')] for i in range(24)])
    if any(x is None for z in (r, s, w, h, t) for x in z): raise ValueError('weather hours missing')
    b = [math.radians(x) for x in w]; day = [x for i, x in enumerate(s) if 10 <= (i + 9) % 24 < 17]; ok = lambda z: [x for x in z if x is not None]
    return dict(rain=math.log1p(sum(r)), ws=mean(s), day=mean(day), u=-mean([x * math.sin(y) for x, y in zip(s, b)]), v=-mean([x * math.cos(y) for x, y in zip(s, b)]),
                rh=mean(h), t=mean(t), dtr=max(t) - min(t), p=mean(ok(p)), cl=mean(ok(c)) / 100)


def predict(d, last, a7, a30, before, N, N1, F, G, W):
    """The three windows. last, before: the station's 24-hour average at 09:00 today and yesterday; a7, a30: means of the daily ones; N, N1: the other stations today and yesterday."""
    if len(N) < 5: raise ValueError('too few stations')
    l = lg(last); near = [k for k in NB if k in N][:4]; dif = lambda ks: (lambda z: mean(z) if z else 0)([lg(N[k]) - lg(N1[k]) for k in ks if k in N1])
    f = dict(last=l, m7=lg(a7), m30=lg(a30), d1=l - lg(before), north=mean([lg(x) for x in N.values()]) - l, northd=dif(list(N)), near=mean([lg(N[k]) for k in near]) - l, neard=dif(near))
    for c in ('MM', 'LA', 'TH'): f['f' + c] = math.log1p(F[c][0]); f['g' + c] = math.log1p(mean(F[c]))
    a = dt.datetime.combine(d, dt.time(9)); w0 = win(G, a - D1); o = []
    for w in (1, 2, 3):
        x = win(G, a + (w - 1) * D1); g = {**f, **{'d_' + k: x[k] - w0[k] for k in x}}; Z = W['w'][str(w)]
        o.append(round(last * math.exp(sum((g[k] - m) / s * b for k, m, s, b in zip(W['k'], Z['m'], Z['s'], Z['b'])) + Z['b'][-1]), 1))
    return o


def run(now=None):
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).replace(tzinfo=None); d = now.date()
    if now.hour < 9: return
    L = [json.loads(x) for x in open(OUT).read().split('\n') if x.strip()] if os.path.exists(OUT) else []
    if L and L[-1]['d'] >= str(d): return
    s = open(os.environ.get('WEEK_PAGE', os.path.join(HERE, 'index.html')), encoding='utf-8').read()
    D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]; A, Y = D['aq'], D['year']; a = dt.datetime.combine(d, dt.time(9))
    if dt.datetime.fromisoformat(A['obsUntil']) < a - dt.timedelta(hours=1): return   # the hour that ends at 09:00 is not in yet
    if now > a + dt.timedelta(hours=6): return print('smoke_log: too late today, no line')
    P = dict(zip(A['time'], A['pm'])); M = dict(zip(D['mdl']['t'], D['mdl']['v']))
    def day(S, e, need=20):   # average of the 24 hours that end at e
        v = [x for h in range(1, 25) if (x := S.get((e - dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:00'))) is not None]; return mean(v) if len(v) >= need else None
    last, before = day(P, a), day(P, a - D1); d0 = dt.date.fromisoformat(Y['d0'])
    old = [Y['pm'][i] for k in range(2, 31) if 0 <= (i := (d - dt.timedelta(k) - d0).days) < len(Y['pm']) and Y['pm'][i] is not None]
    if last is None or before is None or len(old) < 12: return print('smoke_log: not enough station data')
    old7 = [Y['pm'][i] for k in range(2, 8) if 0 <= (i := (d - dt.timedelta(k) - d0).days) < len(Y['pm']) and Y['pm'][i] is not None]
    a7, a30 = (last + sum(old7)) / (1 + len(old7)), (last + sum(old)) / (1 + len(old)); N = stations(); N1 = L[-1]['nb'] if L and L[-1]['d'] == str(d - D1) else {}; F = fires(d)
    new = predict(d, last, a7, a30, before, N, N1, F, weather(), json.load(open(os.path.join(HERE, 'smoke_fit.json'))))
    r1 = lambda x: None if x is None else round(x, 1); ends = [a + k * D1 for k in (1, 2, 3)]
    row = {'d': str(d), 'at': now.isoformat(timespec='minutes'), 'obs': A['obsUntil'], 'same': r1(last), 'new': new, 'page': [r1(day(P, e, 24)) for e in ends], 'cams': [r1(day(M, e, 24)) for e in ends],
           'before': r1(before), 'a7': r1(a7), 'a30': r1(a30), 'fires': F, 'nb': N}
    with open(OUT, 'a') as o: o.write(json.dumps(row) + '\n')
    print('smoke_log:', d, new, 'page', row['page'], 'stations', len(N))


if __name__ == '__main__': run()
