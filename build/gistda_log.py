"""Logs the official Thai short-range forecast (GISTDA 'Check Foon', 1 to 3 hours ahead) next to ours, to score both
against the city station later (step 66, 20 Dec 2026). Nothing here reaches the page. Called at the end of nasa_log.py,
after build.py, so the workflow needs no change; a problem here never stops the build.
Source: https://pm25.gistda.or.th/rest/pred/getPm25byLocation (open data, listed on opendata.gistda.or.th) for the
city station's location. GISTDA labels its times 'Z' but they are Bangkok time (17:00 Bangkok comes back as 17:00Z).
Neither GISTDA nor Air4Thai publishes past forecasts, and Air4Thai publishes no forecast as data, so the comparison
starts from the first logged run. Appends to ../data/gistda_fc.csv: issued (GISTDA's latest hour), hour, gistda (its
forecast), ours (this page's forecast for the same hour at the same build), lead (hours). Keeps 150 days."""
import csv, json, os, urllib.request
from datetime import datetime, timedelta
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get('GISTDA_OUT', '../data/gistda_fc.csv')
URL = 'https://pm25.gistda.or.th/rest/pred/getPm25byLocation?lat=19.91&lng=99.83'


def main():
    d = json.load(urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'chiangraitoday.org community page'}), timeout=30))['data']
    issued = d['pm25'][1][:16]
    s = open('index.html', encoding='utf-8').read()
    D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    ours = dict(zip(D['aq']['time'], D['aq']['pm']))
    rows = list(csv.reader(open(OUT))) if os.path.exists(OUT) else []
    have = {(r[0], r[1]) for r in rows[1:]}
    t0 = datetime.fromisoformat(issued)
    new = []
    for v, t in d.get('graphPredictByHrs') or []:
        h = t[:16]
        if (issued, h) in have or v is None or not (0 <= v < 1000): continue
        o = ours.get(h)
        new.append([issued, h, round(v, 1), '' if o is None else round(o, 1), int((datetime.fromisoformat(h) - t0).total_seconds() // 3600)])
    if not new:
        print('gistda: nothing new'); return
    cut = (t0 - timedelta(days=150)).isoformat()[:16]
    body = [r for r in rows[1:] if r[0] >= cut] + new
    with open(OUT, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['issued', 'hour', 'gistda', 'ours', 'lead']); w.writerows(body)
    print('gistda: logged', len(new), 'hours from', issued)


def run():
    try: main()
    except Exception as e: print('gistda: skipped,', type(e).__name__, str(e)[:80])


if __name__ == '__main__':
    run()
