"""Keeps the evening peak shown on the daily card, so the owner's desk can score the number people were told (his yes, 27 Dec 2026).
The card is posted at 07:15 Bangkok from the newest published build. Each build before 07:16 adds [build time, US AQI, PM2.5] to today's line in
../data/card_log.jsonl: {"d": date, "b": [["06:10", 107, 37.9], ...]}. The desk takes the last build that was live at 07:15.
Same rule as evp() and aqi() in tpl.html: the highest hour from 17:00 to 22:00, at least 5 hours known. Keeps 120 days.
Called from fc_snap.py, so the workflow file needs no change. Nothing here reaches the page. A problem here never stops the build."""
import json, os
from datetime import datetime, timedelta, timezone
OUT, KEEP, LAST = os.environ.get('CARD_OUT', '../data/card_log.jsonl'), 120, '07:16'
BP = ((0, 9.0, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150), (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500))


def aqi(v):
    c = int(v * 10 + 1e-9) / 10; r = next((b for b in BP if c <= b[1]), BP[-1])
    return min(500, int((r[3] - r[2]) / (r[1] - r[0]) * (c - r[0]) + r[2] + .5))


def run(page='index.html'):
    s = open(page, encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    t = datetime.fromisoformat(D['gen']).astimezone(timezone(timedelta(hours=7))); day, at = t.date().isoformat(), t.strftime('%H:%M')
    if at >= LAST: print('card log: the card is out, nothing to do'); return
    aq = D.get('aq') or {}; a = dict(zip(aq.get('time', []), aq.get('pm', [])))
    v = [x for h in range(17, 23) if (x := a.get(f'{day}T{h:02d}:00')) is not None]
    if len(v) < 5: print('card log: no evening forecast, not saved'); return
    L = [json.loads(l) for l in open(OUT) if l.strip()] if os.path.exists(OUT) else []
    r = next((x for x in L if x['d'] == day), None)
    if r is None: r = {'d': day, 'b': []}; L.append(r)
    r['b'] = [b for b in r['b'] if b[0] != at] + [[at, aqi(max(v)), round(max(v), 1)]]
    tmp = OUT + '.tmp'
    with open(tmp, 'w') as f: f.write(''.join(json.dumps(x, separators=(',', ':')) + '\n' for x in L[-KEEP:]))
    os.replace(tmp, OUT); print(f'card log: {day} {at} evening peak {r["b"][-1][1]}')


if __name__ == '__main__': run()
