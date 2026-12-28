"""New Year hills pictures (1080x1350) for the Page: the dawn forecast at five hill spots, one picture in English (°C first, °F small) and one in Thai (°C).
Same design as the picture the owner approved on 22 Dec 2026, split by language because the cloud route posts two pictures (24 Dec 2026, step 72).
New look on 28 Dec 2026: a sea of mist and Phu Chi Fa; the last sunrise is violet, the first one is gold.
Drawn by og_make.py on 30 and 31 December from 16:00, from the page's own hill data; sent by page_posts.py (check "hills").
python3 hills_post.py OUTDIR draws both now, whatever the date, for looking at."""
import json, math, os, subprocess, sys
from datetime import date, datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, '..', '_site')
BKK = timezone(timedelta(hours=7))
WD = ['จันทร์', 'อังคาร', 'พุธ', 'พฤหัสบดี', 'ศุกร์', 'เสาร์', 'อาทิตย์']; MO = 'ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.'.split()
W = {'sun': ('ท้องฟ้าโปร่ง', 'Clear'), 'partly': ('มีเมฆบางส่วน', 'Partly cloudy'), 'cloud': ('เมฆมาก', 'Cloudy'), 'rain': ('ฝน', 'Rain')}
CL = '<path d="M20 46h28a11 11 0 0 0 1-22 16 16 0 0 0-30-3 12.5 12.5 0 0 0 1 25z" fill="%s"/>'
SUN = '<g stroke="#f2bd4b" stroke-width="4" stroke-linecap="round" fill="none">' + ''.join(f'<path d="M32 8v6" transform="rotate({a} 32 32)"/>' for a in range(0, 360, 45)) + '</g><circle cx="32" cy="32" r="11" fill="#f2bd4b"/>'
IC = {'sun': SUN, 'partly': f'<g transform="translate(12 -6) scale(.8)">{SUN}</g><g transform="translate(-3 8) scale(.95)">{CL % "#a9c3dc"}</g>', 'cloud': CL % '#a9c3dc',
      'rain': CL % '#8fb0d0' + '<path d="M24 51l-3 8M35 51l-3 8M46 51l-3 8" stroke="#6cb4ea" stroke-width="4" stroke-linecap="round"/>'}
# Facebook shows two tall pictures side by side as squares: the top and bottom 135 px are cut in the feed, so the title and the rows stay between 135 and 1215 (28 Dec 2026).
CSS = '''*{box-sizing:border-box;margin:0}body{width:1080px;height:1350px;color:#fff;font-family:"IBM Plex Sans Thai",sans-serif;position:relative;overflow:hidden}
.sky{position:absolute;inset:0}.sky svg{display:block}
.top{position:absolute;left:56px;top:40px;font-size:30px;font-weight:600}h1{position:absolute;left:56px;top:142px;font:600 94px/1.25 Anuphan,"IBM Plex Sans Thai";white-space:nowrap}
.date{position:absolute;left:56px;top:270px;font-size:36px;font-weight:500;line-height:1.4;white-space:nowrap}.list{position:absolute;left:44px;right:44px;top:634px}
.cap{font-size:28px;font-weight:600;padding:0 14px 10px;color:var(--cap)}
.r{display:flex;align-items:center;background:var(--card);color:var(--ink);border-radius:22px;height:94px;margin-bottom:9px;padding:0 28px 0 18px}.r svg{width:68px;height:68px;margin-right:18px;flex:none}
.r b{display:block;font-weight:600;font-size:35px;line-height:1.25;white-space:nowrap}.r span{display:block;font-size:25px;color:var(--ink2);line-height:1.25;white-space:nowrap}.n{width:400px}.k{flex:1}.k b{font-size:30px}
.t{font:600 60px/1 Anuphan,"IBM Plex Sans Thai";font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}.t small{display:inline-block;width:78px;font:500 27px/1 "IBM Plex Sans Thai";color:var(--ink2);margin-left:8px}
.ft{position:absolute;left:58px;right:58px;bottom:24px;font-size:23px;line-height:1.35;color:var(--foot)}.ft b{font:600 38px/1.25 Anuphan,"IBM Plex Sans Thai";color:var(--footb)}.ft div{display:flex;justify-content:space-between;align-items:flex-end}'''
# sky stops, sun, glow, far hills, near hills, cliff, mist, then the card colors
LAST = dict(sky=('#241a4d', '#5b2f79', '#b8477f', '#f0805f', '#ffc47a'), sun='#fff1cf', glow='#ffb56b', far='#a2527f', near='#6d3a72', cliff='#2a1a45', mist=('#f7b9a4', '#dc93a5', '#a96c99', '#5a3a72', '#35234f'), stars=.9,
            css='--card:rgba(34,20,58,.80);--ink:#fff;--ink2:#e2cfe6;--cap:#fff;--foot:#e2cfe6;--footb:#fff')
FIRST = dict(sky=('#155a99', '#2f86c4', '#f9c58d', '#ffa34d', '#ffe08a'), at=(0, .46, .68, .84, 1), sun='#fffbe6', glow='#fff0a8', far='#d9855a', near='#a65a50', cliff='#4b2f45', icon='#ee9a10', mist=('#fff3d9', '#ffe3b5', '#ffd190', '#ffbf74', '#ffb163'), stars=0,
             css='--card:rgba(255,252,243,.95);--ink:#2b2130;--ink2:#6a5862;--cap:#4b2f45;--foot:#4b2f45;--footb:#2b2130')


def scene(P):
    g = ''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in zip(P.get('at', (0, .3, .55, .78, 1)), P['sky'])); X, Y = 770, 500
    rays = ''.join(f'<path d="M{X} {Y}L{X - 34} {Y - 900}h68z" transform="rotate({a} {X} {Y})"/>' for a in range(-84, 85, 14))
    star = ''.join(f'<circle cx="{x}" cy="{y}" r="{q}"/>' for x, y, q in ((420, 62, 2.4), (560, 30, 1.8), (655, 92, 2.6), (742, 48, 2), (838, 104, 2.2), (905, 40, 2.8), (985, 96, 2), (1030, 190, 2.4), (985, 262, 1.8), (500, 112, 1.8)))
    m = P['mist']; who = lambda x, y, k: f'<g transform="translate({x} {y}) scale({k})"><circle cx="0" cy="-45" r="6.5"/><path d="M-5-37h10q4 0 5 4l4 15-4 1-4-11v12l1 18h-5l-2-16-2 16h-5l1-18v-12l-4 11-4-1 4-15q1-4 5-4z"/></g>'
    return f'''<svg width="1080" height="1350" viewBox="0 0 1080 1350"><defs><linearGradient id="s" x2="0" y2="1">{g}</linearGradient><radialGradient id="g"><stop stop-color="{P['glow']}" stop-opacity=".95"/><stop offset=".35" stop-color="{P['glow']}" stop-opacity=".5"/><stop offset="1" stop-color="{P['glow']}" stop-opacity="0"/></radialGradient>
<radialGradient id="y" gradientUnits="userSpaceOnUse" cx="{X}" cy="{Y}" r="620"><stop stop-color="#fff" stop-opacity=".34"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
<rect width="1080" height="640" fill="url(#s)"/><g fill="#fff" opacity="{P['stars']}">{star}</g><g fill="url(#y)">{rays}</g><circle cx="{X}" cy="{Y}" r="330" fill="url(#g)"/><circle cx="{X}" cy="{Y}" r="78" fill="{P['sun']}"/>
<path d="M0 520Q90 470 170 500T340 486 480 512 610 498 720 530 850 520 960 486 1080 506V700H0z" fill="{P['far']}"/>
<path d="M0 560Q160 520 320 548T640 556 860 540 1080 556V700H0z" fill="{m[0]}" opacity=".92"/>
<path d="M480 640Q620 600 690 566 742 542 790 566 850 590 910 548 960 516 1010 540 1050 556 1080 566V720H480z" fill="{P['near']}"/>
<path d="M0 604Q200 566 420 592T760 588 1080 596V760H0z" fill="{m[1]}" opacity=".95"/>
<path d="M0 548Q90 520 170 474 250 428 338 398 352 394 356 404 350 442 372 478 398 520 446 560 500 604 580 660H0z" fill="{P['cliff']}"/><g fill="{P['cliff']}">{who(262, 437, 1)}{who(290, 425, .9)}{who(214, 459, .97)}</g>
<path d="M0 640Q130 598 280 622T560 616 820 626 1080 612V900H0z" fill="{m[2]}"/><path d="M0 700Q240 660 520 690T1080 676V1000H0z" fill="{m[3]}"/><path d="M0 860Q300 800 620 840T1080 820V1350H0z" fill="{m[4]}"/></svg>'''


def page(H, L):
    en = L == 'en'; d = date.fromisoformat(H['day']); made = datetime.fromisoformat(H['at']).astimezone(BKK)
    if (d.month, d.day) == (1, 1): h1 = f'First sunrise of {d.year}' if en else f'แสงแรกของปี {d.year + 543}'
    elif (d.month, d.day) == (12, 31): h1 = f'Last sunrise of {d.year}' if en else f'เช้าวันสุดท้ายของปี {d.year + 543}'
    else: h1 = 'Sunrise in the hills' if en else 'พระอาทิตย์ขึ้นบนยอดดอย'
    rise = sorted(x['rise'] for x in H['spots']); mid = rise[len(rise) // 2]
    sky = lambda x: 'rain' if x['pp'] >= 50 else 'sun' if x['cc'] < 30 else 'partly' if x['cc'] < 70 else 'cloud'      # same limits as the page
    rd = lambda v: math.floor(v + .5)      # half goes up, as on the page (Python's round() made 10.5 a 10, the page shows 11)
    deg = lambda t: f"{rd(t)}°C<small>{rd(t * 9 / 5 + 32)}°F</small>" if en else f'{rd(t)}°'
    P = FIRST if (d.month, d.day) == (1, 1) else LAST
    day = f"{d:%A} {d.day} {d:%B %Y}" if en else f'วัน{WD[d.weekday()]}ที่ {d.day} {MO[d.month - 1]} {d.year + 543}'
    rows = ''.join(f'''<div class="r"><svg viewBox="0 0 64 64">{IC[sky(x)].replace('#f2bd4b', P.get('icon', '#f2bd4b'))}</svg><div class="n"><b>{x[L]}</b><span>{x['elev']:,} {'m' if en else 'ม.'}</span></div>
<div class="k"><b>{W[sky(x)][1 if en else 0]}</b><span>{'rain' if en else 'ฝน'} {x['pp']}%</span></div><div class="t">{deg(x['t'])}</div></div>''' for x in H['spots'])
    ft = (f"Forecasts can change; check before you go.<br>Roads 1586 · Highway Police 1193" if en else "พยากรณ์อาจเปลี่ยนได้ ดูอีกครั้งก่อนเดินทาง<br>สภาพเส้นทาง 1586 · ตำรวจทางหลวง 1193")
    src = f"Weather: Open-Meteo · {made.day} {made:%b %H:%M}" if en else f"สภาพอากาศ: Open-Meteo · {made.day} {MO[made.month - 1]} {made:%H:%M} น."
    return f'''<!doctype html><html lang="{L}"><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anuphan:wght@400;600&family=IBM+Plex+Sans+Thai:wght@400;500;600&display=swap"><style>{CSS}body{{{P['css']}}}</style>
<div class="sky">{scene(P)}</div>
<div class="top">{'Chiang Rai Today' if en else 'เชียงรายวันนี้'}</div><h1>{h1}</h1><div class="date">{day} · {f'Sunrise about {mid}' if en else f'พระอาทิตย์ขึ้นราว {mid} น.'}</div>
<div class="list"><div class="cap">{'The hills at dawn' if en else 'ยอดดอยยามเช้า (°C)'}</div>{rows}</div>
<div class="ft">{ft}<div><b>chiangraitoday.org</b><span>{src}</span></div></div></html>'''


def shoot(exe, H, L, out):
    f = f'/tmp/hills_{L}.html'; open(f, 'w', encoding='utf-8').write(page(H, L))
    r = subprocess.run([exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1080,1350',
                        '--virtual-time-budget=8000', '--screenshot=' + out, 'file://' + f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    return r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 20000


def draw(exe, D, now=None):
    now = now or datetime.now(BKK)
    if not (now.month == 12 and now.day in (30, 31) and now.hour >= 16 and D.get('hills')): return
    for L in ('en', 'th'): print('og: hills', L, 'made' if shoot(exe, D['hills'], L, os.path.join(SITE, f'hills_{L}.png')) else 'not made')


def why_not(now, H=None):
    """The checks the owner approved on 23 Dec 2026: right morning, five spots, fresh weather, no likely rain. None means go."""
    if H is None: H = json.load(open(os.path.join(HERE, 'hills.json'), encoding='utf-8'))
    age = (now - datetime.fromisoformat(H['at'])).total_seconds() / 3600
    if H['day'] != (now + timedelta(days=1)).strftime('%Y-%m-%d'): return 'the hill forecast is not for tomorrow morning'
    if len(H['spots']) != 5 or any(x.get(k) is None for x in H['spots'] for k in ('t', 'pp', 'cc', 'rise')): return 'a hill spot has no forecast'
    if not 0 <= age <= 6: return f'the hill forecast is {age:.0f} hours old'
    wet = [x['en'] for x in H['spots'] if x['pp'] >= 50]
    if wet: return 'rain is likely at ' + ', '.join(wet)
    if max(x.get('ws') or 0 for x in H['spots']) >= 40: return 'strong wind is forecast'
    return None


if __name__ == '__main__':
    from og_make import chrome
    s = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    if len(sys.argv) > 2: D['hills']['day'] = sys.argv[2]
    for L in ('en', 'th'): print(L, shoot(chrome(), D['hills'], L, os.path.join(sys.argv[1], f'hills_{L}.png')))
