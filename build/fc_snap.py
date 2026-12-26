"""Freezes each morning's 48-hour forecasts, ours and the world model's (CAMS), so they can be scored later
against what the city station measured. Appends one line a day to ../data/fcsnap.jsonl. Nothing here reaches the page.
Runs after build.py. Takes the first build at or after 06:00 Bangkok time each day; later builds that day do nothing.
Each line: {d: date, at: build time (UTC), obs: last measured hour then, t0: first hour, ours: [48], cams: [48]}.
Hour i of each list is t0 + i hours. Keeps the latest 120 days. A problem here never stops the build."""
import json, os, sys
from datetime import datetime, timedelta, timezone
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get('SNAP_OUT', '../data/fcsnap.jsonl')
H, KEEP, FROM_HOUR = 48, 120, 6


def main():
    s = open('index.html', encoding='utf-8').read()
    D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    gen = datetime.fromisoformat(D['gen'])
    now = gen.astimezone(timezone(timedelta(hours=7)))
    if now.hour < FROM_HOUR:
        print('snap: before 06:00, nothing to do'); return
    day = now.date().isoformat()
    lines = open(OUT).read().splitlines() if os.path.exists(OUT) else []
    if any(json.loads(l).get('d') == day for l in lines if l.strip()):
        print('snap: today already saved'); return
    aq, md = D.get('aq') or {}, D.get('mdl') or {}
    ours = dict(zip(aq.get('time', []), aq.get('pm', [])))
    cams = dict(zip(md.get('t', []), md.get('v', [])))
    t0 = now.replace(minute=0, second=0, microsecond=0).replace(tzinfo=None)
    ks = [(t0 + timedelta(hours=i)).isoformat()[:16] for i in range(H)]
    o = [None if ours.get(k) is None else round(ours[k], 1) for k in ks]
    c = [None if cams.get(k) is None else round(cams[k], 1) for k in ks]
    if sum(v is not None for v in o) < H // 2:
        print('snap: forecast too short, not saved'); return
    rec = {'d': day, 'at': D['gen'], 'obs': aq.get('obsUntil'), 't0': ks[0], 'ours': o, 'cams': c}
    lines = [l for l in lines if l.strip()][-(KEEP - 1):] + [json.dumps(rec, separators=(',', ':'))]
    open(OUT, 'w').write('\n'.join(lines) + '\n')
    print(f"snap: saved {day} from {ks[0]}, {sum(v is not None for v in o)} hours ours, {sum(v is not None for v in c)} model")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('snap: skipped,', type(e).__name__, str(e)[:80])
    try:                                       # step 46 silent trial (eve_trial.py), here so the workflow needs no change
        import eve_trial; eve_trial.run()
    except Exception as e:
        print('eve trial: not run,', type(e).__name__, str(e)[:80])
    try:                                       # the number on the daily card, for the owner's desk (card_log.py)
        import card_log; card_log.run()
    except Exception as e:
        print('card log: skipped,', type(e).__name__, str(e)[:80])
    sys.exit(0)
