"""Hour-by-hour check of the forecast, and a log of spikes. Appends to ../data/hours.csv. Nothing here reaches the page.
Each build compares the last published page (live.html) with the new one (index.html). An hour that the old page
held as forecast and the new page holds as measured gets one row: what we forecast, what was measured, and the
conditions at that hour, so spikes can be explained and, over a season, turned into forecast rules.
  lead      hours between the old page's last measured hour and that hour (how far ahead of the data it was)
  spike     1 when the measured colour is worse than the forecast colour, or measured is 15 or more above it
  ws, wd    model wind at that hour, km/h and the direction it blows from
  blh       model mixing height at that hour, m: the evening 'lid' (added 16 Dec 2026)
  cc        model cloud cover, %
  inv       model temperature at 850 hPa minus at 2 m, degrees C: higher means a stronger lid
  fires_up  fires in the last 24 h within 150 km, inside 45 degrees either side of where the wind comes from
  fires_50  fires in the last 24 h within 50 km, any direction
  sens_up   DustBoy sensors that rose 10 or more over the 3 hours before; sens_n sensors with both readings
            (many up together: weather or regional smoke; city alone: something local)
Prints a short hourly score. A problem here never stops the build."""
import csv, json, math, os, sys
from datetime import datetime, timedelta
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get('HOURS_OUT', '../data/hours.csv')
DB = os.environ.get('DB_LOG', '../data/dustboy.csv')
HEAD = ['hour', 'forecast', 'measured', 'lead', 'spike', 'ws', 'wd', 'fires_up', 'fires_50', 'sens_up', 'sens_n', 'blh', 'cc', 'inv']
PX_KM = 1.5            # the fire map: 225 px = 150 km


def lvl(v):
    return 0 if v <= 15 else 1 if v <= 25 else 2 if v <= 37.5 else 3 if v <= 75 else 4


def page(path):
    s = open(path, encoding='utf-8').read()
    return json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]


def sensors(hour):
    """(rose 10+ over 3 hours, sensors with both readings) for DustBoy, from our own log."""
    if not os.path.exists(DB):
        return '', ''
    h0 = (datetime.fromisoformat(hour) - timedelta(hours=3)).isoformat()[:16]
    now, before = {}, {}
    for r in csv.DictReader(open(DB)):
        if r['src'] != 'db' or not r['pm']:
            continue
        if r['hour'] == hour: now[r['id']] = float(r['pm'])
        elif r['hour'] == h0: before[r['id']] = float(r['pm'])
    both = [k for k in now if k in before]
    if not both:
        return '', ''
    return sum(1 for k in both if now[k] - before[k] >= 10), len(both)


def fires(D, wd):
    f, cities = D.get('fire') or {}, (D.get('map') or {}).get('cities') or []
    if not f.get('pts') or not cities:
        return '', ''
    cx, cy = cities[0][0], cities[0][1]
    up = n50 = 0
    for p in f['pts']:
        km = math.hypot(p[0] - cx, p[1] - cy) / PX_KM
        if km <= 50: n50 += 1
        if wd is not None and km <= 150:
            brg = math.degrees(math.atan2(p[0] - cx, -(p[1] - cy))) % 360      # from the city to the fire
            if abs((brg - wd + 180) % 360 - 180) <= 45: up += 1
    return up, n50


def score(rows):
    if not rows:
        return 'hourly score: no hours yet'
    def part(rs):
        hit = sum(1 for r in rs if lvl(float(r['forecast'])) == lvl(float(r['measured'])))
        mae = sum(abs(float(r['forecast']) - float(r['measured'])) for r in rs) / len(rs)
        return f'{hit}/{len(rs)} colour right ({round(100 * hit / len(rs))}%), {mae:.1f} off on average'
    ev = [r for r in rows if 17 <= int(r['hour'][11:13]) <= 22]
    sp = sum(1 for r in rows if r['spike'] == '1')
    return f'hourly score: all hours {part(rows)}; evenings 17-22 ' + (part(ev) if ev else 'none yet') + f'; spikes {sp}'


def main():
    if not (os.path.exists('live.html') and os.path.exists('index.html')):
        print('hours: no earlier page, nothing to compare'); return
    old, new = page('live.html'), page('index.html')
    oa, na = old.get('aq') or {}, new.get('aq') or {}
    o_obs, n_obs = oa.get('obsUntil') or '', na.get('obsUntil') or ''
    if not n_obs:
        print('hours: no measured hours in the new page'); return
    ot = {t: v for t, v in zip(oa.get('time', []), oa.get('pm', []))}
    nt = {t: v for t, v in zip(na.get('time', []), na.get('pm', []))}
    have = set()
    rows = []
    if os.path.exists(OUT):
        rows = list(csv.DictReader(open(OUT)))
        have = {r['hour'] for r in rows}
    wx = new.get('wx') or {}
    wi = {t: i for i, t in enumerate(wx.get('time', []))}
    add = []
    for h in sorted(nt):
        if not (o_obs < h <= n_obs) or h in have or h not in ot or ot[h] is None or nt[h] is None:
            continue
        f, m = float(ot[h]), float(nt[h])
        lead = round((datetime.fromisoformat(h) - datetime.fromisoformat(o_obs)).total_seconds() / 3600) if o_obs else ''
        i = wi.get(h)
        ws = wx['ws'][i] if i is not None else None
        wd = wx['wd'][i] if i is not None else None
        g = lambda key: (wx.get(key) or [None] * (i + 1))[i] if i is not None and i < len(wx.get(key) or []) else None
        blh, cc, t850, t2 = g('blh'), g('cc'), g('t850'), g('temp')
        inv = round(t850 - t2, 1) if t850 is not None and t2 is not None else None
        up, n50 = fires(new, wd)
        su, sn = sensors(h)
        spike = 1 if lvl(m) > lvl(f) or m - f >= 15 else 0
        add.append({'hour': h, 'forecast': round(f, 1), 'measured': round(m, 1), 'lead': lead, 'spike': spike,
                    'ws': '' if ws is None else ws, 'wd': '' if wd is None else wd,
                    'fires_up': up, 'fires_50': n50, 'sens_up': su, 'sens_n': sn,
                    'blh': '' if blh is None else blh, 'cc': '' if cc is None else cc, 'inv': '' if inv is None else inv})
    if rows and list(rows[0].keys()) != HEAD:          # older file: rewrite once with the new columns (blank for old rows)
        with open(OUT, 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=HEAD, restval='', extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    if add:
        new_file = not os.path.exists(OUT)
        with open(OUT, 'a', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=HEAD)
            if new_file: w.writeheader()
            w.writerows(add)
        rows += [{k: str(v) for k, v in r.items()} for r in add]
    print(f'hours: {len(add)} new', ', '.join(f"{r['hour'][11:16]} f{r['forecast']} m{r['measured']}{' SPIKE' if r['spike'] else ''}" for r in add))
    print(score(rows))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('hours: skipped,', type(e).__name__, str(e)[:80])
    sys.exit(0)
