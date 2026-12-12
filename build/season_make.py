"""Freezes one finished smoke season (1 Jan to 15 May, 135 days) into seasons.json.
The season card compares this season against the one before. The one-year record rolls forward, so a finished
season must be saved here before it drops out. Run once a year, in June:  python3 season_make.py 2027
2026 came from year.json plus Open-Meteo's rain archive. Later years come from the record inside the live page."""
import json, os, sys, datetime, subprocess
y = int(sys.argv[1]); d0 = datetime.date(y, 1, 1); ks = [(d0 + datetime.timedelta(days=i)).isoformat() for i in range(135)]
get = lambda u: subprocess.run(['curl', '-fsS', '-m', '40', u], capture_output=True, check=True).stdout.decode('utf-8')
if y == 2026:
    yr = json.load(open('year.json')); pm = [yr.get(k, [None, None])[0] for k in ks]; fi = [yr.get(k, [None, None])[1] for k in ks]
    rn = json.loads(get(f"https://archive-api.open-meteo.com/v1/archive?latitude=19.91&longitude=99.83&start_date={ks[0]}&end_date={ks[-1]}&daily=precipitation_sum&timezone=Asia%2FBangkok"))['daily']['precipitation_sum']
else:
    s = get(json.load(open('../site.json'))['url']); Y = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]['year']; a = datetime.date.fromisoformat(Y['d0'])
    def col(arr): return [arr[i] if arr and 0 <= i < len(arr) else None for i in ((datetime.date.fromisoformat(k) - a).days for k in ks)]
    pm, fi, rn = col(Y['pm']), col(Y['fi']), col(Y.get('rn'))
S = json.load(open('seasons.json')) if os.path.exists('seasons.json') else {}
S[str(y)] = {"pm": pm, "fi": fi, "rn": rn}
json.dump(S, open('seasons.json', 'w'), separators=(',', ':'), sort_keys=True)
print(y, 'missing pm', pm.count(None), 'fires', fi.count(None), 'rain', rn.count(None), '| days over 37.5:', sum(1 for v in pm if v is not None and v > 37.5),
      '| fires', sum(v or 0 for v in fi), '| rain mm', round(sum(v or 0 for v in rn), 1))
