"""Automatic smoky-day post on the Chiang Rai Today Facebook Page (rules approved by the owner, 23 Dec 2026). Page only, never groups.
Posts when the city station's HOURLY PM2.5 is 55.5 or more (US AQI 151+) for two hours in a row, on these rules:
  - the newest hour is at most 3 hours old, and it is 06:00 to 20:59 in Chiang Rai (smoke that starts at night is posted in the morning if it is still there)
  - after a post, nothing for 3 days, unless the air reaches a worse level than the posts of those 3 days (levels: alert.py abl)
  - the level is the lower of the two hours, so one spike never makes a post
  - one post a day; a second the same day only when the air reaches very unhealthy (US AQI over 200); never a third (the owner's yes, 24 Dec 2026). Replay of 30 Mar 2026 gave three in three hours without this
One post carries both languages (English in US AQI, Thai in PM2.5) and both cards. The advice is the approved line (alert.py ADVICE).
Make.com does the posting: this file calls its web address (secret MAKE_SMOKE_HOOK) after the page and the cards are live, and Make tells the owner on Telegram.
A post is written to ../data/smoke_post.json BEFORE the call, and never sent again if the call fails: a missed post is better than a double one.
Live from "smoke_post_from" in site.json. To stop it: set that to "off", or switch the Make scenario off.
Practice: commit ../data/smoke_test.flag; the next build sends one made-up reading marked test, which Make must send to Telegram only.
Called at the end of fb_post.py. Never prints the secret. Never stops the run."""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, '..', '_site')
STATE = os.path.join(HERE, '..', 'data', 'smoke_post.json')
FLAG = os.path.join(HERE, '..', 'data', 'smoke_test.flag')
BKK = timezone(timedelta(hours=7))
START, MAX_AGE, GAP, HOURS = 55.5, 3, 72, (6, 21)      # PM2.5; hours; hours; local time


def hours2(D):
    """The newest measured hour of the city station and the hour before: (time, value, value before), or None."""
    aq = D.get('aq') or {}
    t = aq.get('obsUntil')
    if not t or aq.get('obsPrev') is False: return None      # the hour before was not measured (the page fills it from the model)
    at = datetime.fromisoformat(t[:16]).replace(tzinfo=BKK)
    v = dict(zip(aq.get('time') or [], aq.get('pm') or []))
    a, b = v.get(t), v.get((at - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'))
    return None if a is None or b is None else (at, a, b)


def decide(r, now, posts):
    """(level or None, why). posts: [{'t': iso time, 'lv': level}, ...]"""
    from alert import abl
    if not r: return None, 'no two hours in a row from the city station'
    at, a, b = r
    age = (now - at).total_seconds() / 3600
    if age > MAX_AGE or age < -1: return None, f'reading is {age:.1f} hours old'
    if min(a, b) < START: return None, f'PM2.5 {b} then {a}: not {START} or more two hours in a row'
    if not HOURS[0] <= now.hour < HOURS[1]: return None, 'night; looked at again from 06:00'
    lv = abl(min(a, b))
    near = [p['lv'] for p in posts if (now - datetime.fromisoformat(p['t'])).total_seconds() / 3600 < GAP]
    if near and lv <= max(near): return None, f'posted in the last {GAP} hours at the same or a worse level'
    today = [p for p in posts if datetime.fromisoformat(p['t']).astimezone(BKK).date() == now.astimezone(BKK).date()]
    if today and lv < 4: return None, 'one post a day; a second only when the air reaches very unhealthy (US AQI over 200)'
    if len(today) >= 2: return None, 'already two posts today'
    return lv, 'post'


def payload(D, now, r, lv, test=False):
    from event_ping import smoke_event, BASE
    ev = smoke_event(D, now)
    if not ev: return None
    v = ''.join(c for c in (D.get('gen') or '') if c.isdigit())[:12]
    k = 'smoke_test' if test else 'smoke'
    cap = ev['en'] + '\n\n' + ev['th']
    if test: cap = 'TEST. Made-up numbers.\n\n' + cap
    return {'id': f"{'test-' if test else ''}{now:%Y%m%d}-{lv}", 'test': test, 'what': ev['what'], 'caption': cap,
            'img1': f'{BASE}{k}_en.png?v={v}', 'img2': f'{BASE}{k}_th.png?v={v}'}


def call(p):
    if p is None: print('smoke post: nothing to send'); return False   # outside the posting hours there is no payload
    hook = os.environ.get('MAKE_SMOKE_HOOK', '').strip()
    if os.environ.get('ALERT_DRY') == '1': print('smoke post (dry):', json.dumps(p, ensure_ascii=False)); return True
    if not hook: return False
    q = urllib.request.Request(hook, data=json.dumps(p).encode(), method='POST', headers={'Content-Type': 'application/json'})
    return urllib.request.urlopen(q, timeout=40).status == 200


def cards(k): return all(os.path.exists(os.path.join(SITE, f'{k}_{l}.png')) for l in ('en', 'th'))


def live(now, cfg=None):
    f = str((cfg or json.load(open(os.path.join(HERE, '..', 'site.json')))).get('smoke_post_from', 'off')).strip()
    if f == 'off': return False
    try: return now.date() >= datetime.strptime(f, '%Y-%m-%d').date()
    except ValueError: print('smoke post: smoke_post_from is not a date like 2027-02-01, so it stays off'); return False      # a typing mistake never switches it on


def run(page=None, now=None):
    from event_ping import page_data
    from notify import notify
    now = now or datetime.now(BKK)
    D = page_data(page or os.path.join(HERE, 'index.html'))
    try: st = json.load(open(STATE))
    except FileNotFoundError: st = {'posts': []}                          # any other fault in the file stops here: never post without knowing the past
    try:
        from saved import with_newest
        st = with_newest(st, 'smoke_post.json')
    except Exception as e:
        print('smoke post: earlier posts not readable, waits for the next build,', type(e).__name__)
        if live(now) and hours2(D): notify(f'smokepost-unread-{now:%Y-%m-%d}', 'Smoky-day post', 'The list of earlier smoky-day posts could not be read, so nothing is posted until it can.', 'Tell Claude in the Chiang Rai Today chat.', "GitHub Actions log, line 'smoke post'")
        return
    if os.path.exists(FLAG):
        os.remove(FLAG)
        t = now.replace(minute=0, second=0, microsecond=0)
        T = {**D, 'aq': {'obsUntil': t.strftime('%Y-%m-%dT%H:%M'), 'time': [(t - timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M') for h in (1, 0)], 'pm': [78, 82]}}
        try: done = cards('smoke_test') and call(payload(T, now, hours2(T), 3, test=True))
        except Exception as e: done = False; print('smoke post: test failed,', type(e).__name__)
        print('smoke post: test', 'sent' if done else 'NOT sent'); return
    r = hours2(D)
    lv, why = decide(r, now, st['posts'])
    if lv is None: print('smoke post: none,', why); return
    if not live(now): print('smoke post: would post, but not switched on (site.json smoke_post_from)'); return
    day = now.strftime('%Y-%m-%d')
    bad = lambda w: notify(f'smokepost-{day}-{lv}', 'Smoky-day post', w + ' The smoky-day post may not be on the Page.',
                           'Look at the Page. To post by hand, say "Post the smoke card now." in the Chiang Rai Today chat.', "GitHub Actions log, line 'smoke post'")
    if not cards('smoke'): print('smoke post: cards missing'); bad('The smoke cards were not drawn.'); return
    p = payload(D, now, r, lv)
    if not p: print('smoke post: no caption'); return
    st['posts'] = [x for x in st['posts'] if x['t'] >= (now - timedelta(days=200)).isoformat()] + [{'t': now.isoformat(timespec='minutes'), 'lv': lv, 'pm': r[1], 'id': p['id']}]
    json.dump(st, open(STATE, 'w'))
    try: ok = call(p)
    except Exception as e: ok = False; print('smoke post: call failed,', type(e).__name__)
    print('smoke post:', 'sent to Make' if ok else 'NOT sent', p['id'])
    if not ok: bad('Make.com could not be reached.')


if __name__ == '__main__':
    try: run()
    except Exception as e: print('smoke post: skipped,', type(e).__name__)
