"""The morning forecast reel, PRACTICE RUN (29 Dec 2026). Posts nothing anywhere.

Once a morning (.github/workflows/reel.yml) it opens the live page, reads the next 24 hours the page itself would play, and decides
whether the day has a story. If it has, it presses the page's own 24h button, films the playback frame by frame (1080x1920, 30 a second),
mixes the sound from kit/ by recipe.json (mix.py), and sends the video, once in English (US AQI) and once in Thai (PM2.5, Thailand's
colours), each opening with a headline for the first two seconds, to the owner's private Telegram chat (secret TG_ME, the same chat
as the evening notes) with what it would have posted. On a day without a story it films nothing and says nothing.
Every run adds one line to data/reel_log.jsonl, also on quiet days, so the two weeks of practice can be read back.

A story, agreed with the owner on 29 Dec 2026 (US AQI levels, the next 24 hours):
  smoke     the air reaches red (Unhealthy) or worse
  storm     a thunderstorm in an hour the picture draws rain
  clearing  the air is orange or worse now, no hour ahead is a worse level than now, and it later falls two levels
  rain      rain is drawn, and the three mornings before this one all logged a dry forecast
One reel a day at most, and never the same kind two days running (the next kind that applies is used, or none).

Going live (posting to the Page and Instagram) is a separate step that needs the owner's yes; there is no posting code in this file.
REEL_FORCE=1 films today whatever the forecast (still practice). REEL_DRY=1 sends nothing. Never prints a token or a chat id.
A failure here never touches the site: this runs in its own workflow."""
import asyncio, json, os, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
BKK = timezone(timedelta(hours=7)); LOG = os.path.join(HERE, '..', '..', 'data', 'reel_log.jsonl')
URL = os.environ.get('REEL_URL', 'https://chiangraitoday.org/')
W, H, SC, FPS, PRE, POST = 432, 768, 2.5, 30, 2.1, 2.2       # PRE: the headline's time before 24h is pressed; POST: the closing card with the site's address
BAND = ['Good', 'Moderate', 'Unhealthy for sensitive groups', 'Unhealthy', 'Very unhealthy', 'Hazardous']
KINDS = ['smoke', 'storm', 'clearing', 'rain']                      # the order they are tried in


def lvl(pm): return sum(pm > x for x in (9.0, 35.4, 55.4, 125.4, 225.4))
def wet(x): return (x.get('pp') or 0) >= 50 and (x.get('code') or 0) >= 51


def stories(hrs, past):
    """Which kinds of story the next 24 hours hold. hrs: 25 hours {pm, pp, code}; past: earlier log lines, newest last."""
    L = [lvl(x['pm']) for x in hrs]; out = []
    if max(L) >= 3: out.append('smoke')
    if any(wet(x) and x['code'] >= 95 for x in hrs[1:]): out.append('storm')
    if L[0] >= 2 and max(L) <= L[0] and L[0] - min(L) >= 2: out.append('clearing')   # only once the peak is behind us (1 Jan 2027: it said 'lifting' at dawn with the worst hour still to come)
    last3 = past[-3:]
    if any(wet(x) for x in hrs[1:]) and not wet(hrs[0]) and len(last3) == 3 and not any(p.get('rainy') for p in last3): out.append('rain')
    return [k for k in KINDS if k in out]


def choose(kinds, past, today):
    """One reel a day, never the same kind two days running."""
    if any(p.get('date') == today and p.get('chosen') for p in past): return None
    y = (datetime.fromisoformat(today) - timedelta(days=1)).date().isoformat()
    ykind = next((p.get('chosen') for p in reversed(past) if p.get('date') == y and p.get('chosen')), None)
    return next((k for k in kinds if k != ykind), None)


def when(hrs, i, lang):
    """'around 18:00', and 'tomorrow' with it when that hour is past midnight."""
    nxt = datetime.fromtimestamp(hrs[i]['t'] / 1000, BKK).date() != datetime.fromtimestamp(hrs[0]['t'] / 1000, BKK).date(); t = f"{hrs[i]['hr']:02d}:00"
    return ('พรุ่งนี้ราว ' if nxt else 'ราว ') + t + ' น.' if lang == 'th' else 'around ' + t + (' tomorrow' if nxt else '')


def moment(kind, hrs):
    """The hour a story turns on: the peak for smoke, the first storm hour, the first wet hour. None for the others."""
    if kind == 'smoke': return max(range(len(hrs)), key=lambda i: hrs[i]['pm'])
    if kind == 'storm': return next(i for i, x in enumerate(hrs) if i and wet(x) and x['code'] >= 95)
    if kind == 'rain': return next(i for i, x in enumerate(hrs) if i and wet(x))


# Draft wording, English and Thai. Not approved yet: the owner approves it once before anything goes live.
HEAD = {'en': {'smoke': 'Smoke ahead · peaks {w}', 'storm': 'Thunderstorm {w}', 'clearing': 'The smoke is lifting', 'rain': 'Rain is back · {w}', 'forced': 'The next 24 hours', 'sub': 'Chiang Rai', 'end': 'Free · updated every hour'},
        'th': {'smoke': 'ฝุ่นควันกำลังมา · สูงสุด{w}', 'storm': 'พายุฝนฟ้าคะนอง {w}', 'clearing': 'ฝุ่นควันกำลังจางลง', 'rain': 'ฝนกลับมาแล้ว · {w}', 'forced': '24 ชั่วโมงข้างหน้า', 'sub': 'เชียงราย', 'end': 'ใช้ฟรี · อัปเดตทุกชั่วโมง'}}
POST_WORDS = {'en': {'smoke': 'Smoke ahead in Chiang Rai: the air is forecast to peak {w}. The next 24 hours, hour by hour: chiangraitoday.org',
                     'storm': 'Thunderstorm on the way {w} in Chiang Rai. The next 24 hours, hour by hour: chiangraitoday.org',
                     'clearing': 'The smoke is forecast to lift over Chiang Rai. The next 24 hours, hour by hour: chiangraitoday.org',
                     'rain': 'Rain is back {w} in Chiang Rai, after dry days. The next 24 hours, hour by hour: chiangraitoday.org', 'forced': '(a test run: no story today)'},
              'th': {'smoke': 'ฝุ่นควันกำลังมาที่เชียงราย คาดว่าสูงสุด{w} ดูพยากรณ์ 24 ชั่วโมงข้างหน้าแบบรายชั่วโมงได้ที่ chiangraitoday.org',
                     'storm': 'พายุฝนฟ้าคะนองกำลังมา {w} ที่เชียงราย ดูพยากรณ์ 24 ชั่วโมงข้างหน้าแบบรายชั่วโมงได้ที่ chiangraitoday.org',
                     'clearing': 'คาดว่าฝุ่นควันที่เชียงรายจะจางลง ดูพยากรณ์ 24 ชั่วโมงข้างหน้าแบบรายชั่วโมงได้ที่ chiangraitoday.org',
                     'rain': 'ฝนกลับมาแล้ว {w} ที่เชียงราย หลังจากแห้งมาหลายวัน ดูพยากรณ์ 24 ชั่วโมงข้างหน้าแบบรายชั่วโมงได้ที่ chiangraitoday.org', 'forced': '(ทดสอบ: วันนี้ไม่มีเรื่องเด่น)'}}


def words(table, kind, hrs, lang):
    i = moment(kind, hrs); return table[lang][kind].format(w=when(hrs, i, lang) if i is not None else '')


def selftest():
    h = lambda pm=20, pp=0, code=1: dict(pm=pm, pp=pp, code=code, hr=6)
    calm = [h() for _ in range(25)]; dry3 = [dict(date=f'2026-01-0{i}', rainy=False) for i in (1, 2, 3)]
    assert stories(calm, dry3) == []
    assert stories([h(40)] * 25, dry3) == []                                               # an orange day is not a story
    assert stories([h(20)] * 10 + [h(60)] * 15, dry3) == ['smoke']
    assert stories([h()] * 5 + [h(pp=80, code=95)] + [h()] * 19, dry3) == ['storm', 'rain']
    assert stories([h()] * 5 + [h(pp=80, code=61)] + [h()] * 19, dry3) == ['rain']
    assert stories([h()] * 5 + [h(pp=80, code=61)] + [h()] * 19, dry3[:2]) == []               # no three logged dry mornings yet: not claimed
    assert stories([h()] * 5 + [h(pp=80, code=61)] + [h()] * 19, dry3[:2] + [dict(rainy=True)]) == []
    assert stories([h()] * 5 + [h(pp=40, code=61)] + [h()] * 19, dry3) == []                   # under 50%: the picture draws no rain
    assert stories([h(70)] * 6 + [h(30)] * 19, dry3) == ['smoke', 'clearing']                   # red, then two levels down
    assert stories([h(40)] * 6 + [h(5)] * 19, dry3) == ['clearing']
    assert stories([h(40)] * 6 + [h(20)] * 19, dry3) == []                                      # one level down is not a story
    assert stories([h(30)] * 6 + [h(70)] * 6 + [h(5)] * 13, dry3) == ['smoke']                  # the worst hour is still ahead: not 'lifting'
    assert stories([h(40)] * 3 + [h(70)] * 3 + [h(5)] * 19, dry3) == ['smoke']
    assert choose(['smoke'], [dict(date='2026-01-04', chosen='smoke')], '2026-01-05') is None    # not the same kind two days running
    assert choose(['smoke', 'clearing'], [dict(date='2026-01-04', chosen='smoke')], '2026-01-05') == 'clearing'
    assert choose(['smoke'], [dict(date='2026-01-03', chosen='smoke')], '2026-01-05') == 'smoke'
    assert choose(['smoke'], [dict(date='2026-01-05', chosen='smoke')], '2026-01-05') is None    # one a day
    assert choose([], [], '2026-01-05') is None
    t0 = int(datetime(2026, 1, 5, 6, tzinfo=BKK).timestamp() * 1000); day = [dict(pm=20 + (150 if i == 13 else 0), pp=90 if i == 20 else 0, code=95 if i == 20 else 1, hr=(6 + i) % 24, t=t0 + i * 3600000) for i in range(25)]
    assert words(HEAD, 'smoke', day, 'en') == 'Smoke ahead · peaks around 19:00' and words(HEAD, 'smoke', day, 'th') == 'ฝุ่นควันกำลังมา · สูงสุดราว 19:00 น.'
    assert words(HEAD, 'storm', day, 'en') == 'Thunderstorm around 02:00 tomorrow' and words(HEAD, 'storm', day, 'th') == 'พายุฝนฟ้าคะนอง พรุ่งนี้ราว 02:00 น.'
    assert words(HEAD, 'clearing', day, 'en') == 'The smoke is lifting' and '{' not in words(POST_WORDS, 'rain', day, 'th') + words(POST_WORDS, 'forced', day, 'en')
    print('reel selftest: all 21 checks right')


STUB = '''(()=>{let q=new Map(),id=0;window.requestAnimationFrame=f=>{q.set(++id,f);return id};window.cancelAnimationFrame=i=>q.delete(i);
 window.__tick=ts=>{const c=[...q.values()];q.clear();c.forEach(f=>f(ts))}})()'''
READ = '''()=>{const t0=Math.floor(Date.now()/36e5)*36e5,o=[];for(let h=0;h<=24;h++){const k=new Date(t0+h*36e5+252e5).toISOString().slice(0,13)+":00",w=WX[k]||{},i=D.wx.time.indexOf(k);
  o.push({t:t0+h*36e5,hr:+k.slice(11,13),pm:AQ[k],pp:w.p,code:w.c,ws:D.wx.ws&&i>=0?D.wx.ws[i]:null})}
  const b=document.querySelector('#fcB'),r=b?b.getBoundingClientRect():null;return {hours:o,gen:D.gen,btn:r?[r.left+r.width/2,r.top+r.height/2]:null,now:Date.now()}}'''
STEP = '''([t,tap,x,y])=>{document.getAnimations().forEach(a=>{try{if(a.effect&&a.effect.target&&a.effect.target.closest('#scene')){a.pause();a.currentTime=t}}catch(e){}});
  let d=document.querySelector('.tapdot');if(tap>0){if(!d){d=document.createElement('i');d.className='tapdot';document.body.appendChild(d)}d.style.left=x+'px';d.style.top=y+'px';d.style.opacity=tap}else if(d)d.remove();
  const S=document.querySelector('#say'),c=document.querySelector('#fcH');return [S.classList.contains('fc'),document.querySelector('#say .k').textContent,c&&c.classList.contains('on')?c.innerText.replace(/\\n+/g,' | '):'']}'''
CSS = ('#say .acts{visibility:hidden!important}'       # the site's buttons mean nothing in a video: hidden for the whole reel, so the cards sit on open sky
       '#say .spot{display:none!important}'             # the fires and sun mark of the first screen (31 Dec 2026) sits where the headline card is drawn: not in the video
       '.crend{opacity:0}.crend div{font-size:33px!important}.crend p{text-transform:none!important;letter-spacing:0!important;margin:8px 0 0!important;font-size:15px!important}'
       '.crhead{position:fixed;left:18px;right:18px;top:392px;z-index:98;box-sizing:border-box;padding:18px 20px 19px;border-radius:22px;background:rgba(12,24,38,.92);color:#fff;box-shadow:0 14px 40px rgba(8,16,28,.4);pointer-events:none}'
       '.crhead div{font:700 31px/1.18 var(--f-d);letter-spacing:-.01em}.crhead p{margin:0 0 7px;font:600 14px/1 var(--f-b);letter-spacing:.06em;text-transform:uppercase;opacity:.8}'
       '.tapdot{position:fixed;width:54px;height:54px;border-radius:50%;background:rgba(255,255,255,.5);box-shadow:0 0 0 2px rgba(16,32,47,.3);z-index:99;pointer-events:none;transform:translate(-50%,-50%)}')


async def open_page(p, lang='en'):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])           # the Chrome already on the machine; nothing is downloaded
    pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=SC)
    await pg.add_init_script(STUB); await pg.add_init_script("try{localStorage.setItem('skipgc','t');localStorage.setItem('cr-scale','%s')}catch(e){}" % ('th' if lang == 'th' else 'us'))   # English in US AQI, Thai in PM2.5 and Thailand's colours
    await pg.goto(URL + '?film=1#' + lang, wait_until='load'); await pg.wait_for_timeout(3000)
    return b, pg


async def film(pg, info, out, head, sub_, end_):
    """Show the headline, press 24h and record until the page is back to now. Returns the sound states and the captions the page showed."""
    import mix
    hrs = info['hours']
    def st(h):
        x = hrs[h]; s, r = mix.sun(x['t']); return dict(sun=s, rising=r, wind=x['ws'] or 0, rain=(2 if x['code'] >= 63 else 1) if wet(x) else 0, storm=bool(wet(x) and x['code'] >= 95), pm=x['pm'] or 0)
    now = st(0); s, r = mix.sun(info['now']); now.update(sun=s, rising=r); states = [(0, now), (PRE, now)]
    await pg.add_style_tag(content=CSS)
    await pg.evaluate("([h,s,x])=>{const d=document.createElement('div');d.className='crhead';d.innerHTML='<p></p><div></div>';d.firstChild.textContent=s;d.lastChild.textContent=h;document.body.appendChild(d);const e=document.createElement('div');e.className='crhead crend';e.innerHTML='<div></div><p></p>';e.firstChild.textContent='chiangraitoday.org';e.lastChild.textContent=x;document.body.appendChild(e);let lo=0;document.querySelectorAll('#say>*').forEach(n=>{const r=n.getBoundingClientRect();if(r.height&&getComputedStyle(n).visibility!='hidden'&&!n.classList.contains('fch'))lo=Math.max(lo,r.bottom)});d.style.top=e.style.top=Math.max(392,Math.min(lo+22,470))+'px'}", [head, sub_, end_])  # the cards sit a clear gap below the words, however many lines those take
    ff = subprocess.Popen([mix.ffmpeg(), '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=1080:1920', '-c:v', 'libx264', '-crf', '20',
                           '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), out], stdin=subprocess.PIPE)
    j = 0; clicked = False; hour = 0; lastk = None; end = None; caps = []; lastc = ''
    while True:
        vt = j / FPS
        if not clicked and vt >= PRE: await pg.evaluate("document.querySelector('#fcB').click()"); clicked = True
        await pg.evaluate("ts=>__tick(ts)", 1000 + vt * 1000)
        await pg.evaluate("([o,z])=>{const d=document.querySelector('.crhead'),e=document.querySelector('.crend');d.style.opacity=o;d.style.transform='translateY('+((1-o)*-10).toFixed(1)+'px)';e.style.opacity=z;e.style.transform='translateY('+((1-z)*10).toFixed(1)+'px)'}",
                          [max(0.0, min(1.0, (PRE - 0.25 - vt) / 0.3)), 0.0 if end is None else max(0.0, min(1.0, (vt - end - 0.15) / 0.3))])   # the headline holds, then lifts away just before the press; the site's address closes the reel
        on, k, c = await pg.evaluate(STEP, [vt * 1000, max(0, 1 - abs(vt - PRE + 0.12) / 0.3), info['btn'][0], info['btn'][1]])
        if clicked and on and k != lastk:
            if lastk is not None: hour += 1; states.append((vt, st(min(hour, 24))))
            lastk = k
        if c and c != lastc: caps.append(c)
        lastc = c
        if clicked and not on and end is None and vt > PRE + 1: end = vt; states.append((vt, now))
        ff.stdin.write(await pg.screenshot(type='jpeg', quality=92)); j += 1
        if (end is not None and vt >= end + POST) or vt > 45: break
    ff.stdin.close()
    if ff.wait() != 0: raise RuntimeError('the video did not encode')
    total = j / FPS; states.append((total, now))
    if hour < 20 or end is None: raise RuntimeError(f'the playback did not run through ({hour} hours seen)')
    return states, total, caps


def send(path, text):
    """The video to the owner's private chat. True if Telegram took it."""
    if os.environ.get('REEL_DRY') == '1': print('reel (dry), would send:', text); return True
    import urllib.request, uuid
    from alert import tg_token
    tok, me = tg_token(os.environ.get('TELEGRAM_TOKEN', '')), os.environ.get('TG_ME', '').strip()
    if not tok or not me: print('reel: no token or chat, nothing sent'); return False
    bd = uuid.uuid4().hex; parts = []
    for k, v in (('chat_id', me), ('caption', text[:1000].encode('utf-8').decode('utf-8', 'ignore')), ('supports_streaming', 'true'), ('width', '1080'), ('height', '1920')):
        parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode('utf-8'))
    parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="video"; filename="reel.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode() + open(path, 'rb').read() + b'\r\n')
    parts.append(f'--{bd}--\r\n'.encode())
    req = urllib.request.Request(f'https://api.telegram.org/bot{tok}/sendVideo', data=b''.join(parts), method='POST', headers={'Content-Type': 'multipart/form-data; boundary=' + bd})
    try:
        ok = json.load(urllib.request.urlopen(req, timeout=120)).get('ok'); print('reel: sent to the owner' if ok else 'reel: Telegram refused'); return bool(ok)
    except Exception as e:
        print('reel: sending failed,', type(e).__name__); return False


async def main():
    from playwright.async_api import async_playwright
    import mix
    today = datetime.now(BKK).date().isoformat(); force = os.environ.get('REEL_FORCE') == '1'
    past = [json.loads(l) for l in open(LOG).read().splitlines() if l.strip()] if os.path.exists(LOG) else []
    if not force and any(q.get('date') == today for q in past): print('reel: already ran today'); return      # the timer may start it more than once a morning (31 Dec 2026): the first run counts
    rec = dict(date=today, at=datetime.now(BKK).isoformat(timespec='minutes'), mode='practice')
    err = None
    try:
        async with async_playwright() as p:
            b, pg = await open_page(p)
            try:
                info = await pg.evaluate(READ); hrs = info['hours']
                age = (datetime.now(timezone.utc) - datetime.fromisoformat(info['gen'])).total_seconds() / 3600
                ok = info['btn'] and all(x['pm'] is not None and x['code'] is not None for x in hrs) and age < 3
                rec.update(page_age_h=round(age, 1), rainy=any(wet(x) for x in hrs if x['code'] is not None), peak=max((x['pm'] or 0) for x in hrs))
                if not ok: rec.update(skipped='the page is old, or has no full 24 hours to play'); kinds, kind = [], None
                else: kinds = stories(hrs, [q for q in past if q.get('date') != today]); kind = choose(kinds, past, today); rec.update(kinds=kinds)
                if ok and force and not kind: kind = kinds[0] if kinds else 'forced'
                if kind:
                    rec.update(chosen=None if kind == 'forced' else kind, forced=force or None, sent={})
                    for lang in ('en', 'th'):                                   # one reel in each language; the Thai one opens the Thai page afresh
                        if lang != 'en': await b.close(); b, pg = await open_page(p, lang); info = await pg.evaluate(READ)
                        tmp = tempfile.mkdtemp(); v, a, out = (os.path.join(tmp, n) for n in ('video.mp4', 'sound.wav', 'reel.mp4'))
                        states, total, caps = await film(pg, info, v, words(HEAD, kind, hrs, lang), HEAD[lang]['sub'], HEAD[lang]['end'])
                        used = mix.mix(states, total, a)
                        subprocess.run([mix.ffmpeg(), '-y', '-loglevel', 'error', '-i', v, '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
                        post = words(POST_WORDS, kind, hrs, lang)
                        text = (f"Reel practice, {today}, {'English' if lang == 'en' else 'Thai'}. NOT posted anywhere.\nStory: {kind}" + (f" (also: {', '.join(k for k in kinds if k != kind)})" if len(kinds) > 1 else '') +
                                f"\nHeadline: {words(HEAD, kind, hrs, lang)}\nOn screen: {'; '.join(caps) or 'no captions'}\nDraft words for the post: {post}")
                        rec['sent'][lang] = send(out, text); rec[lang] = dict(headline=words(HEAD, kind, hrs, lang), seconds=round(total, 1), captions=caps, sounds=sorted(used), words=post)
                        print('reel:', lang, kind, round(total, 1), 's,', os.path.getsize(out) // 1024, 'KB, captions', caps)
                        if os.environ.get('REEL_KEEP'): os.replace(out, os.environ['REEL_KEEP'].replace('.mp4', f'-{lang}.mp4'))
                else: print('reel: no story today', kinds, rec.get('skipped', ''))
            finally:
                await b.close()
    except Exception as e:                                            # a run that fails still writes its line (31 Dec 2026, review): without it every timer slot until 10:00 started the reel again
        err = e; rec['error'] = (type(e).__name__ + ' ' + str(e))[:160]
    rec = {k: v for k, v in rec.items() if v is not None}
    if os.environ.get('REEL_DRY') != '1' or os.environ.get('REEL_LOG') == '1':
        os.makedirs(os.path.dirname(LOG), exist_ok=True); open(LOG, 'a').write(json.dumps(rec, ensure_ascii=False) + '\n')
    print('reel log:', json.dumps(rec, ensure_ascii=False)[:600])
    if err: raise err


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']: selftest()
    else:
        try: asyncio.run(main())
        except Exception as e: print('reel: stopped,', type(e).__name__, str(e)[:200]); sys.exit(1)
