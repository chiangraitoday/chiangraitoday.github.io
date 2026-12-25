"""Approved posts for our own Facebook Page, sent from the cloud so nothing waits for the owner's Mac (his yes, 23 Dec 2026). Page only, never groups.
The list is ../posts/queue.json. An entry goes out only when it carries "ok" (the day the owner approved those exact pictures and that text).
  one-time:  {"id", "date": "2027-01-03", "img": ["name_en.png", "name_th.png"] (kept in ../posts/, copied to the site by site.py), "caption", "ok"}
  hills:     a one-time entry with "check": "hills": the build draws its pictures (hills_post.py) and it goes out only if that file's checks pass, and only until
             17:34; the task on the owner's Mac looks at 17:40 and takes over if it is not on the Page by then.
  weekly:    {"id", "weekday": "Sun", "img": ["week_en.png", "week_th.png"] (cards the build draws), "caption" with {en} and {th} for the next six days, "ok", "from" and "until" (optional)}
Goes out with the first build from 17:00 to 20:59 Bangkok time, through the smoky-day route (smoke_post.py call, Make.com scenario 9368809): one post,
both pictures, and a Telegram note to the owner. Free Make plan: 2 active scenarios, both used, so this shares one. The id starts with the date, as that route asks.
Never twice: the newest saved list is read from GitHub first (saved.py), the post is written to ../data/page_posts.json BEFORE the call, and Make keeps its own list of ids. A failed call is not repeated; the owner gets a note.
If two entries fall on one day, the one-time entry wins. To stop a post: remove its "ok". Called at the end of fb_post.py, after the page is live."""
import json, os, shutil
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
SITE, SRC = os.path.join(HERE, '..', '_site'), os.path.join(HERE, '..', 'posts')
STATE = os.path.join(HERE, '..', 'data', 'page_posts.json')
BKK = timezone(timedelta(hours=7))
HOURS, MAX_AGE = (17, 21), 6                       # local time; hours old at most for the numbers behind a card
TH = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.']


def queue(): return json.load(open(os.path.join(SRC, 'queue.json'), encoding='utf-8'))


def span(now):
    a, b = now + timedelta(days=1), now + timedelta(days=6)
    return {'en': f"{a:%-d %b} to {b:%-d %b}", 'th': f"{a.day} {TH[a.month - 1]} ถึง {b.day} {TH[b.month - 1]}"}


def pick(q, now):
    day = now.strftime('%Y-%m-%d')
    q = [x for x in q if x.get('ok') and x.get('from', '') <= day <= x.get('until', '9999')]
    return next((x for x in q if x.get('date') == day), None) or next((x for x in q if x.get('weekday') == now.strftime('%a')), None)


def copy():
    """site.py: puts the finished pictures of approved one-time entries on the site."""
    for x in queue():
        if x.get('ok') and x.get('date') and not x.get('check'):
            for n in map(os.path.basename, x['img']):
                os.makedirs(os.path.join(SITE, 'posts'), exist_ok=True); shutil.copy(os.path.join(SRC, n), os.path.join(SITE, 'posts', n))


def built(x): return 'weekday' in x or 'check' in x       # its pictures are drawn by this build, not kept in ../posts/


def payload(x, now, base):
    sub = '' if built(x) else 'posts/'
    a, b = (f"{base}{sub}{os.path.basename(n)}?v={now:%Y%m%d%H%M}" for n in x['img'])
    s = span(now)
    return {'id': f"{now:%Y%m%d}-{x['id']}", 'test': False, 'what': f"Planned post '{x['id']}' on our Page.", 'caption': x['caption'].replace('{en}', s['en']).replace('{th}', s['th']), 'img1': a, 'img2': b}


def stale(now):
    """Why the numbers behind the weekly card are too old to post, or None."""
    src = json.load(open(os.path.join(HERE, 'health.json')))['src']
    for n in ('city station', 'weather and air forecast'):
        at = (src.get(n) or {}).get('at')
        age = (now - datetime.fromisoformat(at)).total_seconds() / 3600 if at else 99
        if age > MAX_AGE: return f'{n} is {age:.0f} hours old'
    return None


def hills_note(day, what, do):
    """One note an evening, from the first build that holds the hills post, so it comes before the 17:40 Mac task."""
    from notify import notify
    notify(f'hills-handoff-{day}', 'New Year hills post', what, do, "GitHub Actions log, line 'page post'")


def run(now=None, call=None):
    now = now or datetime.now(BKK)
    x = pick(queue(), now)
    if not x: print('page post: none today'); return
    if not HOURS[0] <= now.hour < HOURS[1]: print('page post:', x['id'], 'waits for 17:00 to 20:59'); return
    try: st = json.load(open(STATE))
    except FileNotFoundError: st = {'posts': []}   # any other fault in the file stops here: never post without knowing the past
    day = now.strftime('%Y-%m-%d')
    unread = None
    try:
        from saved import with_newest
        st = with_newest(st, 'page_posts.json')
    except Exception as e: unread = 'the list of earlier posts could not be read'; print('page post:', type(e).__name__, e)
    if any(p['t'][:10] == day for p in st['posts']): print('page post: already sent today'); return
    why = stale(now) if 'weekday' in x else None
    if x.get('check') == 'hills':
        if (now.hour, now.minute) >= (17, 34):
            print('page post: hills, left to the 17:40 task')
            hills_note(day, 'It did not go out by itself before 17:34. The 17:40 task on your Mac takes over.', 'Look at the Page at 18:00. If it is not there, say "Post the hills picture." in the Chiang Rai Today chat.')
            return
        import hills_post; why = hills_post.why_not(now)
    why = why or unread
    folder = SITE if built(x) else os.path.join(SITE, 'posts')
    if not why and not all(os.path.exists(os.path.join(folder, os.path.basename(n))) for n in x['img']): why = 'a picture is missing'
    if why:                                            # looked at again with the next build, until 21:00
        print('page post: held,', why)
        if x.get('check') == 'hills': hills_note(day, f'Not out yet: {why}. It tries again until 17:34, then the 17:40 task on your Mac takes over.', 'Keep the Mac awake with Chrome open until 18:00, then look at the Page.')
        if now.hour >= 20:
            from notify import notify
            notify(f"pagepost-held-{day}", 'Planned Page post', f"'{x['id']}' is not on the Page yet: {why}.", 'Nothing needed if it goes out before 21:00. Otherwise say "Post the planned post now." in the Chiang Rai Today chat.', "GitHub Actions log, line 'page post'")
        return
    p = payload(x, now, json.load(open(os.path.join(HERE, '..', 'site.json')))['url'])
    st['posts'] = st['posts'][-100:] + [{'t': now.isoformat(timespec='minutes'), 'id': p['id']}]
    json.dump(st, open(STATE, 'w'))
    if call is None:
        from smoke_post import call
    try: ok = call(p)
    except Exception as e: ok = False; print('page post: call failed,', type(e).__name__)
    print('page post:', 'sent to Make' if ok else 'NOT sent', p['id'])
    if not ok:
        from notify import notify
        notify(f"pagepost-{p['id']}", 'Planned Page post', 'Make.com could not be reached. The post may not be on the Page.', 'Look at the Page. To post by hand, say "Post the planned post now." in the Chiang Rai Today chat.', "GitHub Actions log, line 'page post'")


if __name__ == '__main__':
    try: run()
    except Exception as e: print('page post: skipped,', type(e).__name__)
