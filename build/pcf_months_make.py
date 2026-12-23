"""One-off: what dawn is usually like at Phu Chi Fa, month by month, 2016-2025 (pcf_months.json, used by guides.py). Run by hand; meaning of each field is in the file."""
import collections as C, json, os, urllib.request
os.chdir(os.path.dirname(os.path.abspath(__file__)))
M = C.defaultdict(lambda: C.defaultdict(list))
for a, b in (('2016-01-01', '2020-12-31'), ('2021-01-01', '2025-12-31')):
    h = json.load(urllib.request.urlopen(f'https://archive-api.open-meteo.com/v1/archive?latitude=19.8506&longitude=100.4482&start_date={a}&end_date={b}&hourly=temperature_2m,cloud_cover,precipitation&timezone=Asia%2FBangkok', timeout=180))['hourly']
    d = C.defaultdict(list)
    for i, t in enumerate(h['time']):
        if 5 <= int(t[11:13]) <= 7: d[t[:10]].append([h[k][i] for k in ('temperature_2m', 'cloud_cover', 'precipitation')])
    for day, x in d.items():
        if len(x) < 3 or any(v is None for r in x for v in r): continue
        m = M[int(day[5:7])]; m['t'].append(min(r[0] for r in x)); m['c'].append(sum(r[1] for r in x) / 3); m['r'].append(sum(r[2] for r in x))
out = []
for m in range(1, 13):
    a = M[m]; n = len(a['t']); t = sorted(a['t'])
    out.append({'n': n, 't': round(t[n // 2], 1), 'lo': round(t[n // 10], 1), 'clear': round(100 * sum(c < 30 for c in a['c']) / n), 'rain': round(100 * sum(r >= .2 for r in a['r']) / n)})
old = json.load(open('pcf_months.json')); old['m'] = out; json.dump(old, open('pcf_months.json', 'w'), ensure_ascii=False)
print(out)
