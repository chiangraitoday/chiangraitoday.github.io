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
NOW = {"en": "Chiang Rai air right now", "th": "ฝุ่นเชียงรายตอนนี้"}
DESC = {"en": "Live air quality, fires, rivers and weather for Chiang Rai. Free, updated every hour.",
        "th": "ค่าฝุ่น ไฟป่า ระดับน้ำ และสภาพอากาศเชียงราย ใช้ฟรี อัปเดตทุกชั่วโมง"}


def titles():
    t = open('tpl.html', encoding='utf-8').read()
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


def shoot(exe, sec, lang, out):
    url = 'file://' + os.path.join(SITE, 'index.html') + f'?og={sec}#{lang}'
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
    for slug, sec, _ in CARDS:
        if slug not in T: continue
        for lang in ('en', 'th'):
            d = os.path.join(SITE, 's', slug, *(['th'] if lang == 'th' else []))
            os.makedirs(d, exist_ok=True)
            png = os.path.join(SITE, 's', slug, f'og-{lang}.png')
            ok = bool(exe) and shoot(exe, sec, lang, png)
            shot += ok
            img = f"{base}s/{slug}/og-{lang}.png?v={v}" if ok else f"{base}share.png?v=dark1"
            ttl = html.escape(f"{T[slug][lang]} · Chiang Rai Today")
            to = f"/?from={slug}#{sec}"
            page = f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{ttl}</title><meta name="robots" content="noindex"><link rel="canonical" href="{base}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Chiang Rai Today"><meta property="og:title" content="{ttl}">
<meta property="og:description" content="{html.escape(DESC[lang])}"><meta property="og:url" content="{base}s/{slug}/{'th/' if lang == 'th' else ''}">
<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta http-equiv="refresh" content="0;url={to}">
<script>location.replace("{to}")</script></head><body><p><a href="{to}">Chiang Rai Today</a></p></body></html>
'''
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page)
            made += 1
    print(f"og: {made} share pages, {shot} pictures" + ("" if exe else " (no Chrome found, general picture used)"))
    # The daily smoke card for the Page and partners (launch task t20): /today.png, 1080x1350, drawn from this page's own numbers (?card=daily in tpl.html).
    if exe:
        out = os.path.join(SITE, 'today.png')
        url = 'file://' + os.path.join(SITE, 'index.html') + '?card=daily#en'
        cmd = [exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--mute-audio', '--force-device-scale-factor=1',
               '--window-size=1080,1350', '--virtual-time-budget=8000', '--screenshot=' + out, url]
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        ok = r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 20000
        if not ok and os.path.exists(out): os.remove(out)
        print('og: daily card', 'made' if ok else 'not made')
        # The weekly card (launch task t07, design approved 20 Dec 2026): /week.png, same page numbers, posted on Sundays.
        out = os.path.join(SITE, 'week.png')
        url = 'file://' + os.path.join(SITE, 'index.html') + '?card=week#en'
        cmd = [exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--mute-audio', '--force-device-scale-factor=1',
               '--window-size=1080,1350', '--virtual-time-budget=8000', '--screenshot=' + out, url]
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        ok = r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 20000
        if not ok and os.path.exists(out): os.remove(out)
        print('og: weekly card', 'made' if ok else 'not made')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('og: skipped,', type(e).__name__, str(e)[:100])
    sys.exit(0)
