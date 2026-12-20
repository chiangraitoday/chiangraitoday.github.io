"""Logs SILAM's free air-quality forecast (Finnish Meteorological Institute, CC BY 4.0) for Chiang Rai, to test later
whether a third model helps our forecast (step 65, 20 Dec 2026). Nothing here reaches the page. Called at the end of
nasa_log.py, so the workflow needs no change; a problem here never stops the build.
Source: FMI's THREDDS server, point query (a few KB): daily mean and daily max PM2.5 for the grid square nearest the
city (20.0 N, 99.8 E; 0.2-degree grid), for each run's 5 days. A SILAM 'day' is a UTC day: 07:00 to 07:00 Bangkok.
Appends to ../data/silam.csv: run (run date, 00 UTC), day, mean, max (PM2.5, ug/m3). Keeps the latest 150 days of runs.
Test on two past smoke seasons (tests/silam_test.py, LOG 20 Dec 18:05): promising, so it is logged as issued."""
import csv, os, re, urllib.request
from datetime import date, timedelta
os.chdir(os.path.dirname(os.path.abspath(__file__)))
T = 'https://thredds.silam.fmi.fi/thredds'
OUT = os.environ.get('SILAM_OUT', '../data/silam.csv')
LAT, LON, KEEP = 19.91, 99.83, 150


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'chiangraitoday.org community page'}), timeout=40).read().decode()


def main():
    runs = sorted(set(re.findall(r'daily_silam_glob_v6_1_RUN_(\d{4}-\d\d-\d\d)T00:00:00Z', get(T + '/catalog/dailysilam_glob_v6_1/runs/catalog.xml'))))[-3:]
    rows = list(csv.reader(open(OUT))) if os.path.exists(OUT) else []
    have = {r[0] for r in rows[1:]}
    new = []
    for run in runs:
        if run in have: continue
        d0 = date.fromisoformat(run)
        u = (f'{T}/ncss/grid/dailysilam_glob_v6_1/runs/daily_silam_glob_v6_1_RUN_{run}T00:00:00Z?var=daymean_cnc_PM2_5&var=daymax_cnc_PM2_5'
             f'&latitude={LAT}&longitude={LON}&accept=csv&time_start={d0 - timedelta(days=1)}T00:00:00Z&time_end={d0 + timedelta(days=7)}T00:00:00Z')
        got = []
        for r in list(csv.reader(get(u).splitlines()))[1:]:
            if len(r) < 6 or 'NaN' in (r[4], r[5]): continue
            got.append([run, r[0][:10], round(float(r[4]) * 1e9, 1), round(float(r[5]) * 1e9, 1)])
        if len(got) >= 3: new += got
        else: print('silam: run', run, 'too few days, not saved')
    if not new:
        print('silam: nothing new'); return
    cut = (date.today() - timedelta(days=KEEP)).isoformat()
    body = sorted([r for r in rows[1:] if r[0] >= cut] + new)
    with open(OUT, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['run', 'day', 'mean', 'max']); w.writerows(body)
    print('silam: logged', len(new), 'days from runs', sorted({r[0] for r in new}))


def run():
    try:
        main()
    except Exception as e:
        print('silam: skipped,', type(e).__name__, str(e)[:80])


if __name__ == '__main__':
    run()
