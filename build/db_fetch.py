"""Quiet log of the DustBoy community sensors in Chiang Rai province (Chiang Mai University, CCDC). Appends to ../data/dustboy.csv. Nothing here reaches the page.
Why: to see how these low-cost sensors compare with the official stations before any of them is shown as a measurement.
Since 22 Dec 2026 one province call returns every sensor online (37 that day; province set at open-api.cmuccdc.org/setting#province). The first ten keep src "db"; the others are "db2",
so counts built on the ten (hours_log.py, spikes.py) mean the same as before. The account allows ten calls an hour: the call stops once the hour is logged, and the old ten-sensor call is
tried only from minute 30, if the province call gave none of the ten.
Beside each sensor reading it notes GISTDA's estimate for the same district at that moment (from nb.json), because GISTDA keeps only 24 hours of history.
Official station hours are not logged: Air4Thai's history feed still has them later.
Only ids and numbers are kept. The reply also carries sensor names; they are not written anywhere.
The key comes from DUSTBOY_KEY or dustboy.key (git ignores *.key). A problem here never stops the build, and never prints the word the workflow treats as a stop."""
import csv, json, os, sys, datetime, urllib.request
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get('DB_OUT', '../data/dustboy.csv')
HEAD = ['hour', 'src', 'id', 'pm', 'avg24', 'avg6']
# sensor id -> the GISTDA areas to note beside it (district code; for the city sensor also the two town-centre subdistricts)
NEAR = {'2138': [5701, 570101, 570102], '3331': [5702], '3323': [5716], '3320': [5707], '85': [5709], '3304': [5708], '3305': [5703], '4437': [5705], '4042': [5710], '5402': [5704]}
def num(v):
    try:
        v = float(v)
        return v if 0 <= v < 1000 else None
    except (TypeError, ValueError): return None
def fmt(v): return '' if v is None else ('%g' % round(v, 1))
def sensor_rows(reply):
    """Rows from the DustBoy reply: one per sensor with a usable hour and PM2.5: "db" for the first ten, "db2" for the rest."""
    out = []
    for s in reply if isinstance(reply, list) else []:
        sid, t, pm = str(s.get('id')), str(s.get('log_datetime') or ''), num(s.get('pm25'))
        if not sid.isdigit() or pm is None: continue
        try: h = datetime.datetime.fromisoformat(t.replace(' ', 'T')).strftime('%Y-%m-%dT%H:00')
        except ValueError: continue
        out.append([h, 'db' if sid in NEAR else 'db2', sid, fmt(pm), fmt(num(s.get('daily_pm25'))), ''])
    return out
def gistda_rows(nb):
    """Rows from nb.json for the areas beside our sensors."""
    want = {a for v in NEAR.values() for a in v}; out = []
    try: h = datetime.datetime.fromisoformat(nb['at']).strftime('%Y-%m-%dT%H:00')
    except (KeyError, TypeError, ValueError): return out
    for r in (nb.get('am') or []) + (nb.get('tb') or []):
        if r.get('id') in want: out.append([h, 'gis', str(r['id']), fmt(num(r.get('now'))), fmt(num(r.get('avg'))), fmt(num(r.get('a6')))])
    return out
def main():
    have, last_db = set(), ''
    if os.path.exists(OUT):
        for r in csv.reader(open(OUT, newline='')):
            if len(r) >= 3 and r[0] != 'hour':
                have.add(tuple(r[:3]))
                if r[1] == 'db': last_db = max(last_db, r[0])
    now = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)).strftime('%Y-%m-%dT%H:00')
    new = []
    if last_db >= now: print('dustboy: this hour is already logged, no call made')
    else:
        key = (os.environ.get('DUSTBOY_KEY') or (open('dustboy.key').read() if os.path.exists('dustboy.key') else '')).strip()
        if not key: print('dustboy: no key here, sensors not logged')
        else:
            def call(path):
                req = urllib.request.Request('https://open-api.cmuccdc.org/api/dustboy/' + path, headers={'Authorization': 'Bearer ' + key, 'User-Agent': 'chiangraitoday.org community page'})
                try: return sensor_rows(json.load(urllib.request.urlopen(req, timeout=40)))
                except Exception as e: print('dustboy: no answer from %s this time (%s)' % (path, type(e).__name__)); return []
            got = call('province')
            if not any(r[1] == 'db' for r in got) and datetime.datetime.now().minute >= 30: got += call('station')
            new += got
    try: new += gistda_rows(json.load(open('nb.json')))
    except Exception: pass
    new = [r for r in new if tuple(r[:3]) not in have]
    if new:
        fresh = not os.path.exists(OUT)
        os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
        with open(OUT, 'a', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            if fresh: w.writerow(HEAD)
            w.writerows(sorted(new))
    print('dustboy log: %d of our ten, %d other sensors and %d estimate rows added' % tuple(sum(r[1] == k for r in new) for k in ('db', 'db2', 'gis')))
if __name__ == '__main__':
    try: main()
    except Exception as e: print('dustboy log skipped (%s)' % type(e).__name__); sys.exit(0)
