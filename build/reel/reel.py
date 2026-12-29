"""The morning forecast reel, PRACTICE RUN (29 Dec 2026). Posts nothing anywhere.

Once a morning (.github/workflows/reel.yml) it opens the live page, reads the next 24 hours the page itself would play, and decides
whether the day has a story. If it has, it presses the page's own 24h button, films the playback frame by frame (1080x1920, 30 a second),
mixes the sound from kit/ by recipe.json (mix.py), and sends the video to the owner's private Telegram chat (secret TG_ME, the same chat
as the evening notes) with what it would have posted. On a day without a story it films nothing and says nothing.
Every run adds one line to data/reel_log.jsonl, also on quiet days, so the two weeks of practice can be read back.

A story, agreed with the owner on 29 Dec 2026 (US AQI levels, the next 24 hours):
  smoke     the air reaches red (Unhealthy) or worse
  storm     a thunderstorm in an hour the picture draws rain
  clearing  the air is orange or worse and later falls two levels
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
W, H, SC, FPS, PRE, POST = 432, 768, 2.5, 30, 1.2, 1.3
BAND = ['Good', 'Moderate', 'Unhealthy for sensitive groups', 'Unhealthy', 'Very unhealthy', 'Hazardous']
KINDS = ['smoke', 'storm', 'clearing', 'rain']                      # the order they are tried in


def lvl(pm): return sum(pm > x for x in (9.0, 35.4, 55.4, 125.4, 225.4))
def wet(x): return (x.get('pp') or 0) >= 50 and (x.get('code') or 0) >= 51


def stories(hrs, past):
    """Which kinds of story the next 24 hours hold. hrs: 25 hours {pm, pp, code}; past: earlier log lines, newest last."""
    L = [lvl(x['pm']) for x in hrs]; out = []
    if max(L) >= 3: out.append('smoke')
    if any(wet(x) and x['code'] >= 95 for x in hrs[1:]): out.append('storm')
    if any(L[i] >= 2 and L[i] - min(L[i:]) >= 2 for i in range(len(L))): out.append('clearing')
    last3 = past[-3:]
    if any(wet(x) for x in hrs[1:]) and not wet(hrs[0]) and len(last3) == 3 and not any(p.get('rainy') for p in last3): out.append('rain')
    return [k for k in KINDS if k in out]


def choose(kinds, past, today):
    """One reel a day, never the same kind two days running."""
    if any(p.get('date') == today and p.get('chosen') for p in past): return None
    y = (datetime.fromisoformat(today) - timedelta(days=1)).date().isoformat()
    ykind = next((p.get('chosen') for p in reversed(past) if p.get('date') == y and p.get('chosen')), None)
    return next((k for k in kinds if k != ykind), None)


def caption(kind, hrs):
    """Draft words for the post (English). Not approved yet: the owner approves the wording once before anything goes live."""
    L = [lvl(x['pm']) for x in hrs]; pk = max(range(len(hrs)), key=lambda i: hrs[i]['pm']); t = lambda i: f"{hrs[i]['hr']:02d}:00"
    if kind == 'smoke': return f"Smoke ahead in Chiang Rai: the air reaches {BAND[L[pk]].lower()} around {t(pk)}. The next 24 hours, hour by hour. chiangraitoday.org"
    if kind == 'storm': i = next(i for i, x in enumerate(hrs) if i and wet(x) and x['code'] >= 95); return f"Thunderstorm on the way: around {t(i)} in Chiang Rai. The next 24 hours, hour by hour. chiangraitoday.org"
    if kind == 'clearing': return "The smoke is forecast to lift over Chiang Rai. Watch the next 24 hours, hour by hour. chiangraitoday.org"
    i = next(i for i, x in enumerate(hrs) if i and wet(x)); return f"Rain is back: around {t(i)} in Chiang Rai, after dry days. The next 24 hours, hour by hour. chiangraitoday.org"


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
    assert choose(['smoke'], [dict(date='2026-01-04', chosen='smoke')], '2026-01-05') is None    # not the same kind two days running
    assert choose(['smoke', 'clearing'], [dict(date='2026-01-04', chosen='smoke')], '2026-01-05') == 'clearing'
    assert choose(['smoke'], [dict(date='2026-01-03', chosen='smoke')], '2026-01-05') == 'smoke'
    assert choose(['smoke'], [dict(date='2026-01-05', chosen='smoke')], '2026-01-05') is None    # one a day
    assert choose([], [], '2026-01-05') is None
    print('reel selftest: all 16 checks right')


STUB = '''(()=>{let q=new Map(),id=0;window.requestAnimationFrame=f=>{q.set(++id,f);return id};window.cancelAnimationFrame=i=>q.delete(i);
 window.__tick=ts=>{const c=[...q.values()];q.clear();c.forEach(f=>f(ts))}})()'''
READ = '''()=>{const t0=Math.floor(Date.now()/36e5)*36e5,o=[];for(let h=0;h<=24;h++){const k=new Date(t0+h*36e5+252e5).toISOString().slice(0,13)+":00",w=WX[k]||{},i=D.wx.time.indexOf(k);
  o.push({t:t0+h*36e5,hr:+k.slice(11,13),pm:AQ[k],pp:w.p,code:w.c,ws:D.wx.ws&&i>=0?D.wx.ws[i]:null})}
  const b=document.querySelector('#fcB'),r=b?b.getBoundingClientRect():null;return {hours:o,gen:D.gen,btn:r?[r.left+r.width/2,r.top+r.height/2]:null,now:Date.now()}}'''
STEP = '''([t,tap,x,y])=>{document.getAnimations().forEach(a=>{try{if(a.effect&&a.effect.target&&a.effect.target.closest('#scene')){a.pause();a.currentTime=t}}catch(e){}});
  let d=document.querySelector('.tapdot');if(tap>0){if(!d){d=document.createElement('i');d.className='tapdot';document.body.appendChild(d)}d.style.left=x+'px';d.style.top=y+'px';d.style.opacity=tap}else if(d)d.remove();
  const S=document.querySelector('#say'),c=document.querySelector('#fcH');return [S.classList.contains('fc'),document.querySelector('#say .k').textContent,c&&c.classList.contains('on')?c.innerText.replace(/\\n+/g,' | '):'']}'''
CSS = '.tapdot{position:fixed;width:54px;height:54px;border-radius:50%;background:rgba(255,255,255,.5);box-shadow:0 0 0 2px rgba(16,32,47,.3);z-index:99;pointer-events:none;transform:translate(-50%,-50%)}'


async def open_page(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])           # the Chrome already on the machine; nothing is downloaded
    pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=SC)
    await pg.add_init_script(STUB); await pg.goto(URL + '#en', wait_until='load'); await pg.wait_for_timeout(3000)
    return b, pg


async def film(pg, info, out):
    """Press 24h and record until the page is back to now. Returns the sound states and the captions the page showed."""
    import mix
    hrs = info['hours']
    def st(h):
        x = hrs[h]; s, r = mix.sun(x['t']); return dict(sun=s, rising=r, wind=x['ws'] or 0, rain=(2 if x['code'] >= 63 else 1) if wet(x) else 0, storm=bool(wet(x) and x['code'] >= 95), pm=x['pm'] or 0)
    now = st(0); s, r = mix.sun(info['now']); now.update(sun=s, rising=r); states = [(0, now), (PRE, now)]
    await pg.add_style_tag(content=CSS)
    ff = subprocess.Popen([mix.ffmpeg(), '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=1080:1920', '-c:v', 'libx264', '-crf', '20',
                           '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), out], stdin=subprocess.PIPE)
    j = 0; clicked = False; hour = 0; lastk = None; end = None; caps = []; lastc = ''
    while True:
        vt = j / FPS
        if not clicked and vt >= PRE: await pg.evaluate("document.querySelector('#fcB').click()"); clicked = True
        await pg.evaluate("ts=>__tick(ts)", 1000 + vt * 1000)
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
    for k, v in (('chat_id', me), ('caption', text[:1000]), ('supports_streaming', 'true'), ('width', '1080'), ('height', '1920')):
        parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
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
    rec = dict(date=today, at=datetime.now(BKK).isoformat(timespec='minutes'), mode='practice')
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
                tmp = tempfile.mkdtemp(); v, a, out = (os.path.join(tmp, n) for n in ('video.mp4', 'sound.wav', 'reel.mp4'))
                states, total, caps = await film(pg, info, v)
                used = mix.mix(states, total, a)
                subprocess.run([mix.ffmpeg(), '-y', '-loglevel', 'error', '-i', v, '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
                words = caption(kind, hrs) if kind != 'forced' else '(a test run: no story today)'
                text = (f"Reel practice, {today}. NOT posted anywhere.\nStory: {kind}" + (f" (also: {', '.join(k for k in kinds if k != kind)})" if len(kinds) > 1 else '') +
                        f"\nOn screen: {'; '.join(caps) or 'no captions'}\nDraft words for the post: {words}")
                rec.update(chosen=None if kind == 'forced' else kind, forced=force or None, seconds=round(total, 1), captions=caps, sounds=sorted(used), words=words, sent=send(out, text))
                print('reel:', kind, round(total, 1), 's,', os.path.getsize(out) // 1024, 'KB, captions', caps)
                if os.environ.get('REEL_KEEP'): os.replace(out, os.environ['REEL_KEEP'])
            else: print('reel: no story today', kinds, rec.get('skipped', ''))
        finally:
            await b.close()
    rec = {k: v for k, v in rec.items() if v is not None}
    if os.environ.get('REEL_DRY') != '1' or os.environ.get('REEL_LOG') == '1':
        os.makedirs(os.path.dirname(LOG), exist_ok=True); open(LOG, 'a').write(json.dumps(rec, ensure_ascii=False) + '\n')
    print('reel log:', json.dumps(rec, ensure_ascii=False)[:600])


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']: selftest()
    else:
        try: asyncio.run(main())
        except Exception as e: print('reel: stopped,', type(e).__name__, str(e)[:200]); sys.exit(1)
