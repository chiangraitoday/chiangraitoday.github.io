"""Share pages and their preview pictures. Runs after site.py; writes into ../_site/s/.
For each card there is a tiny page, /s/<card>/ (English) and /s/<card>/th/ (Thai), that chat apps read for the link
preview. Its picture is that card itself, drawn by headless Chrome from the finished page in a special mode (?og=<id>)
that shows only the card. Each page then forwards people to the card on the main page, marked ?from=<card> so the
analytics can count arrivals from shares. The pictures are redrawn on every build, so a new share shows the latest card.
Without Chrome the pages still work, with the site's general picture. A problem here never stops the build."""
import html, json, os, re, shutil, subprocess, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.abspath('../_site')
CARDS = [("now", "hero", None), ("air", "airSec", "hStrip"), ("neighbourhood", "nbSec", "hNb"), ("fires", "fireSec", "hFire"),
         ("quakes", "eqSec", "hEq"), ("rivers", "wlSec", "hWl"), ("kok-water", "rvSec", "hRiver"), ("week", "weekSec", "hWeek"),
         ("hills", "hillSec", "hHill"), ("trend", "airSec", "hStrip"), ("season", "raceSec", "hRace"), ("score", "scoreSec", "hScore")]
OGUS = {"now", "air", "neighbourhood", "trend", "season", "score"}   # air cards also drawn in US AQI: /s/<card>/us/ (step 61, 20 Dec 2026)
NOW = {"en": "Chiang Rai air right now", "th": "ฝุ่นเชียงรายตอนนี้"}
DESC = {"en": "Live air quality, fires, rivers and weather for Chiang Rai. Free, updated every hour.",
        "th": "ค่าฝุ่น ไฟป่า ระดับน้ำ และสภาพอากาศเชียงราย ใช้ฟรี อัปเดตทุกชั่วโมง"}


def titles():
    import tplsrc; t = tplsrc.read()
    out = {}
    for slug, sec, key in CARDS:
        if key:
            m = re.findall(key + r':"([^"]*)"', t)
            if len(m) >= 2: out[slug] = {"en": m[0], "th": m[1]}
        else:
            out[slug] = NOW
    return out


def chrome():
    for c in (os.environ.get('CHROME'), 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'):
        if c and shutil.which(c): return shutil.which(c)
    return None


def shoot(exe, sec, lang, out, page='index.html'):
    url = 'file://' + os.path.join(SITE, page) + (f'?og={sec}&sc=us#en' if lang == 'us' else f'?og={sec}#{lang}')
    cmd = [exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--mute-audio',
           '--force-device-scale-factor=1.5', '--window-size=800,420', '--virtual-time-budget=8000',
           '--screenshot=' + out, url]
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    return r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 5000


def main():
    cfg = json.load(open('../site.json'))
    base = cfg['url']
    s = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
    D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    v = re.sub(r'[^0-9]', '', D.get('gen', ''))[2:10]
    T = titles()
    exe = chrome()
    made = shot = 0
    # Every picture is drawn from a copy of the page whose fonts point at ../_site/fonts: a page opened as a file cannot find /fonts/,
    # and from 29 Dec 2026 16:22 to the fix on 30 Dec every Thai letter in these pictures was an empty box (filefonts.py).
    import filefonts
    s = filefonts.here(s, SITE, SITE); PG = 'og_page.html'
    open(os.path.join(SITE, PG), 'w', encoding='utf-8').write(s)
    if not filefonts.found(SITE): print("og: fonts folder not found, the pictures use the machine's own letters")
    # The quake card reads its map from eq_static.json, which a file:// page cannot fetch: its picture was an empty box until 26 Dec 2026.
    # So that one picture is drawn from a copy of the page with the map put in. The copy is removed again and never published.
    eqp = 'og_eq.html'
    try:
        if 'EQS=D.eqs||null' in s and '"eqs":{' in s:      # since 29 Dec 2026 the page carries the map itself (D.eqs): the copy is the page as it is, and eq_static.json is not needed
            open(os.path.join(SITE, eqp), 'w', encoding='utf-8').write(s)
        else:
            eqs = json.dumps(json.load(open(os.path.join(SITE, 'eq_static.json'), encoding='utf-8')), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
            assert s.count('EQS=null') == 1
            open(os.path.join(SITE, eqp), 'w', encoding='utf-8').write(s.replace('EQS=null', 'EQS=' + eqs))
    except Exception as e:
        eqp = None; print('og: quake picture without its map,', type(e).__name__)
    for slug, sec, _ in CARDS:
        if slug not in T: continue
        for lang in ('en', 'th') + (('us',) if slug in OGUS else ()):
            d = os.path.join(SITE, 's', slug, *([lang] if lang != 'en' else []))
            os.makedirs(d, exist_ok=True)
            png = os.path.join(SITE, 's', slug, f'og-{lang}.png')
            ok = bool(exe) and (sec != 'eqSec' or bool(eqp)) and shoot(exe, sec, lang, png, eqp if sec == 'eqSec' else PG)
            shot += ok
            img = f"{base}s/{slug}/og-{lang}.png?v={v}" if ok else f"{base}share.png?v=hills1"
            tl = 'en' if lang == 'us' else lang
            ttl = html.escape(f"{T[slug][tl]} · Chiang Rai Today")
            to = f"/?from={slug}#{sec}"
            page = f'''<!doctype html><html lang="{tl}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{ttl}</title><meta name="robots" content="noindex"><link rel="canonical" href="{base}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Chiang Rai Today"><meta property="og:title" content="{ttl}">
<meta property="og:description" content="{html.escape(DESC[tl])}"><meta property="og:url" content="{base}s/{slug}/{'' if lang == 'en' else lang + '/'}">
<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta http-equiv="refresh" content="0;url={to}">
<script>location.replace("{to}")</script></head><body><p><a href="{to}">Chiang Rai Today</a></p></body></html>
'''
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page)
            made += 1
    if eqp: os.remove(os.path.join(SITE, eqp))
    print(f"og: {made} share pages, {shot} pictures" + ("" if exe else " (no Chrome found, general picture used)"))
    # The cards, 1080x1350, drawn from this page's own numbers (?card= in tpl.html):
    # today.png and week.png carry both languages and both numbers (the Page's daily post, launch t20; weekly card t07, approved 20 Dec 2026);
    # from 22 Dec 2026 today.png is ?cv=bu: US AQI numbers and colours first, Thai lines in PM2.5 and Thailand's bands (the owner's yes).
    # quake_, kok_, smoke_, fire_ and river_*.png are event cards (rules in event_ping.py), sent to the owner by event_ping.py.
    # *_en.png are English only in US AQI (expat groups), *_th.png Thai only in PM2.5 and Thailand's colors (Thai groups, partners). Added 20 Dec 2026.
    if exe:
        TEST = [(f'smoke_test_{l}', f'smoke&cv={l}&demo=1') for l in ('en', 'th')] if os.path.exists('../data/smoke_test.flag') else []   # practice run of smoke_post.py
        for name, q in [('today', 'daily&cv=bu'), ('week', 'week&cv=bu'), ('today_en', 'daily&cv=en'), ('today_th', 'daily&cv=th'), ('week_en', 'week&cv=en'), ('week_th', 'week&cv=th'),
                        ('quake_en', 'quake&cv=en'), ('quake_th', 'quake&cv=th'), ('kok_en', 'kok&cv=en'), ('kok_th', 'kok&cv=th'),
                        ('smoke_en', 'smoke&cv=en'), ('smoke_th', 'smoke&cv=th'), ('fire_en', 'fire&cv=en'), ('fire_th', 'fire&cv=th'), ('river_en', 'river&cv=en'), ('river_th', 'river&cv=th')] + TEST:   # event cards: blank, so not kept, when there is no event
            out = os.path.join(SITE, name + '.png')
            url = 'file://' + os.path.join(SITE, PG) + '?card=' + q + '#en'
            cmd = [exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--mute-audio', '--force-device-scale-factor=1',
                   '--window-size=1080,1350', '--virtual-time-budget=8000', '--screenshot=' + out, url]
            try:
                r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
                ok = r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 20000
            except subprocess.TimeoutExpired:
                ok = False
            if not ok and os.path.exists(out): os.remove(out)
            print('og: card', name, 'made' if ok else 'not made')
        import hills_post; hills_post.draw(exe, D)   # New Year's hills pictures, 30 and 31 Dec only
        try:
            import dawn_post; dawn_post.draw(exe, D)   # weekend dawn outlook for people outdoors, Fridays only (or while data/dawn_test.flag exists); nothing posts it yet
        except Exception as e: print('og: weekend dawn skipped,', type(e).__name__)
        try:
            import card_post; card_post.draw(exe, D)   # the daily and weekly pictures in the outdoors look (30 Dec 2026): day_*.png, wk_*.png. Looked at only; nothing posts them until the owner approves the switch
        except Exception as e: print('og: new cards skipped,', type(e).__name__)
    if os.path.exists(os.path.join(SITE, PG)): os.remove(os.path.join(SITE, PG))      # the copy is never published


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('og: skipped,', type(e).__name__, str(e)[:100])
    finally:
        for f in ('og_page.html', 'og_eq.html'):      # the copies the pictures are drawn from are never published, whatever went wrong above
            try: os.remove(os.path.join(SITE, f))
            except OSError: pass
    sys.exit(0)
