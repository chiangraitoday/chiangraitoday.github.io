"""Fires by country, smoke season by smoke season (1 Jan to 15 May, as the season card), for the Seasons card's third tab.
One satellite for every year so the counts compare: Suomi-NPP (VIIRS), NASA's final data (VIIRS_SNPP_SP); for days
NASA has not yet finalised, its early data (VIIRS_SNPP_NRT). Area: the fire map's box (97.5-102 E, 18.5-21.5 N).
Same rules as the fire map: low confidence dropped, one fire per 1 km cell per day, country from geo.json.
Writes ../data/fire_years.json: {years: {"2019": {"TH": [135 daily counts], "MM": [...], "LA": [...], "CN": [...],
"src": ..., "empty": days with no fires at all}}}. Fills missing finished seasons, a few per run (NASA allows
5 days a call), then does nothing. Needs FIRMS_KEY. A problem here never stops the build.
22 Dec 2026: Suomi-NPP stopped on 2 Nov 2026, so the 2027 season would have no data. The same seasons are now also
counted from NOAA-20 (VIIRS_NOAA20_SP / _NRT, same rules) into ../data/fire_years_n20.json. Once every season is in,
the counts are compared with Suomi-NPP and the card switches to NOAA-20 for all years (a separate, reviewed step)."""
import csv, io, json, os, sys, time, urllib.request
from datetime import date, timedelta
from shapely.geometry import shape, Point
from shapely.prepared import prep
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SATS = {'snpp': ('../data/fire_years.json', 'VIIRS_SNPP', 'Suomi-NPP VIIRS', 2026),   # Suomi-NPP stopped 2 Nov 2026: no seasons after 2026
        'n20': ('../data/fire_years_n20.json', 'VIIRS_NOAA20', 'NOAA-20 VIIRS', 9999)}
BOX, FIRST, BUDGET = '97.5,18.5,102,21.5', 2019, 240
K = os.environ.get('FIRMS_KEY') or (open('firms.key').read().strip() if os.path.exists('firms.key') else '')
GEO = {k: prep(shape(v)) for k, v in json.load(open('geo.json')).items()}
T0 = time.time()


def get(u):
    for i in range(3):
        try:
            return urllib.request.urlopen(u, timeout=60).read().decode()
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    raise err


def avail(src):
    rows = list(csv.DictReader(io.StringIO(get(f'https://firms.modaps.eosdis.nasa.gov/api/data_availability/csv/{K}/{src}'))))
    r = next(x for x in rows if x['data_id'] == src)
    return date.fromisoformat(r['min_date']), date.fromisoformat(r['max_date'])


def country(lat, lon):
    p = Point(lon, lat)
    return next((k for k, g in GEO.items() if g.contains(p)), None)


def season(y, sp_max, pre):
    d0 = date(y, 1, 1); n = 135; days = [d0 + timedelta(i) for i in range(n)]
    cells = [dict() for _ in range(n)]; used = set()
    i = 0
    while i < n:
        src = pre + ('_SP' if days[i] <= sp_max else '_NRT')
        k = 1
        while k < 5 and i + k < n and ((pre + ('_SP' if days[i + k] <= sp_max else '_NRT')) == src): k += 1
        txt = get(f'https://firms.modaps.eosdis.nasa.gov/api/area/csv/{K}/{src}/{BOX}/{k}/{days[i].isoformat()}')
        if not txt.startswith('latitude'):
            raise RuntimeError(f'{src} {days[i]}: {txt[:80]!r}')
        used.add(src)
        for r in csv.DictReader(io.StringIO(txt)):
            if r.get('confidence') == 'l': continue
            j = (date.fromisoformat(r['acq_date']) - d0).days
            if not 0 <= j < n: continue
            lat, lon = float(r['latitude']), float(r['longitude'])
            cells[j][(round(lat / 0.01), round(lon / 0.01))] = (lat, lon)
        i += k
        if time.time() - T0 > BUDGET: raise TimeoutError('time budget')
    out = {c: [0] * n for c in ('TH', 'MM', 'LA', 'CN')}
    for j, cs in enumerate(cells):
        for lat, lon in cs.values():
            c = country(lat, lon)
            if c in out: out[c][j] += 1
    out['src'] = ' + '.join(sorted(used)); out['empty'] = sum(1 for cs in cells if not cs)
    return out


def main():
    if not K:
        print('fire years: no NASA key, skipped'); return
    for key, (OUT, pre, name, upto) in SATS.items():
        if time.time() - T0 > BUDGET - 60: break
        one(OUT, pre, name, upto)


def one(OUT, pre, name, upto):
    D = json.load(open(OUT)) if os.path.exists(OUT) else {}
    Y = D.setdefault('years', {})
    today = date.today(); last = min(upto, today.year - 1 if today < date(today.year, 5, 16) else today.year)
    miss = [y for y in range(FIRST, last + 1) if str(y) not in Y]
    early = [y for y in range(FIRST, last + 1) if str(y) in Y and 'NRT' in Y[str(y)].get('src', '')]
    if not miss and not early:
        print('fire years:', name, 'all seasons saved'); return
    sp_min, sp_max = avail(pre + '_SP')
    miss = [y for y in miss if date(y, 5, 15) >= sp_min]   # skip seasons from before this satellite's record
    want = miss + [y for y in early if sp_max >= date(y, 5, 15)]   # an early-data season is redone once NASA's final data covers it
    if not want:
        print('fire years:', name, 'waiting for NASA final data after', sp_max); return
    for y in want:
        if time.time() - T0 > BUDGET - 60: break
        try:
            s = season(y, sp_max, pre)
        except Exception as e:
            print('fire years:', name, y, 'stopped,', type(e).__name__, str(e)[:120]); break
        Y[str(y)] = s
        D.update({'box': BOX, 'sat': name, 'rule': 'low confidence dropped, one fire per 1 km cell per day', 'spMax': sp_max.isoformat()})
        json.dump(D, open(OUT, 'w'), separators=(',', ':'), sort_keys=True)
        print('fire years:', name, y, {c: sum(s[c]) for c in ('TH', 'MM', 'LA', 'CN')}, s['src'], 'empty days', s['empty'])


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('fire years: skipped,', type(e).__name__, str(e)[:150])
