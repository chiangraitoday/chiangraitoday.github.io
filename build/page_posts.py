"""Approved posts for our own Facebook Page, sent from the cloud so nothing waits for Sree's Mac (his yes, 23 Dec 2026). Page only, never groups.
The list is ../posts/queue.json. An entry goes out only when it carries "ok" (the day Sree approved that exact picture and text).
  one-time:  {"id", "date": "2027-01-03", "img": "name.png" (kept in ../posts/), "caption", "ok"}
  weekly:    {"id", "weekday": "Sun", "img": "week.png" (a card the build draws), "caption" with {en} and {th} for the dates of the next six days, "ok", "until" (optional)}
site.py calls write() at every build: ../_site/fb_extra.json says what to post today, or date "none". Make.com reads it once a day at 17:30
Bangkok time and posts only when the date is today, so a post can never go out twice. If two entries fall on one day, the one-time entry wins.
To stop everything: switch the Make scenario off, or remove "ok"."""
import json, os, shutil
from datetime import datetime, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
TH = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.']


def span(now):
    a, b = now + timedelta(days=1), now + timedelta(days=6)
    return {'en': f"{a:%-d %b} to {b:%-d %b}", 'th': f"{a.day} {TH[a.month - 1]} ถึง {b.day} {TH[b.month - 1]}"}


def pick(queue, now):
    day = now.strftime('%Y-%m-%d')
    q = [x for x in queue if x.get('ok') and day <= x.get('until', '9999')]
    return next((x for x in q if x.get('date') == day), None) or next((x for x in q if x.get('weekday') == now.strftime('%a')), None)


def write(now, base, held=None):
    """held: why the page's own numbers are too old to post (site.py); it stops cards drawn from them, not finished pictures."""
    site = os.path.join(HERE, '..', '_site'); src = os.path.join(HERE, '..', 'posts')
    out, x = {'date': 'none'}, pick(json.load(open(os.path.join(src, 'queue.json'), encoding='utf-8')), now)
    if x:
        img = os.path.basename(x['img'])
        if 'weekday' in x:
            if held: out = {'date': 'held', 'id': x['id'], 'why': held}
            else: out = {'date': now.strftime('%Y-%m-%d'), 'id': x['id'], 'img': f"{base}{img}?v={now:%Y%m%d%H%M}", 'caption': x['caption'].replace('{en}', span(now)['en']).replace('{th}', span(now)['th'])}
        elif os.path.exists(os.path.join(src, img)):
            os.makedirs(os.path.join(site, 'posts'), exist_ok=True); shutil.copy(os.path.join(src, img), os.path.join(site, 'posts', img))
            out = {'date': now.strftime('%Y-%m-%d'), 'id': x['id'], 'img': f"{base}posts/{img}", 'caption': x['caption']}
        else: out = {'date': 'held', 'id': x['id'], 'why': 'picture missing'}
    json.dump(out, open(os.path.join(site, 'fb_extra.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('page posts:', out['date'], x['id'] if x else '')
    return out
