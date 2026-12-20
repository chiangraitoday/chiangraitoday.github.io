"""Event cards (20 Dec 2026, approved by Sree): when something worth posting happens, send Sree a private Telegram note with the
English and Thai cards and draft captions. Nothing is posted anywhere: Sree says yes in the Chiang Rai Today chat and Claude posts as the Page.
Events: an earthquake felt or possibly felt in the city (last 24 h, the page's own rule), and a new Kok River test round with a point over the limit.
Cards are drawn by og_make.py (/quake_en.png, /quake_th.png, /kok_en.png, /kok_th.png). Each event is sent once (data/event_cards.json).
Called at the end of fb_post.py, so the workflow needs no change. Never stops the run."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, '..', 'data', 'event_cards.json')
BKK = timezone(timedelta(hours=7))
BASE = 'https://chiangraitoday.org/'
FIRST_KOK = 26        # round 25 (Nov 2026) was already shared by hand; notes start with the next round
DIR_EN = ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west']
MON_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MON_TH = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.']


def span(a, b, mon):
    ma, mb = mon[int(a[5:7]) - 1], mon[int(b[5:7]) - 1]
    return f'{int(a[8:])}–{int(b[8:])} {mb}' if ma == mb else f'{int(a[8:])} {ma} – {int(b[8:])} {mb}'


DIR_TH = ['เหนือ', 'ตะวันออกเฉียงเหนือ', 'ตะวันออก', 'ตะวันออกเฉียงใต้', 'ใต้', 'ตะวันตกเฉียงใต้', 'ตะวันตก', 'ตะวันตกเฉียงเหนือ']


def page_data(page):
    s = open(page, encoding='utf-8').read()
    D, _ = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])
    return D


def felt(m, k):                    # the page's own rule (tpl.html), kept in step
    if k <= 10 ** (0.4 * m - 0.05): return 2
    if m >= 2.5 and k <= min(350, 10 ** (0.4 * m + 0.3)): return 1
    return 0


def quake_event(D, now):
    best = None
    for x in (D.get('eq') or {}).get('ev') or []:
        t = datetime.fromisoformat(x[0]).replace(tzinfo=BKK)
        age = (now - t).total_seconds() / 3600
        if age > 24 or age < -1: continue
        f = felt(x[1], x[5])
        if f and (not best or f > best[1] or (f == best[1] and x[1] > best[0][1])): best = (x, f)
    if not best: return None
    x, f = best
    t, m, k, d, cn = x[0], x[1], x[5], x[6], x[7] or 'Thailand'
    hm = t[11:16]
    en = (f"{'Earthquake likely felt in Chiang Rai' if f == 2 else 'Some in Chiang Rai may have felt an earthquake'}: magnitude {m:.1f}, "
          f"{k} km {DIR_EN[d]} of the city ({cn}), at {hm}. Check your home for new cracks; aftershocks are normal for days. "
          f"Official updates: Thai Meteorological Department.")
    th = (f"{'แผ่นดินไหว น่าจะรู้สึกได้ในเชียงราย' if f == 2 else 'แผ่นดินไหว บางคนในเชียงรายอาจรู้สึกได้'} ขนาด {m:.1f} ห่างจากตัวเมือง {k} กม. ทิศ{DIR_TH[d]} "
          f"({x[8] or 'ประเทศไทย'}) เวลา {hm} น. ตรวจรอยร้าวของบ้าน อาฟเตอร์ช็อกเกิดได้อีกหลายวัน ข้อมูลทางการ: กรมอุตุนิยมวิทยา")
    return {'key': f'q-{t}-{f}', 'what': f"Earthquake {'likely felt' if f == 2 else 'possibly felt'}: M{m:.1f}, {k} km {DIR_EN[d]}, {hm}",
            'cards': ['quake_en', 'quake_th'], 'en': en, 'th': th}


def kok_event(D):
    RP = D.get('riverPts') or {}
    rounds = RP.get('rounds') or []
    if not rounds: return None
    r = rounds[-1]
    if r.get('n', 0) < FIRST_KOK: return None
    lim = float(RP.get('limit', '0.010'))
    val = lambda v: 0.0 if str(v).startswith('<') else float(v)
    over = sorted([c for c, v in r['v'].items() if val(v) > lim], key=lambda c: -val(r['v'][c]))
    if not over: return None
    pt = {p['c']: p for p in RP.get('pts', [])}
    top, n = over[0], len(r['v'])
    city_ok = all(val(r['v'][p['c']]) <= lim for p in RP.get('pts', []) if p.get('city') and p['c'] in r['v'])
    en = (f"Kok River arsenic, round {r['n']} (sampled {span(r['a'], r['b'], MON_EN)}): {len(over)} of {n} points over the limit. Highest {r['v'][top]} mg/L at "
          f"{pt.get(top, {}).get('en', top)} (limit {RP.get('limit')}). City points {'within' if city_ok else 'over'} the limit. "
          f"Don't drink or cook with river water. Source: Pollution Control Department.")
    th = (f"สารหนูในแม่น้ำกก รอบที่ {r['n']} (เก็บตัวอย่าง {span(r['a'], r['b'], MON_TH)}): เกินมาตรฐาน {len(over)} จาก {n} จุด สูงสุด {r['v'][top]} มก./ล. ที่"
          f"{pt.get(top, {}).get('th', top)} (ค่ามาตรฐาน {RP.get('limit')}) จุดในตัวเมือง{'ผ่านเกณฑ์' if city_ok else 'เกินเกณฑ์'} "
          f"อย่าดื่มหรือใช้น้ำจากแม่น้ำปรุงอาหาร ที่มา: กรมควบคุมมลพิษ")
    return {'key': f"k-{r['n']}", 'what': f"Kok River round {r['n']}: {len(over)} of {n} points over the limit", 'cards': ['kok_en', 'kok_th'], 'en': en, 'th': th}


def send(text):
    from alert import tg_token
    tok, me = tg_token(os.environ.get('TELEGRAM_TOKEN', '')), os.environ.get('TG_ME', '').strip()
    if os.environ.get('ALERT_DRY') == '1': print('event card (dry):', text.replace('\n', ' / ')); return True
    if not tok or not me: print('event card: no token or chat, nothing sent'); return False
    req = urllib.request.Request(f'https://api.telegram.org/bot{tok}/sendMessage', data=json.dumps({'chat_id': me, 'text': text}).encode(),
                                 method='POST', headers={'Content-Type': 'application/json'})
    return bool(json.load(urllib.request.urlopen(req, timeout=20)).get('ok'))


def run(page=None, now=None):
    try:
        page = page or os.path.join(HERE, 'index.html')
        now = now or datetime.now(BKK)
        D = page_data(page)
        try: st = json.load(open(STATE))
        except Exception: st = {'sent': {}}
        sent = st.setdefault('sent', {})
        gen = (D.get('gen') or '')[:16].replace(':', '').replace('-', '')
        for ev in [quake_event(D, now), kok_event(D)]:
            if not ev or ev['key'] in sent: continue
            links = '\n'.join(f"{c.split('_')[1].upper()}: {BASE}{c}.png?v={gen}" for c in ev['cards'])
            text = (f"📣 Event card ready · {ev['what']}\n\n{links}\n\nDraft caption (EN):\n{ev['en']}\n\nDraft caption (TH):\n{ev['th']}\n\n"
                    f"To post: tell Claude in the Chiang Rai Today chat which groups. Nothing is posted until you say yes.")
            if send(text):
                sent[ev['key']] = now.isoformat(timespec='minutes')
                print('event card: note sent:', ev['what'])
        cut = (now - timedelta(days=90)).isoformat()
        st['sent'] = {k: v for k, v in sent.items() if v >= cut}
        json.dump(st, open(STATE, 'w'), ensure_ascii=False)
    except Exception as e:
        print('event card: skipped,', type(e).__name__, str(e)[:80])


if __name__ == '__main__':
    run()
