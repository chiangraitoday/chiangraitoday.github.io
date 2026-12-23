"""Silent flood log for the Kok River in Chiang Rai city (GUIDE step 31, 23 Dec 2026). Nothing here reaches the page and no
message is sent. Called at the end of nasa_log.py, so the workflow needs no change; a problem here never stops the build.
Two rules, frozen in flood_fit.json (made by tests/flood/fit.py in the lab), are logged so they can be scored in the 2027 rains:
  hours  the city level 12 and 18 hours ahead, from the city gauge and the gauge upstream at Mae Ai, near Tha Ton (ThaiWater).
  days   the chance that the river passes 1 m below its bank within 1 to 5 days, from both gauges at 07:00 and the rain forecast
         over the upper Kok (4 points, ECMWF and GFS, forecasts at least a full day old, as in the test; Open-Meteo previous runs).
GloFAS, the European flood model, is logged beside them; in the test it added nothing.
Appends to ../data/flood_log.jsonl. k "d": once a day, the first build after 07:00. k "h": every build, at most one per hour, while
the city is within 2.5 m of its bank or the 18-hour rule says within 1 m. Levels are metres from the bank: minus is below, plus is
over. "Over the bank" is the gauge's own bank level, not a statement about flooded streets.
Replay: FLOOD_NOW=2024-09-09T08:00 FLOOD_OUT=/tmp/x.jsonl python3 flood_log.py (rain forecasts go back to 2024)."""
import json, math, os, urllib.request
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('FLOOD_OUT', os.path.join(HERE, '..', 'data', 'flood_log.jsonl'))
FIT = json.load(open(os.path.join(HERE, 'flood_fit.json')))
CITY, UP, H = 479230, 424, timedelta(hours=1)
G = 'https://api-v3.thaiwater.net/api/v1/thaiwater30/public/waterlevel_graph?station_type=tele_waterlevel&station_id={}&start_date={}&end_date={}'
PTS = 'latitude=20.5,20.3,20.7,20.2&longitude=99.25,99.35,99.2,99.15'


def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'chiangraitoday.org community page'}), timeout=60))


def gauge(sid, now, bank):
    """Hourly medians in metres from the bank, up to now. An hour more than 0.7 m from both its neighbours is dropped as a glitch."""
    r = {}
    for x in get(G.format(sid, (now - timedelta(days=2)).date(), now.date()))['data']['graph_data']:
        if x.get('value') is not None and datetime.fromisoformat(x['datetime']) <= now: r.setdefault(datetime.fromisoformat(x['datetime'][:13] + ':00'), []).append(float(x['value']))
    m = {t: sorted(v)[len(v) // 2] - bank for t, v in r.items()}
    return {t: v for t, v in m.items() if not (t - H in m and t + H in m and min(abs(v - m[t - H]), abs(v - m[t + H])) > .7)}


def hours(C, U, t):
    v = [C.get(t), C.get(t - 6 * H), U.get(t), U.get(t - 3 * H), U.get(t - 6 * H), U.get(t - 12 * H)]
    if None in v: return None
    c, c6, u, u3, u6, u12 = v
    x = [1, c, c - c6, u, u - u3, u - u6, u - u12]
    return {k: round(sum(a * b for a, b in zip(w, x)), 2) for k, w in FIT['hours'].items()}


def rain(day):
    """R[valid day][lead] in mm: mean of the four points and of the two models, by how many days old the forecast is."""
    R = {}
    for m in ('ecmwf_ifs025', 'gfs_seamless'):
        J = get(f"https://previous-runs-api.open-meteo.com/v1/forecast?{PTS}&hourly={','.join(f'precipitation_previous_day{k}' for k in range(1, 6))}"
                f"&start_date={day - timedelta(days=3)}&end_date={day + timedelta(days=4)}&models={m}&timezone=Asia%2FBangkok")
        for p in J:
            for k in range(1, 6):
                n = 0
                for t, x in zip(p['hourly']['time'], p['hourly'][f'precipitation_previous_day{k}']):
                    if x is None: continue
                    n += 1; R.setdefault(t[:10], {}).setdefault(k, 0); R[t[:10]][k] += x / len(J) / 2
                if not n: raise ValueError(f'no rain from {m}, {k} days old')
    return R


def days(C, U, day):
    t = datetime.combine(day, datetime.min.time()) + 7 * H
    c, u, u24 = C.get(t), U.get(t), U.get(t - 24 * H)
    if None in (c, u): return None
    R = rain(day); f = lambda k: R[(day + timedelta(days=k)).isoformat()]
    past = sum(f(-k)[1] for k in (1, 2, 3)); nxt = [f(k)[k + 1] for k in range(5)]; p = {}
    for n in range(1, 6):
        q = FIT['days'][str(n)]; x = [1, c, u, u - (u24 if u24 is not None else u), past, sum(nxt[:n]), max(nxt[:n])]
        p[n] = round(1 / (1 + math.exp(-sum(w * (a - m) / s for w, a, m, s in zip(q['w'], x, q['mu'], q['sd'])))), 3)
    return {'c': round(c, 2), 'u': round(u, 2), 'past3': round(past, 1), 'rain': [round(v, 1) for v in nxt], 'p': [p[n] for n in p],
            'say': [n for n in p if c < FIT['line'] and p[n] >= FIT['days'][str(n)]['say']]}


def main():
    now = datetime.fromisoformat(os.environ['FLOOD_NOW']) if os.environ.get('FLOOD_NOW') else datetime.now(timezone(timedelta(hours=7))).replace(tzinfo=None)
    rows = [json.loads(x) for x in open(OUT)] if os.path.exists(OUT) else []
    C, U = gauge(CITY, now, FIT['bank']), gauge(UP, now, FIT['bankUp'])
    t = max((x for x in C if x in U), default=None); new = []
    if t is None or now - t > 4 * H: print('flood: a gauge is late, nothing logged'); return
    h = hours(C, U, t); at = t.isoformat()[:16]
    if h and (C[t] >= -2.5 or h['18'] >= FIT['line']) and not any(r['k'] == 'h' and r['t'] == at for r in rows[-60:]):
        new.append({'k': 'h', 't': at, 'c': round(C[t], 2), 'u': round(U[t], 2), 'f12': h['12'], 'f18': h['18']})
    d = now.date().isoformat()
    if now.hour >= 7 and not any(r['k'] == 'd' and r['t'] == d for r in rows[-60:]):
        r = days(C, U, now.date())
        if r:
            r = {'k': 'd', 't': d, 'at': now.isoformat()[:16], **r, 'f18': h and h['18']}
            if not os.environ.get('FLOOD_NOW'):
                try: r['glofas'] = [round(x) for x in get('https://flood-api.open-meteo.com/v1/flood?latitude=19.93&longitude=99.83&daily=river_discharge&forecast_days=8')['daily']['river_discharge']]
                except Exception as e: print('flood: no GloFAS today,', type(e).__name__)
            new.append(r)
    if new:
        with open(OUT, 'a') as f:
            for r in new: f.write(json.dumps(r, separators=(',', ':')) + '\n')
    print('flood: city', round(C[t], 2), 'Mae Ai', round(U[t], 2), 'at', at, h, '| logged', [r['k'] for r in new])


def run():
    try: main()
    except Exception as e: print('flood: skipped,', type(e).__name__, e)


if __name__ == '__main__': run()
