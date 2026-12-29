"""Event cards (20 Dec 2026, approved by the owner): when something worth posting happens, send the owner a private Telegram note with the
English and Thai cards and draft captions. Nothing is posted anywhere: the owner says yes in the Chiang Rai Today chat and Claude posts as the Page.
Events: an earthquake felt or possibly felt in the city (last 24 h, the page's own rule), and a new Kok River test round with a point over the limit.
Added 20 Dec 13:20 (the owner's yes): smoke (city station's newest two hours both orange or red on Thailand's scale, 06:00 to 20:59 only, since 29 Dec; until smoke_post.py is switched on; at most once in 24 hours, again if it reaches a worse alert level),
fires (the fire map's record rows 2 to 4: 500+ fires within 150 km, or 150+ with 5+ upwind; at most every 3 days, again if worse),
rivers (a gauge over 70% full or over its bank; per gauge, at most every 2 days, again if worse).
Cards are drawn by og_make.py (/<kind>_en.png, /<kind>_th.png). Each event is sent once (data/event_cards.json).
Called at the end of fb_post.py, so the workflow needs no change. Never stops the run."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, '..', 'data', 'event_cards.json')
TEST_FLAG = os.path.join(HERE, '..', 'data', 'event_test.flag')   # one-time live test (20 Dec 2026): commit this file; the next build sends one TEST note and deletes it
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
    th = (f"{'แผ่นดินไหว น่าจะรู้สึกได้ในเชียงราย' if f == 2 else 'แผ่นดินไหว บางคนในเชียงรายอาจรู้สึกได้'} ขนาด {m:.1f} ห่างจากตัวเมือง {k} กม. ทางทิศ{DIR_TH[d]} "
          f"({x[8] or 'ประเทศไทย'}) เวลา {hm} น. ตรวจหารอยร้าวใหม่ในบ้าน อาฟเตอร์ช็อกเกิดได้อีกหลายวัน ข้อมูลทางการ: กรมอุตุนิยมวิทยา")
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
    th = (f"ผลตรวจสารหนูในแม่น้ำกก รอบที่ {r['n']} (เก็บตัวอย่าง {span(r['a'], r['b'], MON_TH)}): เกินมาตรฐาน {len(over)} จาก {n} จุด สูงสุด {r['v'][top]} มก./ล. ที่"
          f"{pt.get(top, {}).get('th', top)} (ค่ามาตรฐาน {RP.get('limit')}) จุดในตัวเมือง{'ผ่านเกณฑ์' if city_ok else 'เกินเกณฑ์'} "
          f"อย่าดื่มน้ำจากแม่น้ำ และอย่านำมาปรุงอาหาร ที่มา: กรมควบคุมมลพิษ")
    return {'key': f"k-{r['n']}", 'what': f"Kok River round {r['n']}: {len(over)} of {n} points over the limit", 'cards': ['kok_en', 'kok_th'], 'en': en, 'th': th}


THB = [15, 25, 37.5, 75]                       # Thailand's PM2.5 bands (tpl.html lvl)
BAND_TH = ['ดีมาก', 'ดี', 'ปานกลาง', 'เริ่มมีผลกระทบต่อสุขภาพ', 'มีผลกระทบต่อสุขภาพ']
BAND_US = ['Good', 'Moderate', 'Unhealthy for sensitive groups', 'Unhealthy', 'Very unhealthy', 'Hazardous']
REC = [[64, 0, 23], [20, 11, 41], [3, 3, 71], [3, 2, 46], [25, 24, 110]]   # tpl.html fire record, 15 Jan to 9 May 2026: days, over next day, avg


def lvl_th(v): return sum(v > b for b in THB)


def lvl_us(v):
    c = int(v * 10) / 10
    return sum(c > b for b in [9, 35.4, 55.4, 125.4, 225.4])


def smoke_event(D, now):
    # The newest measured HOUR of the city station (aq), not st, which is the 24-hour average (23 Dec 2026: the caption says "at 10:00").
    aq = D.get('aq') or {}
    t = aq.get('obsUntil')
    v = dict(zip(aq.get('time') or [], aq.get('pm') or [])).get(t) if t else None
    if v is None: return None
    age = (now - datetime.fromisoformat(t[:16]).replace(tzinfo=BKK)).total_seconds() / 3600
    if age > 3 or age < -1: return None
    l = lvl_th(v)
    if l < 3: return None
    # 29 Dec 2026 (the owner's yes): the same two rules as the automatic post, after two late-evening notes for one hour just over the line.
    # The hour before must be orange or worse too, and notes go out 06:00 to 20:59 only (smoke that starts at night is noted in the morning if it is still there).
    if not 6 <= now.hour < 21: return None
    T = aq.get('time') or []
    p = (aq.get('pm') or [None])[T.index(t) - 1] if t in T and T.index(t) > 0 else None
    if p is None or lvl_th(p) < 3: return None
    from alert import us_aqi, advice, abl
    a, hm, d = us_aqi(v), t[11:16], t[:10]
    nd, m = int(d[8:]), int(d[5:7]) - 1
    adv_en, adv_th = advice(v)                  # the approved line for this level, the same as the page, the cards and the alerts (23 Dec 2026)
    en = (f"Air quality in Chiang Rai: {BAND_US[lvl_us(v)]}\n"
          f"At {hm} on {nd} {MON_EN[m]}, the city station measured US AQI {a}.\n\n{adv_en}\n\n"
          f"Other parts of the province can differ. Latest reading and the days ahead:\n{BASE}?from=smoke-post")
    th = (f"คุณภาพอากาศเชียงราย: {BAND_TH[l]}\n"
          f"วันที่ {nd} {MON_TH[m]} เวลา {hm} น. สถานีในตัวเมืองวัดค่าฝุ่น PM2.5 ได้ {round(v)} มคก./ลบ.ม.\n\n{adv_th}\n\n"
          f"ค่าฝุ่นในพื้นที่อื่นของจังหวัดอาจต่างจากค่านี้ ดูค่าล่าสุดและพยากรณ์หลายวันข้างหน้าได้ที่\n{BASE}?from=smoke-post#th")
    return {'group': 's', 'lv': abl(min(v, p)), 'cool': 24, 'what': f"Smoke: city station PM2.5 {round(v)} (US AQI {a}) at {hm}",
            'cards': ['smoke_en', 'smoke_th'], 'en': en, 'th': th}


def fire_event(D, now):
    import math
    F, M = D.get('fire') or {}, D.get('map') or {}
    if not M.get('cities') or F.get('stale'): return None      # no fire list for over 12 hours: nothing to report, and nothing to call quiet
    cx, cy = M['cities'][0][0], M['cities'][0][1]
    pts = F.get('pts') or []
    W = D.get('wx') or {}
    wsp = wdr = None
    nk = now.strftime('%Y-%m-%dT%H:00')
    if nk in (W.get('time') or []):
        i0 = W['time'].index(nk); u = v = s = n = 0
        for i in range(i0, min(i0 + 24, len(W['time']))):
            a, w = W['wd'][i], W['ws'][i]
            if a is None or w is None: continue
            u += w * math.sin(math.radians(a)); v += w * math.cos(math.radians(a)); s += w; n += 1
        if n >= 6: wsp, wdr = s / n, (math.degrees(math.atan2(u, v)) + 360) % 360
    calm = wdr is None or wsp < 3
    km = 30 if calm else min(150, round(wsp * 12 / 10) * 10)
    R, H = km * 1.5, math.pi / 6
    vx, vy = (math.sin(math.radians(wdr)), -math.cos(math.radians(wdr))) if wdr is not None else (0, -1)

    def up(p):
        dx, dy = p[0] - cx, p[1] - cy; d = math.hypot(dx, dy)
        if d > R: return False
        if calm or d < 6: return True
        return (dx * vx + dy * vy) / d >= math.cos(H)
    near = len({(p[0], p[1]) for p in pts if math.hypot(p[0] - cx, p[1] - cy) <= 225})
    nup = len({(p[0], p[1]) for p in pts if up(p)})
    row = 0 if near < 150 else (1 if near < 500 else 3) + (1 if nup >= 5 else 0)
    if row < 2: return None
    n, o, _ = REC[row]
    en = (f"Fires: {near} fires within 150 km of Chiang Rai in the last 24 hours, {nup} upwind of the city. "
          f"Last season, {o} of {n} days like this were over the limit the next day. Please don't burn leaves or rubbish; keep N95 masks ready.")
    th = (f"จุดความร้อน {near} จุดในระยะ 150 กม. จากเชียงราย ใน 24 ชั่วโมงล่าสุด อยู่ต้นลมของตัวเมือง {nup} จุด "
          f"ฤดูที่แล้ว วันแบบนี้ฝุ่นวันถัดไปเกินมาตรฐาน {o} จาก {n} วัน งดเผาใบไม้และขยะ เตรียมหน้ากาก N95 ไว้")
    return {'group': 'f', 'lv': row, 'cool': 72, 'what': f"Fires: {near} within 150 km, {nup} upwind (record row {row})",
            'cards': ['fire_en', 'fire_th'], 'en': en, 'th': th}


def river_event(D):
    import re
    G = (D.get('wl') or {}).get('st') or []
    lv = lambda x: 2 if x['pct'] > 100 else 1 if x['pct'] > 70 else 0
    hot = sorted([x for x in G if x.get('pct') is not None and lv(x)], key=lambda x: -x['pct'])
    if not hot: return None
    w = hot[0]; ov = lv(w) == 2
    pl = lambda n: re.split(r',| สะพาน| ใกล้', n[1])[0]
    ch = w.get('ch') or 0
    tE = f", rising {round(ch * 100)} cm an hour" if ch > 0.02 else ''
    tT = f" เพิ่มขึ้น {round(ch * 100)} ซม./ชม." if ch > 0.02 else ''
    b = abs(w['below'])
    en = (f"{w['en'][0]} is {'over its bank' if ov else 'high'} at {pl(w['en'])}: {round(w['pct'])}% full, {b:.1f} m {'over' if w['below'] < 0 else 'below'} the bank{tE} "
          f"(read at {w['at'][11:16]}). Move cars and valuables to higher ground and stay away from riverbanks. Official warnings: DDPM.")
    th = (f"{w['th'][0]}ที่{pl(w['th'])}: {'น้ำล้นตลิ่ง' if ov else 'น้ำมาก'} ระดับน้ำ {round(w['pct'])}% ของความสูงตลิ่ง {'สูงกว่า' if w['below'] < 0 else 'ต่ำกว่า'}ตลิ่ง {b:.1f} ม.{tT} "
          f"วัดเมื่อ {w['at'][11:16]} น. ย้ายรถและของมีค่าขึ้นที่สูง อยู่ห่างจากริมตลิ่ง ติดตามประกาศทางการ: ปภ.")
    return {'group': f"r-{w['id']}", 'lv': lv(w), 'cool': 48, 'what': f"River: {w['en'][0]} at {pl(w['en'])} {round(w['pct'])}% full",
            'cards': ['river_en', 'river_th'], 'en': en, 'th': th}


def due(ev, sent, now):
    """Kinds with a cooldown: skip if a note for the same group at the same or a higher level went out within ev['cool'] hours."""
    for k, t in sent.items():
        g, _, rest = k.partition('|')
        if g != ev['group']: continue
        l = int(rest.split('|')[0])
        if l >= ev['lv'] and (now - datetime.fromisoformat(t)).total_seconds() / 3600 < ev['cool']: return False
    return True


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
        if os.path.exists(TEST_FLAG):
            tid = 'test|' + (open(TEST_FLAG).read().strip() or 'x')[:40]
            if tid not in sent:
                text = ("🧪 TEST · Event card note\n\nThis is a test of the private event notes. Nothing was posted anywhere.\n"
                        f"Cards drawn this build: {', '.join(c for c in ('quake', 'kok', 'smoke', 'fire', 'river') if os.path.exists(os.path.join(HERE, '..', '_site', c + '_en.png'))) or 'none (no event now)'}\n"
                        f"Mockups: {BASE}?card=smoke&demo=1&cv=en\n\nIf you can read this, real notes will reach you too.")
                if send(text): sent[tid] = now.isoformat(timespec='minutes'); print('event card: test note sent')
            try: os.remove(TEST_FLAG)
            except OSError: pass
        import smoke_post
        smoke = None if smoke_post.live(now) else smoke_event(D, now)      # once the automatic Page post is on, no draft note
        for ev in [quake_event(D, now), kok_event(D), smoke, fire_event(D, now), river_event(D)]:
            if not ev: continue
            if 'group' in ev:
                if not due(ev, sent, now): continue
                ev['key'] = f"{ev['group']}|{ev['lv']}|{now.isoformat(timespec='minutes')}"
            elif ev['key'] in sent: continue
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
