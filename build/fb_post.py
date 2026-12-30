"""Daily smoke card on the Chiang Rai Today Facebook Page (launch task t20, from 18 Dec 2026).
Once a day, in the first build between 07:00 and 10:59 Bangkok time, posts /today.png (the card og_make.py draws from the
page's own numbers) to the Page as a photo, with a short bilingual caption and the link. Clean days are posted too, to build
a public record. State in ../data/fb_post.json (last day posted, post id), committed with the data log.
Needs the secret FB_PAGE_TOKEN (a Page access token that never expires) and "fb_page" in site.json.
FB_FORCE=1 posts now regardless of the hour or of an earlier post today (used once, for the test).
Never prints the token. Never stops the run."""
import json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
os.chdir(os.path.dirname(os.path.abspath(__file__)))
BKK = timezone(timedelta(hours=7))
STATE = '../data/fb_post.json'
TH_DAY = ['จันทร์', 'อังคาร', 'พุธ', 'พฤหัสบดี', 'ศุกร์', 'เสาร์', 'อาทิตย์']
TH_MON = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.']


def post_text(now, base):
    """Picture link and bilingual caption for today's post. Also used by site.py to publish /fb_today.json for Make.com (19 Dec 2026)."""
    gen = ''
    try:
        s = open('../_site/index.html', encoding='utf-8').read()
        gen = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0].get('gen', '')
    except Exception: pass
    img = f"{base}today.png?v={''.join(c for c in gen if c.isdigit())[:12] or now.strftime('%Y%m%d%H%M')}"
    en = now.strftime('%a %-d %b')
    th = f"{TH_DAY[now.weekday()]} {now.day} {TH_MON[now.month - 1]}"
    # One tag per post and per caption line (18 Dec 2026): fb-daily-<MMDD>-en / -th, so the site can count which post,
    # and which language line, brought each visit. Read with the Facebook insights (Launch t28/t29).
    # From 21 Dec 2026 both lines carry one short link, chiangraitoday.org/fb, a forwarding page (site.py) that adds
    # ?from=fb-daily-<MMDD> on the reader's Bangkok date; the English/Thai split of clicks is no longer counted.
    short = base.split('://', 1)[-1] + 'fb'
    cap = (f"Chiang Rai smoke forecast for today, {en}. Live, every hour: {short}\n\n"
           f"พยากรณ์ฝุ่นเชียงรายวันนี้ {th} ดูข้อมูลล่าสุดทุกชั่วโมงได้ที่ {short}")
    return img, cap


def tell(day, happened):
    """Private Telegram note to the owner, once a day (notify.py)."""
    try:
        from notify import notify
        notify(f'fb-{day}', 'Daily Facebook post', happened + ' Today\'s card was not posted.',
               'Say "Post today\'s card to Facebook now." in the Chiang Rai Today chat; Claude posts it by hand and looks at the cause.',
               'GitHub Actions log, line \'fb post\'')
    except Exception as e: print('fb post: note not sent,', type(e).__name__)


def main():
    tok = os.environ.get('FB_PAGE_TOKEN', '').strip()
    cfg = json.load(open('../site.json'))
    page, base = cfg.get('fb_page'), cfg['url']
    if cfg.get('fb_route') == 'make': print('fb post: Make.com posts the daily card (site.json fb_route), nothing posted here'); return
    if not tok or not page: print('fb post: no token or page, nothing posted'); return
    now = datetime.now(BKK); day = now.strftime('%Y-%m-%d')
    force = os.environ.get('FB_FORCE') == '1'
    try: st = json.load(open(STATE))
    except Exception: st = {}
    if not force:
        if not (7 <= now.hour < 11): print('fb post: outside 07:00-10:59, nothing posted'); return
        if st.get('last') == day: print('fb post: already posted today'); return
    if not os.path.exists('../_site/today.png'): print('fb post: no card this build, nothing posted'); return
    img, cap = post_text(now, base)
    data = urllib.parse.urlencode({'url': img, 'caption': cap, 'access_token': tok}).encode()
    if os.environ.get('FB_DRY') == '1': print('fb post (dry):', img, '|', cap.replace('\n', ' / ')); return
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f'https://graph.facebook.com/{page}/photos', data=data, method='POST'), timeout=60))
    except urllib.error.HTTPError as e:
        try: msg = json.load(e).get('error', {}).get('message', '')[:160]
        except Exception: msg = ''
        print('fb post: refused, HTTP', e.code, msg.replace(tok, '[token]')); tell(day, f'Facebook refused the post (HTTP {e.code}): {msg.replace(tok, "[token]")[:120]}'); return
    except Exception as e:
        print('fb post: failed,', type(e).__name__); tell(day, f'Could not reach Facebook ({type(e).__name__}).'); return
    pid = r.get('post_id') or r.get('id')
    if not pid: print('fb post: no post id in reply'); tell(day, 'Facebook replied without a post id; the post may not exist.'); return
    st.update({'last': day, 'post': pid, 'at': now.isoformat(timespec='minutes'), 'img': img})
    json.dump(st, open(STATE, 'w'))
    print('fb post: posted', pid)


if __name__ == '__main__':
    try: main()
    except Exception as e: print('fb post: skipped,', type(e).__name__)
    try:                                       # quiet-failure checks (ops_check.py), here so the workflow needs no change
        import ops_check; ops_check.run()
    except Exception as e: print('ops check: skipped,', type(e).__name__)
    try:                                       # automatic smoky-day post on the Page (smoke_post.py, 23 Dec 2026)
        import smoke_post; smoke_post.run()
    except Exception as e: print('smoke post: skipped,', type(e).__name__)
    try:                                       # the daily post as a pair of pictures (daily_post.py, 30 Dec 2026); before the planned posts, which go out in the evening
        import daily_post; daily_post.run()
    except Exception as e: print('daily post: skipped,', type(e).__name__)
    try:                                       # approved posts for our Page (page_posts.py, 24 Dec 2026)
        import page_posts; page_posts.run()
    except Exception as e: print('page post: skipped,', type(e).__name__)
    try:                                       # event cards (event_ping.py, 20 Dec 2026): private note to the owner with cards and draft captions
        import event_ping; event_ping.run()
    except Exception as e: print('event card: skipped,', type(e).__name__)
    try:                                       # once a day: how many devices have notifications on (push_send.py, 24 Dec 2026)
        import push_send; push_send.count()
    except Exception as e: print('push: count skipped,', type(e).__name__)
    sys.exit(0)
