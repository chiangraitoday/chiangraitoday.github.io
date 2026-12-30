"""The daily post on our Facebook Page as a pair: day_en.png and day_th.png (card_post.py), one post, both pictures
(the owner's yes to the pictures and to the switch, 30 Dec 2026). Page only, never groups.
Live when site.json has "fb_daily": "pair". Goes out with the first build from 07:00 to 10:59 Bangkok time, through the route
the smoky-day and planned posts use (smoke_post.py call, Make.com scenario 9368809: one post, both pictures, and a Telegram
note to the owner). The old one-picture scenario (9293200) reads /fb_today.json; site.py marks that file "moved" while this is
live, so the old scenario cannot post a second, different picture. It can be switched off in Make.
The text is the one the daily post has carried since 21 Dec (fb_post.post_text).
Held, and looked at again with the next build, while the city reading or the forecast is over 6 hours old (the rule of
22 Dec) or a picture is missing; at 10:00 the owner gets a note. Never twice: the newest saved list is read from GitHub
first (saved.py), the post is written to ../data/daily_post.json BEFORE the call, and Make keeps its own list of ids.
A failed call is not repeated; the owner gets a note. To stop it: take "fb_daily" out of site.json.
Called at the end of fb_post.py, after the page and the pictures are live. Never stops the run."""
import json, os
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, '..', '_site')
STATE = os.path.join(HERE, '..', 'data', 'daily_post.json')
BKK = timezone(timedelta(hours=7))
HOURS = (7, 11)
IMG = ('day_en.png', 'day_th.png')


def live(cfg=None): return (cfg or json.load(open(os.path.join(HERE, '..', 'site.json')))).get('fb_daily') == 'pair'


def run(now=None, call=None, stale=None):
    cfg = json.load(open(os.path.join(HERE, '..', 'site.json')))
    if not live(cfg): print('daily post: the pair is off (site.json fb_daily)'); return
    now = now or datetime.now(BKK); day = now.strftime('%Y-%m-%d')
    if not HOURS[0] <= now.hour < HOURS[1]: print('daily post: outside 07:00-10:59'); return
    try: st = json.load(open(STATE))
    except FileNotFoundError: st = {'posts': []}   # any other fault in the file stops here: never post without knowing the past
    try:
        from saved import with_newest
        st = with_newest(st, 'daily_post.json')
    except Exception as e: print('daily post: waits, the list of earlier posts could not be read,', type(e).__name__); return
    if any(p['t'][:10] == day for p in st['posts']): print('daily post: already sent today'); return
    if stale is None:
        from page_posts import stale
    why = stale(now)
    if not why and not all(os.path.exists(os.path.join(SITE, n)) for n in IMG): why = 'a picture is missing'
    if why:
        print('daily post: held,', why)
        if now.hour >= 10:
            from notify import notify
            notify(f'dailypost-held-{day}', 'Daily Page post', f'Not on the Page yet: {why}.', 'Nothing needed if it goes out before 11:00. Otherwise say "Post today\'s card to Facebook now." in the Chiang Rai Today chat.', "GitHub Actions log, line 'daily post'")
        return
    import fb_post
    _, cap = fb_post.post_text(now, cfg['url'])
    a, b = (f"{cfg['url']}{n}?v={now:%Y%m%d%H%M}" for n in IMG)
    p = {'id': f'{now:%Y%m%d}-daily', 'test': False, 'what': 'Daily card on our Page (English and Thai pictures).', 'caption': cap, 'img1': a, 'img2': b}
    st['posts'] = st['posts'][-100:] + [{'t': now.isoformat(timespec='minutes'), 'id': p['id']}]
    json.dump(st, open(STATE, 'w'))
    if call is None:
        from smoke_post import call
    try: ok = call(p)
    except Exception as e: ok = False; print('daily post: call failed,', type(e).__name__)
    print('daily post:', 'sent to Make' if ok else 'NOT sent', p['id'])
    if not ok:
        from notify import notify
        notify(f"dailypost-{p['id']}", 'Daily Page post', 'Make.com could not be reached. The post may not be on the Page.', 'Look at the Page. To post by hand, say "Post today\'s card to Facebook now." in the Chiang Rai Today chat.', "GitHub Actions log, line 'daily post'")
