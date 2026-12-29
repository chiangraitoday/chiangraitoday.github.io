"""Logs NASA's free air-quality forecast (GEOS-CF) for Chiang Rai, to test later whether it helps our forecast.
Nothing here reaches the page. Runs after build.py; a problem here never stops the build.
Source: NASA's public copy of the latest 5-day run (no key, no sign-up):
  https://smce-geos-cf-public.s3.amazonaws.com/geos-cf-v2-fcst-latest.zarr
Reads one small piece (about 0.5 MB) holding all 120 hours for the grid square nearest the city
(20.00 N, 99.75 E; the grid is 0.25 degrees). Only when NASA has posted a new run; otherwise one tiny check.
Appends to ../data/nasa_cf.csv: run (first hour of the run, Bangkok), t (hour, Bangkok), pm (PM2.5, ug/m3, at 35% humidity).
Keeps the latest 150 days of runs."""
import csv, json, os, urllib.request
from datetime import datetime, timedelta
# numpy and numcodecs are loaded inside main() (29 Dec 2026, review): this file also starts the other quiet logs below, and an install
# of numcodecs that failed must cost only the NASA log, not the rain gauges and station hours, which cannot be fetched again later.
os.chdir(os.path.dirname(os.path.abspath(__file__)))
B = 'https://smce-geos-cf-public.s3.amazonaws.com/geos-cf-v2-fcst-latest.zarr'
OUT = os.environ.get('NASA_OUT', '../data/nasa_cf.csv')
LAT, LON, KEEP = 19.91, 99.83, 150
np = BL = None


def get(p):
    return urllib.request.urlopen(f'{B}/{p}', timeout=60).read()


def arr(p, dt):
    return np.frombuffer(BL.decode(get(p)), dt)


def main():
    global np, BL
    import numpy, numcodecs
    np, BL = numpy, numcodecs.Blosc()
    a = json.loads(get('time/.zattrs'))
    u = a['units']  # "hours since 2026-12-14 09:30:00"
    start = datetime.fromisoformat(u.split('since ')[1]) + timedelta(hours=7)
    run = start.isoformat()[:16]
    rows = list(csv.reader(open(OUT))) if os.path.exists(OUT) else []
    if rows and any(r[0] == run for r in rows[1:]):
        print('nasa: run', run, 'already logged'); return
    lat, lon = arr('lat/0', '<f8'), arr('lon/0', '<f8')
    i, j = int(np.abs(lat - LAT).argmin()), int(np.abs(lon - LON).argmin())
    t = arr('time/0', '<i8')
    z = json.loads(get('pm25_rh35/.zarray'))
    ct, _, cy, cx = z['chunks']
    v = arr(f'pm25_rh35/0.0.{i // cy}.{j // cx}', '<f4').reshape(ct, 1, cy, cx)[:, 0, i % cy, j % cx]
    new = [[run, (start + timedelta(hours=int(h))).isoformat()[:16], round(float(x), 1)]
           for h, x in zip(t, v) if x < 1e10]
    if len(new) < 24:
        print('nasa: too few hours, not saved'); return
    cut = (start - timedelta(days=KEEP)).isoformat()[:16]
    body = [r for r in rows[1:] if r[0] >= cut] + new
    with open(OUT, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['run', 't', 'pm']); w.writerows(body)
    print(f'nasa: logged run {run}, {len(new)} hours, grid {lat[i]:.2f}N {lon[j]:.2f}E')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('nasa: skipped,', type(e).__name__, e)
    try:   # SILAM (third model, step 65, 20 Dec 2026): logged here so the workflow needs no change
        import silam_log; silam_log.run()
    except Exception as e:
        print('silam: skipped,', type(e).__name__)
    try:   # GISTDA's official 1-to-3-hour forecast next to ours (step 66, 20 Dec 2026)
        import gistda_log; gistda_log.run()
    except Exception as e:
        print('gistda: skipped,', type(e).__name__)
    try:   # Kok River flood rules, silent (step 31, 23 Dec 2026)
        import flood_log; flood_log.run()
    except Exception as e:
        print('flood: skipped,', type(e).__name__)
    try:   # Air forecast days 5 and 6, silent trial (step 77, 24 Dec 2026)
        import week_log; week_log.run()
    except Exception as e:
        print('week_log: skipped,', type(e).__name__)
    try:   # Smoke-season forecast, silent trial (step 84, 25 Dec 2026)
        import smoke_log; smoke_log.run()
    except Exception as e:
        print('smoke_log: skipped,', type(e).__name__)
    try:   # Data that cannot be downloaded again later: station hours, area estimates, old log rows, tap figure (data audit, 27 Dec 2026)
        import keep_log; keep_log.run()
    except Exception as e:
        print('keep_log: skipped,', type(e).__name__)
