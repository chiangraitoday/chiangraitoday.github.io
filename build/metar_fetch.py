"""The airport's own hourly weather report (METAR) for Chiang Rai airport, code VTCT. Writes metar.json.
Source: the US Aviation Weather Center, no key. It gives what an instrument measured in the last hour: how far one can see,
temperature, wind, and a short weather code. The page uses it for the "Right now" lines. If the call fails, or the newest
report is over three hours old, no file is written and the page falls back to the forecast model."""
import json, os, re, sys, subprocess, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def parse(raw):
    """Pull the few things the page shows out of one raw report. Kept separate so it can be tested."""
    t = raw.split(' RMK')[0].split()
    vis = 10000 if 'CAVOK' in t else next((int(x) for x in t if re.fullmatch(r'\d{4}', x)), None)      # metres; 9999 means 10 km or more
    if vis == 9999: vis = 10000
    w = next((re.fullmatch(r'(\d{3}|VRB)(\d{2,3})(G\d{2,3})?KT', x) for x in t if re.fullmatch(r'(\d{3}|VRB)(\d{2,3})(G\d{2,3})?KT', x)), None)
    td = next((re.fullmatch(r'(M?\d{2})/(M?\d{2})', x) for x in t if re.fullmatch(r'(M?\d{2})/(M?\d{2})', x)), None)
    num = lambda s: -int(s[1:]) if s.startswith('M') else int(s)
    wx = [x for x in t if re.fullmatch(r'(\+|-|VC)?(MI|PR|BC|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|GR|GS|BR|FG|FU|HZ|DU|SA|VA|SQ|TS)+', x)]
    j = ' '.join(wx)
    kind = 'storm' if 'TS' in j else 'rain' if re.search(r'RA|DZ|SH', j) else 'smoke' if 'FU' in j else 'haze' if re.search(r'HZ|DU|SA', j) else 'fog' if 'FG' in j else 'mist' if 'BR' in j else None
    return {"vis": vis, "wind": round(int(w.group(2)) * 1.852) if w else None, "temp": num(td.group(1)) if td else None, "dew": num(td.group(2)) if td else None, "wx": kind}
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
