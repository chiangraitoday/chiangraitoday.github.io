"""Step 46 silent trial, private messages to the owner only (17 Dec 2026). Never the public channel, never LINE.
Reads ../data/eve_trial.jsonl (written by eve_trial.py) and sends a Telegram message to one private chat (secret TG_ME):
  1. the day's evening alert, when the 15:00 forecast peak for 17:00 to 22:00 is over 35 (sent once, flag 'sent');
  2. from 07:00 the next morning, the outcome, only when there is something to learn (flag 'told'):
     alert right (2+ orange hours), false alarm (no orange hour), or missed (2+ orange hours, no alert).
Quiet evenings with no alert and no orange hour send nothing. Runs after publishing, with the quake alert.
Without TELEGRAM_TOKEN or TG_ME it does nothing. Never prints the token or the chat id. Never stops the run."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get('EVE_OUT', '../data/eve_trial.jsonl')
BKK = timezone(timedelta(hours=7))


def send(text):
    from alert import tg_token
    tok, me = tg_token(os.environ.get('TELEGRAM_TOKEN', '')), os.environ.get('TG_ME', '').strip()
    if not tok or not me: print('eve ping: no token or chat, nothing sent'); return False
    if os.environ.get('ALERT_DRY') == '1': print('eve ping (dry):', text); return True
    req = urllib.request.Request(f'https://api.telegram.org/bot{tok}/sendMessage', data=json.dumps({'chat_id': me, 'text': text}).encode(),
                                 method='POST', headers={'Content-Type': 'application/json'})
    try:
        ok = json.load(urllib.request.urlopen(req, timeout=20)).get('ok'); print('eve ping: sent' if ok else 'eve ping: refused'); return bool(ok)
    except Exception as e:
        print('eve ping: failed,', type(e).__name__); return False


def peak(vals): i = max(range(len(vals)), key=lambda j: vals[j]); return vals[i], 17 + i


HELLO = '../data/eve_ping_hello.txt'   # one-time test: proves the secret and the chat work end to end


def main():
    if not os.path.exists(HELLO) and send('Private evening smoke alerts are on. You will hear from me around 15:00 on evenings the forecast passes 35, and the next morning when there is something to learn. (Test message, sent once.)'):
        open(HELLO, 'w').write(datetime.now(BKK).isoformat(timespec='minutes') + '\n')
    if not os.path.exists(OUT): return
    now = datetime.fromisoformat(os.environ['ALERT_NOW']) if os.environ.get('ALERT_NOW') else datetime.now(BKK)
    recs = [json.loads(l) for l in open(OUT).read().splitlines() if l.strip()]; changed = False
    for r in recs:
        if r['d'] == now.date().isoformat() and r.get('fire') and not r.get('sent') and now.hour < 19:
            v, h = peak(r['fc'])
            if send(f"Smoke likely this evening: forecast peak {v:.0f} around {h}:00 (orange is over 37.5). Worth carrying a mask.\n"
                    f"Private test alert, not public yet. You'll get a note tomorrow on whether it was right."):
                r['sent'] = True; changed = True
        if 'meas' in r and not r.get('told') and r['d'] < now.date().isoformat() and now.hour >= 7:
            n = r['n_orange']; mv, mh = peak(r['meas'])
            yd = (now.date() - timedelta(days=1)).isoformat() == r['d']
            Y = 'Yesterday' if yd else datetime.fromisoformat(r['d']).strftime('%a %-d %b'); y = 'yesterday' if yd else Y
            if r.get('fire') and n >= 2: t = f"{Y}'s smoke alert was right: {n} orange hours, peak {mv:.0f} at {mh}:00."
            elif r.get('fire') and n == 0: t = f"{Y}'s smoke alert was a false alarm: the evening peaked at {mv:.0f} at {mh}:00, no orange hour."
            elif r.get('fire'): t = f"{Y}'s smoke alert was half right: 1 orange hour, peak {mv:.0f} at {mh}:00."
            elif n >= 2: t = f"Missed: {y} evening had {n} orange hours (peak {mv:.0f} at {mh}:00) and the 15:00 forecast only peaked at {r['peak']:.0f}, so no alert."
            else: t = None
            if t is None or send(t + ' (Private test alert.)'):
                r['told'] = True; changed = True
    if changed: open(OUT, 'w').write(''.join(json.dumps(r, separators=(',', ':')) + '\n' for r in recs))


if __name__ == '__main__':
    try: main()
    except Exception as e: print('eve ping: skipped,', type(e).__name__, str(e)[:80])
