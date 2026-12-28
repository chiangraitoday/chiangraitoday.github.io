"""The airport's own hourly weather report (METAR) for Chiang Rai airport, code VTCT. Writes metar.json.
Source: the US Aviation Weather Center, no key. It gives what an instrument measured in the last hour: how far one can see,
temperature, wind, cloud cover and a short weather code. The page uses it for the "Right now" lines and for the front screen's picture. If the call fails, or the newest
report is over three hours old, no file is written and the page falls back to the forecast model."""
import json, os, re, sys, subprocess, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def parse(raw):
    """Pull the few things the page shows out of one raw report. Kept separate so it can be tested."""
    t = re.split(r' (?:RMK|TEMPO|BECMG)\b', raw)[0].split()      # what was observed only: the trend lines after TEMPO or BECMG are a forecast (28 Dec 2026)
    vis = 10000 if 'CAVOK' in t else next((int(x) for x in t if re.fullmatch(r'\d{4}', x)), None)      # metres; 9999 means 10 km or more
    if vis == 9999: vis = 10000
    w = next((re.fullmatch(r'(\d{3}|VRB)(\d{2,3})(G\d{2,3})?KT', x) for x in t if re.fullmatch(r'(\d{3}|VRB)(\d{2,3})(G\d{2,3})?KT', x)), None)
    td = next((re.fullmatch(r'(M?\d{2})/(M?\d{2})', x) for x in t if re.fullmatch(r'(M?\d{2})/(M?\d{2})', x)), None)
    num = lambda s: -int(s[1:]) if s.startswith('M') else int(s)
    wx = [x for x in t if re.fullmatch(r'(\+|-|VC)?(MI|PR|BC|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|GR|GS|BR|FG|FU|HZ|DU|SA|VA|SQ|TS)+', x)]
    j = ' '.join(wx)
    kind = 'storm' if 'TS' in j else 'rain' if re.search(r'RA|DZ|SH', j) else 'smoke' if 'FU' in j else 'haze' if re.search(r'HZ|DU|SA', j) else 'fog' if 'FG' in j else 'mist' if 'BR' in j else None
    # For the front screen's picture (28 Dec 2026). cov: how much of the sky is covered, 0 clear to 4 overcast, from the cloud groups
    # (FEW, SCT, BKN, OVC; VV means the sky cannot be seen, as in fog). pic: what to draw, from weather at the airfield itself, so
    # words that begin VC (in the vicinity) are left out: storm = thunder with rain, thunder = thunder without rain, rain, fog,
    # mist (also fog in patches: BCFG, MIFG, PRFG), or nothing.
    cov = max([{'FEW': 1, 'SCT': 2, 'BKN': 3, 'OVC': 4}[x[:3]] for x in t if re.fullmatch(r'(FEW|SCT|BKN|OVC)(\d{3}|///)(CB|TCU|///)?', x)] + [4 for x in t if re.fullmatch(r'VV(\d{3}|///)', x)] or [0])
    here = [x.lstrip('+-') for x in wx if not x.lstrip('+-').startswith('VC')]
    wet, thunder = any(re.search(r'RA|DZ|SH', x) for x in here), any('TS' in x for x in here)
    pic = ('storm' if wet else 'thunder') if thunder else 'rain' if wet else 'fog' if any(re.fullmatch(r'(FZ)?FG', x) for x in here) else 'mist' if any(re.search(r'FG|BR', x) for x in here) else None
    return {"vis": vis, "wind": round(int(w.group(2)) * 1.852) if w else None, "temp": num(td.group(1)) if td else None, "dew": num(td.group(2)) if td else None, "wx": kind, "cov": cov, "pic": pic,
            # for the windsock: where the wind comes from in degrees (none when calm or changing, VRB) and the gust in km/h when one is reported
            "wdir": int(w.group(1)) if w and w.group(1) != 'VRB' and int(w.group(2)) > 0 else None, "gust": round(int(w.group(3)[1:]) * 1.852) if w and w.group(3) else None}
if __name__ == '__main__':
    try:
        r = json.loads(subprocess.run(['curl', '-fsS', '-m', '30', 'https://aviationweather.gov/api/data/metar?ids=VTCT&format=json&hours=4'], capture_output=True, check=True).stdout)
        r = sorted((x for x in r if x.get('rawOb') and x.get('reportTime')), key=lambda x: x['reportTime'])[-1]
        at = datetime.datetime.fromisoformat(r['reportTime'].replace('Z', '+00:00')); age = (datetime.datetime.now(datetime.timezone.utc) - at).total_seconds() / 3600
        out = dict(parse(r['rawOb']), at=at.isoformat(timespec='minutes'), raw=r['rawOb'])
        if age > 3 or out['vis'] is None or out['temp'] is None: raise ValueError('old or incomplete')
        json.dump(out, open('metar.json', 'w')); print('airport report', out['at'], out['vis'], 'm', out['wx'] or 'no weather code')
    except Exception as e:
        if os.path.exists('metar.json'): os.remove('metar.json')
        print('airport report not available:', type(e).__name__); sys.exit(0)
