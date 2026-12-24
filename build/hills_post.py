"""New Year hills pictures (1080x1350) for the Page: the dawn forecast at five hill spots, one picture in English (°F first) and one in Thai (°C).
Same design as the picture the owner approved on 22 Dec 2026, split by language because the cloud route posts two pictures (24 Dec 2026, step 72).
Drawn by og_make.py on 30 and 31 December from 16:00, from the page's own hill data; sent by page_posts.py (check "hills").
python3 hills_post.py OUTDIR draws both now, whatever the date, for looking at."""
import json, os, subprocess, sys
from datetime import date, datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, '..', '_site')
BKK = timezone(timedelta(hours=7))
WD = ['จันทร์', 'อังคาร', 'พุธ', 'พฤหัสบดี', 'ศุกร์', 'เสาร์', 'อาทิตย์']; MO = 'ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.'.split()
W = {'sun': ('ท้องฟ้าโปร่ง', 'Clear'), 'partly': ('มีเมฆบางส่วน', 'Partly cloudy'), 'cloud': ('เมฆมาก', 'Cloudy'), 'rain': ('ฝน', 'Rain')}
CL = '<path d="M20 46h28a11 11 0 0 0 1-22 16 16 0 0 0-30-3 12.5 12.5 0 0 0 1 25z" fill="%s"/>'
SUN = '<g stroke="#f2bd4b" stroke-width="4" stroke-linecap="round" fill="none">' + ''.join(f'<path d="M32 8v6" transform="rotate({a} 32 32)"/>' for a in range(0, 360, 45)) + '</g><circle cx="32" cy="32" r="11" fill="#f2bd4b"/>'
IC = {'sun': SUN, 'partly': f'<g transform="translate(12 -6) scale(.8)">{SUN}</g><g transform="translate(-3 8) scale(.95)">{CL % "#a9c3dc"}</g>', 'cloud': CL % '#a9c3dc',
      'rain': CL % '#8fb0d0' + '<path d="M24 51l-3 8M35 51l-3 8M46 51l-3 8" stroke="#6cb4ea" stroke-width="4" stroke-linecap="round"/>'}
CSS = '''*{box-sizing:border-box;margin:0}body{width:1080px;height:1350px;background:#0f141b;color:#f2f4f7;font-family:"IBM Plex Sans Thai",sans-serif;position:relative;overflow:hidden}
.sky{position:absolute;inset:0 0 auto 0;height:500px;background:linear-gradient(#1b2b4d 0,#5a4a73 42%,#d9785a 74%,#f6bf6a 100%)}.sky svg{position:absolute;left:0;bottom:-1px;width:1080px;height:500px}
.top{position:absolute;left:56px;top:36px;font-size:30px;font-weight:600}h1{position:absolute;left:56px;top:108px;font:600 88px/1.25 Anuphan,"IBM Plex Sans Thai"}
.date{position:absolute;left:56px;top:236px;font-size:34px;line-height:1.45}.list{position:absolute;left:56px;right:56px;top:494px}
.cap{display:flex;justify-content:space-between;font-size:28px;color:#b9c3cf;padding:0 4px 12px}
.r{display:flex;align-items:center;background:#1a212b;border-radius:22px;height:114px;margin-bottom:12px;padding:0 28px 0 20px}.r svg{width:76px;height:76px;margin-right:18px;flex:none}
.r b{display:block;font-weight:600;font-size:35px;line-height:1.3;white-space:nowrap}.r span{display:block;font-size:27px;color:#b9c3cf;line-height:1.3;white-space:nowrap}.n{width:395px}.k{flex:1}.k b{font-size:31px}
.t{font:600 62px/1 Anuphan,"IBM Plex Sans Thai";font-variant-numeric:tabular-nums;text-align:right}.t small{font:500 28px/1 "IBM Plex Sans Thai";color:#b9c3cf;margin-left:10px}
.ft{position:absolute;left:56px;right:56px;bottom:28px;font-size:25px;line-height:1.42;color:#b9c3cf}.ft b{color:#f2f4f7;font:600 40px/1.3 Anuphan,"IBM Plex Sans Thai"}.ft div{display:flex;justify-content:space-between;align-items:flex-end}'''


def page(H, L):
    en = L == 'en'; d = date.fromisoformat(H['day']); made = datetime.fromisoformat(H['at']).astimezone(BKK)
    if (d.month, d.day) == (1, 1): h1 = f'First sunrise of {d.year}' if en else f'แสงแรกของปี {d.year + 543}'
    elif (d.month, d.day) == (12, 31): h1 = f'Last sunrise of {d.year}' if en else f'เช้าวันสุดท้ายของปี {d.year + 543}'
    else: h1 = 'Sunrise in the hills' if en else 'พระอาทิตย์ขึ้นบนยอดดอย'
    rise = sorted(x['rise'] for x in H['spots']); mid = rise[len(rise) // 2]
    sky = lambda x: 'rain' if x['pp'] >= 50 else 'sun' if x['cc'] < 30 else 'partly' if x['cc'] < 70 else 'cloud'      # same limits as the page
    deg = lambda t: f"{round(t * 9 / 5 + 32)}°F<small>{round(t)}°C</small>" if en else f'{round(t)}°'
    day = f"{d:%A} {d.day} {d:%B %Y}" if en else f'วัน{WD[d.weekday()]}ที่ {d.day} {MO[d.month - 1]} {d.year + 543}'
    rows = ''.join(f'''<div class="r"><svg viewBox="0 0 64 64">{IC[sky(x)]}</svg><div class="n"><b>{x[L]}</b><span>{x['elev']:,} {'m' if en else 'ม.'}</span></div>
<div class="k"><b>{W[sky(x)][1 if en else 0]}</b><span>{'rain' if en else 'ฝน'} {x['pp']}%</span></div><div class="t">{deg(x['t'])}</div></div>''' for x in H['spots'])
    ft = (f"Forecasts can change; check before you go.<br>Roads 1586 · Highway Police 1193" if en else "พยากรณ์อาจเปลี่ยนได้ ดูอีกครั้งก่อนเดินทาง<br>สภาพเส้นทาง 1586 · ตำรวจทางหลวง 1193")
    src = f"Weather: Open-Meteo · {made.day} {made:%b %H:%M}" if en else f"สภาพอากาศ: Open-Meteo · {made.day} {MO[made.month - 1]} {made:%H:%M} น."
    return f'''<!doctype html><html lang="{L}"><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anuphan:wght@400;600&family=IBM+Plex+Sans+Thai:wght@400;500;600&display=swap"><style>{CSS}</style>
<div class="sky"><svg viewBox="0 0 1080 500" preserveAspectRatio="none"><circle cx="800" cy="384" r="62" fill="#fff0c2"/><circle cx="800" cy="384" r="104" fill="#fff0c2" opacity=".2"/>
<path d="M0 424 130 392 250 412 400 382 540 416 680 392 830 422 960 380 1080 408V500H0z" fill="#7b4a5e"/><path d="M0 454 170 424 330 450 520 418 700 456 880 428 1080 452V500H0z" fill="#3a3148"/><path d="M0 478 220 452 430 480 640 454 860 482 1080 458V500H0z" fill="#0f141b"/></svg></div>
<div class="top">{'Chiang Rai Today' if en else 'เชียงรายวันนี้'}</div><h1>{h1}</h1><div class="date">{day}<br>{f'Sunrise about {mid}' if en else f'พระอาทิตย์ขึ้นราว {mid} น.'}</div>
<div class="list"><div class="cap"><span>{'The hills at dawn' if en else 'ยอดดอยยามเช้า'}</span><span>{'' if en else '°C'}</span></div>{rows}</div>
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
