"""Wrap the built page (index.html, written for a host that adds its own document shell) into a full web page in ../_site."""
import os, json, re
os.chdir(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open('../site.json'))
s = open('index.html').read()
i = s.index('<div class="wrap">'); head, body = s[:i], s[i:]
head = re.sub(r'<meta name="claude:[^>]*>\n?', '', head)
desc = "ฝุ่น PM2.5 จุดความร้อน สภาพอากาศ ระดับน้ำ และแผ่นดินไหวในเชียงราย รวมในหน้าเดียว ใช้ฟรี · Air quality (AQI, PM2.5), smoke, fires, weather, rivers and earthquakes for Chiang Rai. Free, no ads."
icon = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 512 512'%3E%3CclipPath id='c'%3E%3Crect width='512' height='512' rx='112'/%3E%3C/clipPath%3E%3Cg clip-path='url(%23c)'%3E%3Cdefs%3E%3ClinearGradient id='s' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%233E9BD6'/%3E%3Cstop offset='.75' stop-color='%23E3F3F6'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='512' height='512' fill='url(%23s)'/%3E%3Ccircle cx='416' cy='206' r='54' fill='%23FFC23D'/%3E%3Cpath d='M0 330L58 286L104 312L176 246L300 330L396 290L436 256L470 280L512 250V512H0Z' fill='%238DBBD0'/%3E%3Cpath d='M0 420L40 372L92 344L134 306L172 288L222 226L262 200L352 104L346 150L366 196L356 236L388 288L430 318L452 346L512 372V512H0Z' fill='%234E9A63'/%3E%3Cpath d='M352 104L346 150L366 196L356 236L388 288L430 318L452 346L512 372V430H236L286 340L270 288L306 236L300 180Z' fill='%232B6170'/%3E%3Cpath d='M352 104L346 150L366 196L356 236L388 288L430 318L452 346L512 372V430H400L352 330L322 282L334 214L322 168Z' fill='%231C4957'/%3E%3Cpath d='M0 396C110 356 214 366 300 386C380 404 450 398 512 384V512H0Z' fill='%2317434A'/%3E%3Cpath d='M300 396C214 402 196 420 252 434C330 452 326 474 196 512H372C424 482 420 458 340 440C288 428 300 410 352 401Z' fill='%239BD6EC'/%3E%3C/g%3E%3C/svg%3E"   # 26 Dec 2026: Phu Chi Fa's slope and cliff, the sunrise and the Kok River (drawn by launch/logo.py in the lab repo). No temples in the logo, ever.
code = re.sub(r'[^a-z0-9-]', '', str(cfg.get('goatcounter') or '').lower())   # visit counter, off when empty
gc = f'<script data-goatcounter="https://{code}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>' if code else ''
fb = str(cfg.get('feedback') or '')
fb = f'<meta name="crt-feedback" content="{fb}">' if re.fullmatch(r'https://[A-Za-z0-9./?=&_%-]+', fb) else ''          # feedback form link, off when empty
img = cfg['url'] + 'share.png?v=dawn1' if os.path.exists('../assets/share.png') else ''   # change v when the picture changes, so chat apps fetch it again
# Home screen: icons and a manifest, so the page can be added to a phone's home screen and open like an app. No offline copy: old air data is worse than none.
home = all(os.path.exists(f'../assets/icon-{n}.png') for n in (180, 192, 512))
app = '<link rel="apple-touch-icon" href="/icon-180.png?v=3"><link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#E8EEEC"><meta name="apple-mobile-web-app-title" content="Chiang Rai"><meta name="mobile-web-app-capable" content="yes">' if home else ''
og = f'<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">' if img else ''
# Two front pages, one page (24 Dec 2026): / and /th/ carry the same body; only the title, description, address and default language differ,
# so search engines can show each language. / keeps following the phone's language, as before.
FRONT = {
 'en': ("Chiang Rai air quality today: PM2.5, AQI, weather and fires · Chiang Rai Today", "Air quality (AQI, PM2.5), smoke, fires, weather, rivers and earthquakes for Chiang Rai on one page, updated through the day. Free, no ads."),
 'th': ("ฝุ่น PM2.5 เชียงรายวันนี้ สภาพอากาศ และจุดความร้อน · เชียงรายวันนี้", "ฝุ่น PM2.5 จุดความร้อน สภาพอากาศ ระดับน้ำ และแผ่นดินไหวในเชียงราย รวมในหน้าเดียว อัปเดตตลอดวัน ใช้ฟรี ไม่มีโฆษณา")}
def front(g):
  title, desc = FRONT[g]; url = cfg['url'] + ('th/' if g == 'th' else '')
  head_ = re.sub(r'<title>.*?</title>', lambda m: f'<title>{title}</title>', head, count=1, flags=re.S)
  return f'''<!doctype html>
<html{' lang="th"' if g == 'th' else ''}>
<head>
<meta charset="utf-8">
<script>/* The html tag carries no language on purpose: this sets it before anything loads, so browsers do not offer to "translate" English as if it were Thai. Say the page's real language before it loads, so browsers do not offer to "translate" English as if it were Thai. Same rule as the page: #th or #en, then the saved choice, then the phone. */try{{var h=location.hash.slice(1).toLowerCase(),s=null;try{{s=localStorage.getItem("cr-lang")}}catch(e){{}}if(/^\\/th\\/?$/.test(location.pathname))s="th";document.documentElement.lang=(h==="th"||h==="en")?h:(s==="th"||s==="en")?s:((navigator.language||"").toLowerCase().indexOf("th")===0?"th":"en")}}catch(e){{}}</script>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="description" content="{desc}">
{'' if cfg.get('index') else '<meta name="robots" content="noindex">'}
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{cfg['url']}"><link rel="alternate" hreflang="th" href="{cfg['url']}th/"><link rel="alternate" hreflang="x-default" href="{cfg['url']}">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "Chiang Rai Today", "alternateName": ["เชียงรายวันนี้", "chiangraitoday.org"], "url": cfg["url"], "inLanguage": ["th", "en"]}, ensure_ascii=False)}</script>
<meta property="og:title" content="Chiang Rai Today · เชียงรายวันนี้">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
{og}
{fb}
<link rel="icon" href="{icon}">
{app}
{gc}
<style>:root{{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
{head_.strip()}
</head>
<body>
{put(g).strip()}
</body>
</html>
'''
try:      # today's air in plain text inside the first section: search engines, AI assistants and phones without scripts see it; the page replaces it when its script runs (24 Dec 2026)
    import plain
    D_ = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    assert body.count('<section class="hero" id="hero"></section>') == 1; put = lambda g: body.replace('<section class="hero" id="hero"></section>', '<section class="hero" id="hero">' + plain.block(D_, g) + '</section>', 1)
except Exception as x: put = lambda g, b=body: b; print('plain text skipped:', type(x).__name__, x)
doc = front('en')
os.makedirs('../_site/th', exist_ok=True)
open('../_site/index.html', 'w').write(doc)
open('../_site/th/index.html', 'w').write(front('th'))
try:                                     # today's Facebook post text and picture link, for Make.com to read each morning (19 Dec 2026); never stops the build
    import fb_post
    _now = fb_post.datetime.now(fb_post.BKK); _img, _cap = fb_post.post_text(_now, cfg['url'])
    _day, _held = _now.strftime('%Y-%m-%d'), None
    try:                                 # fail safe (22 Dec 2026): if the city reading or the forecast is over 6 hours old, the card's numbers are old,
        _h = json.load(open('health.json'))['src']                  # so hold the post: Make.com's "only today's card" filter then skips it and
        for _n in ('city station', 'weather and air forecast'):     # its fallback sends the owner the "card not today" Telegram note
            _a = (_h.get(_n) or {}).get('at')
            _age = (_now - fb_post.datetime.fromisoformat(_a)).total_seconds() / 3600 if _a else 99
            if _age > 6: _held = f'{_n} is {_age:.0f} hours old'
    except Exception as e:
        _held = f'freshness not readable ({type(e).__name__})'
    if _held: print('fb_today.json: post held,', _held)
    if cfg.get('fb_daily') == 'pair': _held = 'moved: the daily post goes out as two pictures (daily_post.py); this one-picture scenario can be switched off'   # 30 Dec 2026: the old Make scenario must not post a second picture
    json.dump({'date': ('moved' if cfg.get('fb_daily') == 'pair' else 'held') if _held else _day, 'held': _held, 'img': _img, 'caption': _cap}, open('../_site/fb_today.json', 'w'), ensure_ascii=False)
    import page_posts; page_posts.copy()      # pictures of approved one-time Page posts (24 Dec 2026)
except Exception as e: print('fb_today.json or post pictures not written:', type(e).__name__)
try:                                     # /fb: the short link in the daily Facebook caption (21 Dec 2026); forwards to the page tagged with the reader's Bangkok date
    os.makedirs('../_site/fb', exist_ok=True)
    open('../_site/fb/index.html', 'w').write('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Chiang Rai Today</title><meta name="robots" content="noindex"><link rel="canonical" href="' + cfg['url'] + '"><noscript><meta http-equiv="refresh" content="0;url=/?from=fb-daily"></noscript><script>var d=new Date(Date.now()+7*36e5).toISOString();location.replace("/?from=fb-daily-"+d.slice(5,7)+d.slice(8,10)+location.hash)</script></head><body><p><a href="/?from=fb-daily">Chiang Rai Today</a></p></body></html>\n')
except Exception as e: print('fb short link page not written:', type(e).__name__)
open('../_site/robots.txt', 'w').write('User-agent: *\n' + (f"Allow: /\nSitemap: {cfg['url']}sitemap.xml\n" if cfg.get('index') else 'Disallow: /\n'))
if cfg.get('index'): open('../_site/sitemap.xml', 'w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{cfg["url"]}</loc><changefreq>hourly</changefreq></url></urlset>\n')
open('../_site/.nojekyll', 'w').write('')
if home:
    for n in (180, 192, 512): open(f'../_site/icon-{n}.png', 'wb').write(open(f'../assets/icon-{n}.png', 'rb').read())
    json.dump({"name": "Chiang Rai Today · เชียงรายวันนี้", "short_name": "Chiang Rai", "description": desc, "start_url": "/", "scope": "/", "display": "standalone", "background_color": "#E8EEEC", "theme_color": "#E8EEEC",
               "icons": [{"src": f"/icon-{n}.png?v=3", "sizes": f"{n}x{n}", "type": "image/png", "purpose": "any maskable"} for n in (192, 512)]}, open('../_site/manifest.webmanifest', 'w'), ensure_ascii=False)
if os.path.exists('sat.jpg') and os.path.exists('sat.json'): open('../_site/sat.jpg', 'wb').write(open('sat.jpg', 'rb').read())   # the day's photo from space, shown on the fire map's Satellite view
if os.path.exists('eqmap.json'):      # the earthquake card's map outlines and strong quakes since 1976. The page carries them itself since 29 Dec 2026 (D.eqs); this file stays for old copies of the page and for og_make.py
    json.dump({'map': json.load(open('eqmap.json')), 'hist': json.load(open('eq_hist.json')) if os.path.exists('eq_hist.json') else None}, open('../_site/eq_static.json', 'w'), separators=(',', ':'))
if os.path.exists('health.json'): open('../_site/health.json', 'w').write(open('health.json').read())
for S in ('VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT'):   # raw NASA fire lists and when they were fetched: the next build reuses them if NASA does not answer (fetch.sh)
    if os.path.exists(f'f_{S}.csv') and os.path.exists(f'fat_{S}.txt'):
        os.makedirs('../_site/firms', exist_ok=True)
        open(f'../_site/firms/f_{S}.csv', 'w').write(open(f'f_{S}.csv').read()); open(f'../_site/firms/at_{S}.txt', 'w').write(open(f'fat_{S}.txt').read())
if img: open('../_site/share.png', 'wb').write(open('../assets/share.png', 'rb').read())
if os.path.isdir('../assets/fonts'):          # the two typefaces, served from our own site since 29 Dec 2026 (no request to Google; see assets/fonts/fonts.css)
    os.makedirs('../_site/fonts', exist_ok=True)
    for _f in sorted(os.listdir('../assets/fonts')): open('../_site/fonts/' + _f, 'wb').write(open('../assets/fonts/' + _f, 'rb').read())
if os.path.exists('../assets/sw.js'): open('../_site/sw.js', 'w').write(open('../assets/sw.js').read())   # phone notifications only; no offline copy
if home:                                       # the test phone's home-screen copy opens with ?push=1 (step 74)
    _m = json.load(open('../_site/manifest.webmanifest')); _m['start_url'] = '/?push=1'; json.dump(_m, open('../_site/manifest-test.webmanifest', 'w'), ensure_ascii=False)
if os.path.exists('../assets/privacy.html'):   # /privacy/, required by Meta for the app that posts the daily card to our Page
    os.makedirs('../_site/privacy', exist_ok=True); _p = open('../assets/privacy.html', encoding='utf-8').read(); _on = bool((cfg.get('push') or {}).get('on'))
    _p = re.sub(r'<!--push:(on|off)-->(.*?)<!--/push-->', lambda m: m.group(2) if (m.group(1) == 'on') == _on else '', _p, flags=re.S)      # the notification lines appear the day push.on turns true
    try:                                       # the same sky and hills as the guides; without them the page is plain
        import guides as _g; _p = _p.replace('<!--hcss-->', _g.HCSS + '.hd{--ink:#10202E}.pv{max-width:680px;margin:0 auto;padding:18px 16px 14px}.pv .top{margin:0 0 14px;font-size:14px;font-weight:600}.pv .top a{text-decoration:none}.pv h1{margin:0}main{padding-top:18px}@media (prefers-color-scheme:dark){.hd{--ink:#e6ebf0}}').replace('<!--hills-->', _g.hills())
    except Exception as x: print('privacy hills skipped:', type(x).__name__)
    open('../_site/privacy/index.html', 'w', encoding='utf-8').write(_p)
try:                                     # topic pages /<slug>/ and /th/<slug>/ for search engines; also rewrites sitemap.xml with them. Never stops the build.
    import guides; guides.main()
except Exception as x:
    print('guides skipped:', type(x).__name__, x)
try:                                     # the story page /year/ and /th/year/ (26 Dec 2026)
    import year; year.main()
except Exception as x:
    print('year story skipped:', type(x).__name__, x)
try:                                     # /next/: the next version of the first screen, not linked anywhere and not for search engines (2 Jan 2027). Same page, one more style and one more script (next.css, next.js). Never stops the build.
    import shutil
    os.makedirs('../_site/next', exist_ok=True); os.makedirs('../_site/space', exist_ok=True)
    for f in os.listdir('../assets/space'):
        if f.endswith('.jpg'): shutil.copy('../assets/space/' + f, '../_site/space/' + f)
    _sp = {'day': None, 'm': [], 'photo': None}
    if os.path.exists('space/space.json'):
        for f in os.listdir('space'): shutil.copy('space/' + f, '../_site/space/' + f)
        _sp = json.load(open('space/space.json'))
    try:                                 # every fire of the last two days inside the picture, with its time, place and size: the page shows those of the 24 hours before the hour on screen (2 Jan 2027, the owner)
        import csv, math, datetime as _dt
        _now = _dt.datetime.now(_dt.timezone.utc); _age = max((_now - _dt.datetime.fromisoformat(open(f'fat_{S}.txt').read().strip().replace('Z', '+00:00'))).total_seconds() for S in ('VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT'))
        _m = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2)); _hi, _lo = _m(21.328039415477452), _m(18.991839736004355)
        try:
            from shapely.geometry import shape, Point; _geo = {k: shape(v) for k, v in json.load(open('geo.json')).items()}
        except Exception: _geo = {}
        _tw = json.load(open('towns.json', encoding='utf-8')); _seen, _pass = {}, set()
        for S in ('VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT'):
            for r in csv.DictReader(open(f'f_{S}.csv')):
                if r.get('confidence') == 'l': continue
                t = (_dt.datetime.strptime(r['acq_date'] + r['acq_time'].zfill(4), '%Y-%m-%d%H%M') + _dt.timedelta(hours=7)).strftime('%Y-%m-%dT%H:%M'); _pass.add(t)
                la, lo, p = float(r['latitude']), float(r['longitude']), float(r['frp'] or 0); x = (lo - 99.35) / 1.4 * 100; y = ((_hi - _m(la)) / (_hi - _lo) * 3840 - 1080) / 2580 * 100
                if not (0 < x < 100 and 0 < y < 100): continue
                k = (round(la / .01), round(lo / .01), t[:13])           # the same fire in one pass counts once
                if k not in _seen or p > _seen[k][0]: _seen[k] = (p, x, y, la, lo, t)
        _f, _used = [], {}
        for p, x, y, la, lo, t in sorted(_seen.values(), reverse=True)[:1500]:
            b = min(((math.hypot((la - a) * 111.2, (lo - o) * 111.2 * math.cos(math.radians(a))), i, la - a, (lo - o) * math.cos(math.radians(a))) for i, (_, _, a, o) in enumerate(_tw)))
            c = next((k for k, g in _geo.items() if g.contains(Point(lo, la))), '') if _geo else ''
            _f.append([round(x, 1), round(y, 1), 0 if p < 5 else 1 if p < 20 else 2, _used.setdefault(b[1], len(_used)), round(b[0]) if b[0] < 10 else int(round(b[0] / 5) * 5), int(round(((math.degrees(math.atan2(b[3], b[2])) + 360) % 360) / 45)) % 8, c, t])
        if _age < 12 * 3600 and _pass: _sp['fires'] = {'p': sorted(_pass), 'f': _f, 't': [_tw[i][:2] for i in _used]}
    except Exception as x: print('next page: fires left out:', type(x).__name__, x)
    _sp.update(base='/space/base.jpg', night='/space/night.jpg', foot='/space/foot.jpg', prov=json.load(open('../assets/space/prov.json')), ground=json.load(open('../assets/space/ground.json')))
    def _skin(t):                        # one page in the new look. The pictures for shares, the cards and the morning reel (?og= ?card= ?film=) keep the look they were drawn for
        t = t.replace('</head>', '<style id="spCss">' + open('next.css', encoding='utf-8').read() + '</style><script>if(/[?&](og|card|film)=/.test(location.search)){window.spOff=1;document.getElementById("spCss").remove();document.documentElement.removeAttribute("data-theme")}</script></head>', 1)
        t = re.sub(r'<html\b', '<html data-theme="dark"', t, count=1); t = re.sub(r'(<meta name="theme-color"[^>]*content=")[^"]*', r'\g<1>#0B1B26', t)
        k = t.rindex('</body>'); return t[:k] + '<script>addEventListener("error",function(e){if(window.spOK||window.spOff||window.spBack||e.target!==window)return;window.spBack=1;/* next.js failed: back to the front page as it is */var g=function(i){return document.getElementById(i)},h=g("home"),b=g("barsHere"),t=g("tiles2"),x=g("spx"),l=g("spl"),c=g("spCss");if(c)c.remove();document.documentElement.removeAttribute("data-theme");if(b&&x&&x.contains(b))h.prepend(b);if(t&&l&&l.contains(t))l.after(t);if(x)x.remove();if(l)l.remove();if(!location.hash)scrollTo(0,0)})</script><script>window.SPACE=' + json.dumps(_sp).replace('<', '\\u003c') + ';\nif(!window.spOff){\n' + open('next.js', encoding='utf-8').read() + '\n}</script>' + t[k:]
    _hide = lambda t: re.sub(r'<link rel="(?:canonical|alternate)"[^>]*>', '', t).replace('<meta name="viewport"', '<meta name="robots" content="noindex"><meta name="viewport"', 1)
    if cfg.get('front') == 'next':       # the switch (site.json): "front": "next" puts the new look on / and /th/; take the word out and the page is as it was. The page before the switch stays at /classic/.
        _a, _b = _skin(doc), _skin(front('th'))          # both are made before either is written
        os.makedirs('../_site/classic', exist_ok=True); open('../_site/classic/index.html', 'w', encoding='utf-8').write(_hide(doc))
        open('../_site/index.html', 'w', encoding='utf-8').write(_a); open('../_site/th/index.html', 'w', encoding='utf-8').write(_b)
        open('../_site/next/index.html', 'w', encoding='utf-8').write('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Chiang Rai Today</title><meta name="robots" content="noindex"><link rel="canonical" href="' + cfg['url'] + '"><noscript><meta http-equiv="refresh" content="0;url=/"></noscript><script>location.replace("/"+location.search+location.hash)</script></head><body><p><a href="/">Chiang Rai Today</a></p></body></html>\n')
        if home:
            for _w in ('manifest', 'manifest-test'):
                _m = json.load(open(f'../_site/{_w}.webmanifest')); _m.update(background_color='#0B1B26', theme_color='#0B1B26'); json.dump(_m, open(f'../_site/{_w}.webmanifest', 'w'), ensure_ascii=False)
        print('front page: the new look,', len(_a), 'bytes; the page before at /classic/')
    else:
        _n = _skin(_hide(doc)); open('../_site/next/index.html', 'w', encoding='utf-8').write(_n); print('next page', len(_n), 'bytes')
except Exception as x:
    print('next page skipped:', type(x).__name__, x)
print('site', len(doc), 'bytes', '| indexed by search engines:', bool(cfg.get('index')), '| visit counter:', code or 'off', '| feedback link:', 'on' if fb else 'off', '| share picture:', 'yes' if img else 'no', '| home screen:', 'yes' if home else 'no')
