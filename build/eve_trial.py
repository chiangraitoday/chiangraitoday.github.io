"""Step 46, silent trial (17 Dec 2026 to the 15 Jan 2027 review): would a "smoke likely this evening" alert have worked?
Nothing is sent and nothing reaches the page. Appends to ../data/eve_trial.jsonl, one line a day.
Rule on trial (Fable check, GUIDE 6h, tests/m4_alert_probe.py): at the first build from 15:00 Bangkok time, the
forecast peak for 17:00 to 22:00 today. Over 35: the alert would have fired. Builds after 16:59 do not record (too late).
Each later build fills in what the city station measured that evening (obs.json), once all six hours are in:
  d, at (build time UTC), obs (last measured hour then), fc (forecast 17..22), peak, fire (peak > 35),
  cams_peak (world model), meas (measured 17..22), n_orange (hours over 37.5), y_orange (same, the evening before,
  for the "same as yesterday" baseline).
Called from fc_snap.py, so the workflow file needs no change. A problem here never stops the build."""
import json, os
from datetime import datetime, timedelta, timezone
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get('EVE_OUT', '../data/eve_trial.jsonl')
THR, ORANGE, EVE, KEEP = 35.0, 37.5, range(17, 23), 120


def evening(src, day):
    v = [src.get(f'{day}T{h:02d}:00') for h in EVE]
    return v if all(x is not None for x in v) else None


def main():
    s = open('index.html', encoding='utf-8').read()
    D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    now = datetime.fromisoformat(D['gen']).astimezone(timezone(timedelta(hours=7)))
    day = now.date().isoformat()
    recs = [json.loads(l) for l in open(OUT).read().splitlines() if l.strip()] if os.path.exists(OUT) else []
    obs = {}
    if os.path.exists('obs.json'):
        o = json.load(open('obs.json')); obs = dict(zip(o['t'], o['pm']))
    msg = []
    for r in recs:                                       # fill in what was measured, once the evening is complete
        if 'meas' not in r:
            m = evening(obs, r['d'])
            if m:
                r['meas'] = m; r['n_orange'] = sum(x > ORANGE for x in m)
                yd = (datetime.fromisoformat(r['d']) - timedelta(days=1)).date().isoformat(); y = evening(obs, yd)
                r['y_orange'] = None if y is None else sum(x > ORANGE for x in y)
                msg.append(f"{r['d']} measured {r['n_orange']} orange hours (fired {r['fire']})")
    if 15 <= now.hour < 17 and not any(r['d'] == day for r in recs):
        aq, md = D.get('aq') or {}, D.get('mdl') or {}
        T = aq.get('obsUntil'); ours = dict(zip(aq.get('time', []), aq.get('pm', []))); cams = dict(zip(md.get('t', []), md.get('v', [])))
        ks = [f'{day}T{h:02d}:00' for h in EVE]
        if T and all(k > T and ours.get(k) is not None for k in ks):
            fc = [round(ours[k], 1) for k in ks]; cp = [cams[k] for k in ks if cams.get(k) is not None]
            recs.append({'d': day, 'at': D['gen'], 'obs': T, 'fc': fc, 'peak': max(fc), 'fire': max(fc) > THR,
                         'cams_peak': round(max(cp), 1) if cp else None})
            msg.append(f"{day} forecast evening peak {max(fc)}, would fire: {max(fc) > THR}")
        else: msg.append('no clean forecast for this evening, not recorded')
    if msg:
        open(OUT, 'w').write(''.join(json.dumps(r, separators=(',', ':')) + '\n' for r in recs[-KEEP:]))
    print('eve trial:', '; '.join(msg) or 'nothing to do')


def run():
    try: main()
    except Exception as e: print('eve trial: skipped,', type(e).__name__, str(e)[:80])


if __name__ == '__main__':
    run()
