"""Weekend dawn outlook (30 Dec 2026): two pictures, 1080x1350, for the Page on Fridays. For people who run, ride or walk at dawn:
the page's forecast for Saturday's and Sunday's 05:00 to 08:00, one picture in English on the US AQI and one in Thai on PM2.5 with
Thailand's colours (the owner, 30 Dec: Thai readers get PM2.5). Each day leads with what to do, never with a bare number:
the four verdicts follow the steps of the approved advice (alert.py ADVICE: 25, 35.4, 75), as the "Best time outside" card does.
Honest by build: a range instead of one number, as wide as the page's own record of dawn calls a day ahead says it must be
(data/fcsnap.jsonl against data/stations/), and that record is printed on the picture. A line above the days says so when both
dawns are cleaner than most recent weekend dawns, or names a smoky dawn and that day's cleanest hours. In smoke the hills fade and
the sun is gone, so the scene never looks cheerful over a bad number.
The background (outdoor_bg.svg: the site's own hills and temples at sunrise, with a runner, a cyclist and a walker on the path) is
the one look for everything made for people outdoors.
Drawn by og_make.py on Fridays, or on any day while data/dawn_test.flag exists. Nothing here posts anything.
python3 dawn_post.py OUTDIR [YYYY-MM-DD]   draws both now for looking at, as if made on that day."""
import csv, glob, json, os, subprocess, sys
from datetime import date, datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, '..', '_site'); DATA = os.path.join(HERE, '..', 'data')
BKK = timezone(timedelta(hours=7))
WD = {'en': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], 'th': ['จันทร์', 'อังคาร', 'พุธ', 'พฤหัสบดี', 'ศุกร์', 'เสาร์', 'อาทิตย์']}
WDS = ['จ.', 'อ.', 'พ.', 'พฤ.', 'ศ.', 'ส.', 'อา.']
MO = {'en': 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(), 'th': 'ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.'.split()}
AQB = [(0, 9, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150), (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500)]
US = dict(col=['#2EA86E', '#F5CE2E', '#F7851B', '#DC2F2F', '#8E44AD', '#6E1530'], band=['Good', 'Moderate', 'Unhealthy for sensitive groups', 'Unhealthy', 'Very unhealthy', 'Hazardous'])
TH = dict(col=['#3BA7E0', '#45A862', '#F0C030', '#EE8A2B', '#E5574B'], band=['ดีมาก', 'ดี', 'ปานกลาง', 'เริ่มมีผลกระทบต่อสุขภาพ', 'มีผลกระทบต่อสุขภาพ'])      # the page's own colours and band names (tpl.html)
VERD = {'en': ['Go as planned', 'Go easy', 'Keep it short', 'Train indoors'], 'th': ['ไปตามแผนได้', 'ซ้อมเบา ๆ', 'ซ้อมสั้น ๆ', 'ซ้อมในร่ม']}      # approved 30 Dec 2026; Thai: thai_check w1, w2
LINE = {'en': ['Run or ride as planned.', 'Keep it easy and shorter. Leave hard sessions for a cleaner day.', 'Short and easy only, or train indoors.', 'Train indoors or rest.'],
        'th': ['วิ่งหรือปั่นได้ตามแผน', 'ออกกำลังเบา ๆ และลดเวลาลง เลื่อนการซ้อมหนักไปเป็นวันที่อากาศดีกว่า', 'ออกกำลังเบา ๆ ช่วงสั้น ๆ เท่านั้น หรือซ้อมในร่ม', 'ซ้อมในร่มหรือพัก']}      # the card's own lines (tpl.html outRun)


def step(v): return 0 if v <= 15 else 1 if v <= 25 else 2 if round(v, 1) <= 35.4 else 3 if v <= 75 else 4      # alert.py ADVICE
def aqi(v):
    v = round(v, 1)
    for a, b, c, d in AQB:
        if v <= b: return c + (max(v, a) - a) * (d - c) / (b - a)
    return 500.0
def lv_us(v): return 0 if v <= 9 else 1 if v <= 35.4 else 2 if v <= 55.4 else 3 if v <= 125.4 else 4 if v <= 225.4 else 5
def lv_th(v): return 0 if v <= 15 else 1 if v <= 25 else 2 if v <= 37.5 else 3 if v <= 75 else 4
def key(d, h): return '%sT%02d:00' % (d, h)
def mean(a): return sum(a) / len(a)
def dawn(src, d):
    v = [src.get(key(d, h)) for h in (5, 6, 7)]
    return mean(v) if all(x is not None for x in v) else None


def measured():
    """The city station's hours the build keeps (data/stations/<month>.csv, column 57t)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(DATA, 'stations', '*.csv'))):
        for r in csv.DictReader(open(f, encoding='utf-8')):
            try: out[r['hour']] = float(r['57t'])
            except (KeyError, TypeError, ValueError): pass
    return out


def record(meas, n=15):
    """The page's own dawn calls made a day ahead: each morning's frozen forecast (fcsnap.jsonl) for the next dawn against the station."""
    rows = []
    try:
        for line in open(os.path.join(DATA, 'fcsnap.jsonl'), encoding='utf-8'):
            s = json.loads(line); t0 = datetime.fromisoformat(s['t0'])
            if t0.hour > 12: continue                                       # morning issues only, like a Friday morning picture
            F = {(t0 + timedelta(hours=i)).strftime('%Y-%m-%dT%H:00'): v for i, v in enumerate(s['ours']) if v is not None}
            d = (t0 + timedelta(days=1)).strftime('%Y-%m-%d'); f, o = dawn(F, d), dawn(meas, d)
            if f is not None and o is not None: rows.append((d, f, o))
    except (OSError, ValueError, KeyError): pass
    rows = sorted({r[0]: r for r in rows}.values())[-n:]
    if len(rows) < 8: return None
    return dict(n=len(rows), pm=mean([abs(f - o) for _, f, o in rows]), aqi=mean([abs(aqi(f) - aqi(o)) for _, f, o in rows]),
                us=sum(lv_us(f) == lv_us(o) for _, f, o in rows), th=sum(lv_th(f) == lv_th(o) for _, f, o in rows))


def past_weekends(meas, before, n=10):
    out = []; d = before - timedelta(days=1)
    while len(out) < n and d > before - timedelta(days=120):
        if d.weekday() >= 5:
            o = dawn(meas, d.isoformat())
            if o is not None: out.append(o)
        d -= timedelta(days=1)
    return out


def easier(D, AQ, k):
    """The outdoors card's hours for that day when they are not simply the cleanest (heat.py window): (PM2.5, start hour) or None."""
    import heat; n = [None] * len(D['wx']['time'])
    H = {t: heat.hard(u, h) for t, u, h in zip(D['wx']['time'], D['wx'].get('uv') or n, D['wx'].get('hi') or n)}
    w = heat.window([AQ.get(key(k, h)) for h in range(24)], [H.get(key(k, h), 0) for h in range(24)], 6, 17, step)
    return (w[1], w[0]) if w and w[2] else None


def plan(D, now):
    AQ = {t: v for t, v in zip(D['aq']['time'], D['aq']['pm']) if v is not None}
    TP = dict(zip(D['wx']['time'], D['wx']['temp']))
    sat = now.date() + timedelta(days=(5 - now.weekday()) % 7 or 7)
    days = []
    for d in (sat, sat + timedelta(days=1)):
        k = d.isoformat(); f = dawn(AQ, k)
        if f is None: return None                                           # no forecast that far yet: no picture
        w = [(mean([AQ[key(k, s + i)] for i in range(3)]), s) for s in range(6, 18) if all(key(k, s + i) in AQ for i in range(3))]
        days.append(dict(d=d, f=f, t=TP.get(key(k, 6)), strip=[AQ.get(key(k, h)) for h in range(24)], best=min(w) if len(w) == 12 else None, mv=easier(D, AQ, k)))
    meas = measured(); rec = record(meas); past = past_weekends(meas, now.date())
    worse = max(x['f'] for x in days); smoky = next((x for x in days if step(x['f']) >= 3), None)
    k = sum(o > worse for o in past)
    good = None if smoky or step(worse) > 1 or len(past) < 6 or k < 0.8 * len(past) else (k, len(past))
    return dict(days=days, rec=rec, smoky=smoky, good=good, haze=0 if not smoky else .62 if step(worse) >= 4 else .42, made=now)


def fonts():
    for f in (os.path.join(HERE, '..', 'assets', 'fonts'), os.path.join(SITE, 'fonts')):
        if os.path.exists(os.path.join(f, 'fonts.css')):
            return open(os.path.join(f, 'fonts.css'), encoding='utf-8').read().replace('url(/fonts/', 'url(file://' + os.path.abspath(f) + '/')
    return ''


CSS = '''*{box-sizing:border-box;margin:0}body{width:1080px;height:1350px;background:#0F1A24;font-family:"IBM Plex Sans Thai",sans-serif;color:#EEF3F7;position:relative;overflow:hidden}
.top{height:520px;position:relative;padding:38px 56px;color:#fff;text-shadow:0 2px 10px rgba(11,20,50,.55)}.hs .top{height:478px;overflow:hidden}.hs .top>svg{transform:translateY(-42px)}.hs h1{margin-top:44px}.top>svg{position:absolute;inset:0;z-index:0;display:block}.top>*:not(svg){position:relative;z-index:1}
.br{display:flex;justify-content:space-between;font:600 28px Anuphan,"IBM Plex Sans Thai"}.br span{font-weight:400}
h1{font:600 70px/1.15 Anuphan,"IBM Plex Sans Thai";margin-top:56px;white-space:nowrap}.th h1{font-size:62px}.sub{font-size:30px;margin-top:8px;white-space:nowrap}
.pan{padding:22px 56px 0}.sum{font:600 30px/1.3 Anuphan,"IBM Plex Sans Thai";color:#FFE9A8;margin:0 4px 16px}
.day{background:#17222E;border-radius:28px;padding:14px 30px 12px;margin-bottom:12px}.dh{display:flex;justify-content:space-between;align-items:baseline}.dh b{font:600 34px Anuphan,"IBM Plex Sans Thai";color:#B7C4CF}.dh span{font-size:27px;color:#B7C4CF}
.v{font:600 60px/1.2 Anuphan,"IBM Plex Sans Thai";margin-top:2px;white-space:nowrap}.big{display:flex;align-items:center;gap:18px;margin-top:8px;white-space:nowrap}.chip{border-radius:99px;padding:4px 22px;font:600 30px Anuphan,"IBM Plex Sans Thai";color:#10202F}.chip.dk{color:#fff}.rng{font-size:30px;color:#D8E1E8}
.strip{display:flex;gap:5px;height:24px;margin-top:12px}.strip i{flex:1;border-radius:5px;opacity:.5;background:#2C3B4A}.strip i.d{opacity:1;outline:3px solid #fff;outline-offset:1px}
.vr{display:flex;align-items:center;justify-content:space-between;gap:28px}.hd{max-width:480px;text-align:right;font-size:23px;line-height:1.3;color:#FFE9A8;margin-top:6px}.tk{display:flex;justify-content:space-between;font:400 18px 'IBM Plex Mono',monospace;color:#8896A3;margin-top:5px}.sc{font-size:23px;color:#B7C4CF;margin:10px 4px 0;line-height:1.4}
.ft{position:absolute;left:56px;right:56px;bottom:26px;display:flex;justify-content:space-between;align-items:flex-end;font-size:22px;color:#8896A3;border-top:1px solid #2C3B4A;padding-top:16px}.ft b{font:600 36px Anuphan,"IBM Plex Sans Thai";color:#EEF3F7;display:block}.ft div:last-child{text-align:right}'''


def scene(haze):
    s = open(os.path.join(HERE, 'outdoor_bg.svg'), encoding='utf-8').read()
    if haze:      # smoke: a grey-brown veil over sky, hills and temples, and no sun; the people on the path stay clear
        s = s.replace('<g id="sun">', '<g id="sun" opacity="0">').replace('<!--HAZE-->', f'<rect x="0" y="40" width="1200" height="600" fill="#9A8F86" opacity="{haze}"/>')
    return s


def page(P, L):
    en = L == 'en'; S = US if en else TH; lv = lv_us if en else lv_th; rec = P['rec']; made = P['made']
    dd = lambda d, long=False: (f"{WD['en'][d.weekday()]} {d.day} {MO['en'][d.month - 1]}" if en else f"{(WD['th'] if long else WDS)[d.weekday()]} {d.day} {MO['th'][d.month - 1]}")
    half = (max(10, 10 * round((rec['aqi'] if rec else 20) / 10)) if en else max(5, 5 * round((rec['pm'] if rec else 8) / 5)))
    def rng(f):
        c = aqi(f) if en else f; q = 10 if en else 5; lo, hi = max(0, q * round((c - half) / q)), q * round((c + half) / q)
        return f'about {lo} to {hi}' if en else f'ประมาณ {lo} ถึง {hi}'
    def day(x):
        l = lv(x['f']); v = max(0, step(x['f']) - 1)
        # the forecast misses by about rec['pm'] on average: when that could carry the dawn into the next step, say so under the verdict (30 Dec 2026, page review)
        hi = min(v + 1, max(0, step(x['f'] + (rec['pm'] if rec else 8)) - 1)); nxt = VERD[L][hi]
        hd = '' if hi <= v else '<p class="hd">%s</p>' % (('The advice may change to \u201c%s\u201d. Check the page at dawn.' if en else 'คำแนะนำอาจเปลี่ยนเป็น \u201c%s\u201d ก็ได้ ลองเช็กหน้าเว็บอีกครั้งตอนเช้าตรู่') % nxt)
        strip = ''.join('<i%s%s></i>' % (' class=d' if h in (5, 6, 7) else '', '' if p is None else ' style=background:' + S['col'][lv(p)]) for h, p in enumerate(x['strip']))
        t = '' if x['t'] is None else (f"dawn {round(x['t'])}°" if en else f"เช้าตรู่ {round(x['t'])}°")
        return f'''<div class="day"><div class="dh"><b>{dd(x['d'], True) if en else 'วัน' + dd(x['d'], True)}</b><span>{t}</span></div><div class="vr"><p class="v">{VERD[L][v]}</p>{hd}</div>
<div class="big"><span class="chip{' dk' if en and l >= 3 else ''}" style="background:{S['col'][l]}">{S['band'][l]}</span><span class="rng">{'US AQI' if en else 'PM2.5'} {rng(x['f'])}</span></div><div class="strip">{strip}</div><div class="tk"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div></div>'''
    sm, gd = P['smoky'], P['good']; summ = ''
    if sm:
        # the day's cleanest hours are named only when they are a real way out: later than dawn and at least 5 µg/m³ under it
        mv = sm.get('mv'); b = mv or sm['best']; way = b is not None and b[1] >= 8 and sm['f'] - b[0] >= 5; h = '%02d:00–%02d:00' % (b[1], b[1] + 3) if way else ''
        summ = (f"{['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][sm['d'].weekday()]} dawn looks smoky." + (f' {"Cleaner hours, less sun" if mv else "Cleanest hours"}: {h}.' if way else '') if en
                else f"เช้าตรู่วัน{WD['th'][sm['d'].weekday()]}คาดว่าฝุ่นจะเยอะ" + (f' {"อากาศดีกว่าและแดดอ่อนลงช่วง" if mv else "อากาศดีที่สุดช่วง"} {h} น.' if way else ''))
    elif gd:
        summ = (f'Cleaner than {gd[0]} of the last {gd[1]} weekend dawns.' if en else f'เช้าตรู่สุดสัปดาห์นี้ ฝุ่นน้อยกว่าช่วงเดียวกันของสุดสัปดาห์ก่อน ๆ ({gd[0]} จาก {gd[1]} ครั้ง)')
    sc = ''
    if rec:
        sc = (f"A forecast, so it can be off: our last {rec['n']} dawn forecasts made a day ahead missed by about {round(rec['aqi'])} US AQI points on average, and {rec['us']} had the right colour." if en
              else f"เป็นค่าพยากรณ์ จึงคลาดเคลื่อนได้: {rec['n']} ครั้งล่าสุดที่เราพยากรณ์ฝุ่นเช้าตรู่ล่วงหน้าหนึ่งวัน คลาดเคลื่อนเฉลี่ยประมาณ {round(rec['pm'])} มคก./ลบ.ม.")       # the count of right colour levels is left off the Thai picture (1 Jan 2027, the owner): on Thailand's narrower bands it read as 6 of 15

    if rec and len(P['days']) > 1:      # the record is for forecasts made a day ahead; the second day is two days ahead (30 Dec 2026, page review)
        d2 = P['days'][1]['d'].weekday()
        sc += (' The forecast for %s is less sure, because it is made two days ahead.' % ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][d2] if en
               else ' พยากรณ์สำหรับวัน%sมีความแม่นยำน้อยกว่า เพราะเป็นการพยากรณ์ล่วงหน้าสองวัน' % WD['th'][d2])
    ft = ('<div><b>chiangraitoday.org</b>Live, every hour · free, no ads</div><div>Measured: town center station (Pollution Control Dept.)<br>Forecast: Chiang Rai Today</div>' if en
          else '<div><b>chiangraitoday.org</b>อัปเดตทุกชั่วโมง · ฟรี ไม่มีโฆษณา</div><div>วัดจริง: สถานีในตัวเมือง (กรมควบคุมมลพิษ)<br>พยากรณ์: เชียงรายวันนี้</div>')
    return f'''<!doctype html><html lang="{L}"><meta charset="utf-8"><style>{fonts()}{CSS}</style><body class="{L}{' hs' if summ else ''}">
<div class="top">{scene(P['haze'])}<div class="br">{'Chiang Rai Today' if en else 'เชียงรายวันนี้'}<span>{dd(made.date())}</span></div>
<h1>{'Weekend dawn outlook' if en else 'แนวโน้มฝุ่นเช้าตรู่สุดสัปดาห์'}</h1><p class="sub">{'For runners and cyclists · US AQI, 05:00–08:00' if en else 'สำหรับนักวิ่งและนักปั่น · PM2.5 ช่วง 05:00–08:00 น.'}</p></div>
<div class="pan">{f'<p class="sum">{summ}</p>' if summ else ''}{''.join(day(x) for x in P['days'])}{f'<p class="sc">{sc}</p>' if sc else ''}</div><div class="ft">{ft}</div></body></html>'''


def shoot(exe, html_, out):
    f = out[:-4] + '.html'; open(f, 'w', encoding='utf-8').write(html_); ok = False
    try: os.remove(out)                                                 # an older picture of the same name is never mistaken for this one
    except OSError: pass
    try:
        r = subprocess.run([exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1080,1350',
                            '--allow-file-access-from-files', '--virtual-time-budget=8000', '--screenshot=' + out, 'file://' + os.path.abspath(f)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        ok = r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 20000; return ok
    except subprocess.TimeoutExpired:
        return False
    finally:
        if not ok:
            try: os.remove(out)                                         # a picture that failed its check is not left for a post to pick up (31 Dec 2026, review)
            except OSError: pass
        try: os.remove(f)                                                   # the page the picture is drawn from is never published
        except OSError: pass


def draw(exe, D, now=None, out=None):
    now = now or datetime.now(BKK)
    if out is None and not (now.weekday() == 4 or os.path.exists(os.path.join(DATA, 'dawn_test.flag'))): return
    P = plan(D, now)
    if not P: print('og: weekend dawn not made, the forecast does not reach Sunday morning yet'); return
    for L in ('en', 'th'):
        print('og: weekend dawn', L, 'made' if shoot(exe, page(P, L), os.path.join(out or SITE, f'dawn_{L}.png')) else 'not made')
    return P


if __name__ == '__main__':
    from og_make import chrome
    s = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    now = datetime.fromisoformat(sys.argv[2] + 'T07:00:00+07:00') if len(sys.argv) > 2 else datetime.now(BKK)
    P = draw(chrome(), D, now, sys.argv[1])
    if P: print({k: (v if k != 'days' else [(x['d'].isoformat(), round(x['f'], 1), x['best'] and x['best'][1]) for x in v]) for k, v in P.items() if k != 'made'})
