"""The daily and the weekly picture in the outdoors look (30 Dec 2026, the owner: the daily card looked busy, and he liked the
weekend dawn picture). Four pictures, 1080x1350: day_en.png and day_th.png (sunrise scene), wk_en.png and wk_th.png (the same
town at dusk, outdoor_bg_dusk.svg). English on the US AQI, Thai on PM2.5 with Thailand's colours; one language a picture.
His choices: two pictures, rounded numbers, temperatures, one "Best time outside" row on the daily one.
Rounded like the front screen: to the nearest 5, never across a colour line. In smoke the scene fades as in dawn_post.py.
The numbers follow the page (tpl.html): daytime = average 06 to 19, evening = highest hour 17 to 22, the advice is alert.py
ADVICE for the daytime number, the outdoors row is the first row of the "Best time outside" card, and the weekly sentence is the
one the weekly card has carried since 24 Dec. The words for the outdoors row are read from the page template, so they cannot drift.
Drawn by og_make.py in every build. Nothing here posts anything, and nothing on a timer uses these files yet:
today.png and week_*.png stay as they are until the owner approves the switch.
python3 card_post.py OUTDIR [YYYY-MM-DDTHH]   draws all four now for looking at, as if made at that hour."""
import json, math, os, re, sys
from datetime import date, datetime, timedelta
import dawn_post as dp
import heat
from dawn_post import US, TH, WD, WDS, MO, BKK, HERE, SITE, lv_th, key, mean
WDL = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
RUN = '<svg viewBox="0 0 24 24"><circle cx="15.5" cy="4" r="1.9" fill="#FFE9A8" stroke="none"/><path d="M13.6 7.8 11 13.2l3.6 2.4-1 5.2"/><path d="M11 13.2 8.2 16.4l-4 .4"/><path d="M13.2 8.6 9.6 9.2 8 11.8"/><path d="M13.4 8.8l3 2.2 2.8-1.4"/></svg>'
FT = {'en': '<div><b>chiangraitoday.org</b>Live, every hour · free, no ads</div><div>Measured: town center station (Pollution Control Dept.)<br>Forecast: Chiang Rai Today</div>',
      'th': '<div><b>chiangraitoday.org</b>อัปเดตทุกชั่วโมง · ฟรี ไม่มีโฆษณา</div><div>วัดจริง: สถานีในตัวเมือง (กรมควบคุมมลพิษ)<br>พยากรณ์: เชียงรายวันนี้</div>'}
W = {'en': dict(brand='Chiang Rai Today', city='Chiang Rai', unit='US AQI', today='Air today', tom='Air tomorrow', rain='rain', day='Daytime', eve='Evening', pk='peak %s',
                about='US AQI about %s', evl='evening peak', dayl='daytime', week='The week ahead', hl='High / low', rn='Rain', evp='Evening peak', no='– no air forecast yet', h=''),
     'th': dict(brand='เชียงรายวันนี้', city='เชียงราย', unit='PM2.5 มคก./ลบ.ม.', today='คุณภาพอากาศวันนี้', tom='คุณภาพอากาศพรุ่งนี้', rain='ฝน', day='กลางวัน', eve='ช่วงค่ำ', pk='สูงสุดตอน %s น.',
                about='PM2.5 ประมาณ %s', evl='สูงสุดช่วงค่ำ', dayl='กลางวัน', week='%d วันข้างหน้า', hl='สูงสุด / ต่ำสุด', rn='ฝน', evp='สูงสุดช่วงค่ำ', no='– ยังไม่มีพยากรณ์ฝุ่น', h=' น.')}
CSS = '''.pan{padding:26px 56px 0}.two{display:flex;gap:16px}.blk{flex:1;background:#17222E;border-radius:28px;padding:24px 28px 26px;min-width:0}
.bh{font:600 30px Anuphan,"IBM Plex Sans Thai";color:#B7C4CF;display:flex;justify-content:space-between;align-items:baseline;white-space:nowrap}.bh span{font:400 24px "IBM Plex Sans","IBM Plex Sans Thai";color:#8896A3}
.bw{font:600 54px/1.15 Anuphan,"IBM Plex Sans Thai";margin-top:6px;height:62px;display:flex;align-items:center;white-space:nowrap}.bw.m{font-size:36px}.bw.s{font-size:30px;line-height:1.08;white-space:normal}
.bn{display:flex;align-items:center;gap:14px;margin-top:10px;font-size:29px;color:#D8E1E8;white-space:nowrap}.dot{width:26px;height:26px;border-radius:50%;flex:none}
.adv{font:500 29px/1.35 "IBM Plex Sans","IBM Plex Sans Thai";color:#EEF3F7;margin:26px 4px 0}
.out{background:#17222E;border-radius:22px;padding:16px 24px 18px;margin-top:26px;color:#D8E1E8}.o1{display:flex;align-items:center;gap:14px;font-size:27px;white-space:nowrap}.o1 b{margin-left:auto;font:600 31px Anuphan,"IBM Plex Sans Thai";color:#fff}
.o1 svg{width:34px;height:34px;fill:none;stroke:#FFE9A8;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}.o2{font:500 26px/1.3 "IBM Plex Sans","IBM Plex Sans Thai";color:#EEF3F7;margin:6px 0 0 48px}
.nx{display:flex;gap:14px;margin-top:30px}.nx div{flex:1;border-top:2px solid #2C3B4A;padding-top:16px;font-size:26px;color:#B7C4CF;position:relative}.nx b{display:block;font:600 40px Anuphan,"IBM Plex Sans Thai";color:#fff;margin-top:6px}
.nx i{display:inline-block;width:18px;height:18px;border-radius:50%;margin-right:10px}.nd{font:600 30px Anuphan,"IBM Plex Sans Thai";color:#fff}.nt{position:absolute;right:6px;top:18px;font-size:25px;color:#B7C4CF}.nx small{display:block;font-size:22px;color:#8896A3;margin-top:2px}
.wk .pan{padding-top:22px}.hl{font:600 31px/1.3 Anuphan,"IBM Plex Sans Thai";color:#FFE9A8;margin:0 4px 18px}
.gr{display:grid;gap:20px 10px;align-items:center}.gr .h{text-align:center}.gr .h b{display:block;font:600 34px Anuphan,"IBM Plex Sans Thai";color:#fff}.gr .h span{font-size:23px;color:#8896A3}
.gr .l{font-size:24px;color:#B7C4CF;line-height:1.2}.gr .l small{display:block;font:400 19px "IBM Plex Mono",monospace;color:#8896A3;margin-top:3px}.gr .t{text-align:center;font:600 30px Anuphan,"IBM Plex Sans Thai";color:#fff}.gr .t small{display:block;font:400 23px "IBM Plex Sans";color:#8896A3}
.gr .r{text-align:center;font-size:24px;color:#B7C4CF}.p{border-radius:16px;text-align:center;font:600 34px/1 Anuphan,"IBM Plex Sans Thai";padding:26px 0;color:#10202F}.p.dk{color:#fff}.p.n{background:none;border:2px dashed #2C3B4A;color:#55687A;padding:24px 0}
.sep{grid-column:1/-1;height:1px;background:#22303D;margin:4px 0}.kk{display:flex;gap:10px 26px;flex-wrap:wrap;font-size:23px;color:#B7C4CF;margin:28px 4px 0}.kk i{display:inline-block;width:18px;height:18px;border-radius:5px;margin-right:9px;vertical-align:-2px}'''


def rnd(x): return int(math.floor(x + 0.5))      # half up, as the page's Math.round
def step(v): return 0 if v <= 15 else 1 if v <= 25 else 2 if int(v * 10 + 1e-9) / 10 <= 35.4 else 3 if v <= 75 else 4      # the steps of the approved advice, cut as the page cuts them (tpl.html advI)


UE, TE = [50, 100, 150, 200, 300], [15, 25, 37.5, 75]
def usq(v):      # the page's US AQI: PM2.5 cut to one decimal, the result rounded half up (tpl.html aqi, alert.py us_aqi)
    c = int(v * 10 + 1e-9) / 10
    if c > 325.4: return 500
    lo, hi, a, b = next(r for r in dp.AQB if c <= r[1])
    return rnd((b - a) / (hi - lo) * (c - lo) + a)


def lvl(v, en):
    """Colour step. English: from the US AQI number that is printed, so number and colour always agree."""
    return sum(usq(v) > e for e in UE) if en else lv_th(v)


def about(v, en):
    """A number for the eye: the nearest 5, unless that would cross a colour line (tpl.html abt5)."""
    E = UE if en else TE; bd = lambda x: sum(x > e for e in E)
    n = usq(v) if en else rnd(v); c = 5 * rnd(n / 5); l = bd(n) if en else bd(v)
    return c if bd(c) == l else n if bd(n) == l else int(v)


def words():
    """The outdoors row's words, from the page template itself."""
    import tplsrc; t = tplsrc.read()
    run = [json.loads(m) for m in re.findall(r'\boutRun:(\[[^\]]*\])', t)]
    lab = re.findall(r'(?<=[,{\s])hOut:"([^"]+)"', t); mask = re.findall(r'(?<=[,{\s])outMask:"([^"]+)"', t); unc = re.findall(r'(?<=[,{\s])uncW:"([^"]+)"', t); uncd = re.findall(r'(?<=[,{\s])uncC:"([^"]+)"', t)
    assert len(run) == 2 and all(len(x) == 4 for x in run) and len(lab) == 2 and len(mask) == 2 and len(unc) == 2 and len(uncd) == 2
    # the weekly sentence below is the weekly card's (tpl.html, ?card=week): if its wording changes there, stop here and let a person bring this file in line
    for frag in ('Unhealthy air (red) ${sE.en}.', 'unhealthy for sensitive groups (orange) ${sE.en}.', 'No rain in the forecast.', 'มีฝุ่นควันมากขึ้น (สีส้ม) ${sT.th}', 'คุณภาพอากาศมีผลกระทบต่อสุขภาพ (สีแดง) ${sT.th}', 'ไม่มีฝนในพยากรณ์'):
        assert frag in t, 'the weekly sentence in tpl.html changed: ' + frag
    return {L: dict(run=run[i], lab=lab[i], mask=mask[i], unc=unc[i], uncd=uncd[i]) for i, L in enumerate(('en', 'th'))}


class Data:
    def __init__(s, D, now):
        s.AQ = {t: v for t, v in zip(D['aq']['time'], D['aq']['pm']) if v is not None}
        s.WXT = set(D['wx']['time']); n = [None] * len(D['wx']['time']); s.HRD = {t: heat.hard(u, h) for t, u, h in zip(D['wx']['time'], D['wx'].get('uv') or n, D['wx'].get('hi') or n)}; s.day = D['day']; s.now = now; s.today = now.date(); s.hr = now.hour
        s.unc = bool(((D['aq'].get('adj') or {}).get('unc')))
        obs = D['aq'].get('obsUntil') or ''; nk = key(s.today.isoformat(), s.hr); age = None
        try: age = (datetime.fromisoformat(nk) - datetime.fromisoformat(obs)).total_seconds() / 3600
        except ValueError: pass
        fresh = obs in s.AQ and age is not None and -1 < age < 4
        s.nowpm = (s.AQ.get(obs) if fresh else s.AQ.get(nk)); s.nowpm = s.AQ.get(obs) if s.nowpm is None else s.nowpm

    def dp(s, d):      # tpl.html part(d,6,19)
        k = d.isoformat(); pm = [s.AQ[key(k, h)] for h in range(6, 19) if key(k, h) in s.AQ]
        return mean(pm) if pm and any(key(k, h) in s.WXT for h in range(6, 19)) else None

    def evp(s, d):     # tpl.html evp: (highest hour 17 to 22, when) or None
        k = d.isoformat(); v = [(s.AQ[key(k, h)], h) for h in range(17, 23) if key(k, h) in s.AQ]
        if len(v) < 5: return None
        m = max(x for x, _ in v); return m, next(h for x, h in v if x == m)

    def wx(s, d):
        try: i = s.day['time'].index(d.isoformat())
        except ValueError: return None
        if s.day['tmax'][i] is None or s.day['tmin'][i] is None: return None
        return dict(hi=rnd(s.day['tmax'][i]), lo=rnd(s.day['tmin'][i]), p=rnd(s.day['pp'][i] or 0))

    def best(s, d):
        """The first row of the "Best time outside" card for that day (tpl.html mk): (start hour, PM2.5, advice step) or None after 15:00."""
        td = d == s.today; h0 = s.hr + 1 if td else 0; k = d.isoformat()
        if h0 > 15: return None
        r = heat.window([s.AQ.get(key(k, h)) for h in range(24)], [s.HRD.get(key(k, h), 0) for h in range(24)], max(6, h0), 17, step)      # off strong sun and danger heat, as on the card
        if r is None: return None
        st = step(r[1])
        if td and s.nowpm is not None and step(s.nowpm) >= 2 and st < 2: st = 2
        return r[0], r[1], st


def scene(name, haze):
    s = open(os.path.join(HERE, name), encoding='utf-8').read()
    if haze:      # as dawn_post.scene: a veil over sky, hills and temples, and no sun
        s = s.replace('<g id="sun">', '<g id="sun" opacity="0">').replace('<!--HAZE-->', '<rect x="0" y="40" width="1200" height="600" fill="#9A8F86" opacity="%s"/>' % haze)
    return s


def dd(d, L): return '%s %d %s' % ((WD['en'] if L == 'en' else WDS)[d.weekday()], d.day, MO[L][d.month - 1])
def dm(d, L): return '%d %s' % (d.day, MO[L][d.month - 1])
def head(L, name, haze, made, h1, sub, cls=''):
    return '''<!doctype html><html lang="%s"><meta charset="utf-8"><style>%s%s%s</style><body class="%s%s">
<div class="top">%s<div class="br">%s<span>%s</span></div><h1>%s</h1><p class="sub">%s</p></div>''' % (L, dp.fonts(), dp.CSS, CSS, L, cls, scene(name, haze), W[L]['brand'], dd(made, L), h1, sub)


def day_page(X, L, TW):
    en = L == 'en'; S = US if en else TH; lv = lambda x: lvl(x, en); w = W[L]; t = TW[L]
    f = X.today if X.hr < 18 else X.today + timedelta(days=1); v = X.dp(f)
    if v is None: return None
    ev = X.evp(f); wx = X.wx(f); col = lambda x: S['col'][lv(x)]
    def blk(name, hrs, x, cls=''):
        b = S['band'][lv(x)]; n = len(re.sub('[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e]', '', b)); c = ' s' if n > 20 else ' m' if n > 11 else ''      # Thai marks above and below take no width
        return '<div class="blk"><div class="bh">%s<span>%s</span></div><p class="bw%s">%s</p><div class="bn"><i class="dot" style="background:%s"></i>%s</div></div>' % (name, hrs, c, b, col(x), w['about'] % about(x, en))
    two = blk(w['day'], '06–19' + w['h'], v) + (blk(w['eve'], w['pk'] % ('%02d:00' % ev[1]), ev[0]) if ev else '')
    import alert; adv = t['uncd'] if X.unc else alert.advice(v)[0 if en else 1]      # uncertain: the page's own line instead of advice, as on the card it replaces
    b = X.best(f); out = ''
    if b:
        s, pm, st = b; line = t['run'][max(0, st - 1)]
        if st < 4 and round(pm, 1) >= 35.5: line += ' ' + t['mask'] + ('.' if en else '')      # a mask from PM2.5 35.5 up, as on the card
        hrs = '' if st >= 4 else '<b>%02d:00–%02d:00%s</b>' % (s, s + 3, w['h'])
        out = '<div class="out"><div class="o1">%s<span>%s</span>%s</div><p class="o2">%s</p></div>' % (RUN, t['lab'], hrs, line)
    nx = ''
    for i in (1, 2, 3):
        d = f + timedelta(days=i); e = X.evp(d); a = X.dp(d); x = X.wx(d)
        if not x or (e is None and a is None): continue
        val, lab, pre = (e[0], w['evl'], '~') if e else (a, w['dayl'], '')
        nx += '<div><span class="nd">%s</span><span class="nt">%d° / %d°</span><b><i style="background:%s"></i>%s%s</b><small>%s</small></div>' % ((WD['en'] if en else WDS)[d.weekday()], x['hi'], x['lo'], col(val), pre, about(val, en), lab)
    sub = ' · '.join([w['city'], w['unit']] + (['%d° / %d°' % (wx['hi'], wx['lo']), '%s %d%%' % (w['rain'], wx['p'])] if wx else []))
    haze = .62 if step(v) >= 4 else .42 if step(v) >= 3 else 0
    return head(L, 'outdoor_bg.svg', haze, X.today, w['today'] if f == X.today else w['tom'], sub) + '''
<div class="pan"><div class="two">%s</div><p class="adv">%s</p>%s%s</div><div class="ft">%s</div></body></html>''' % (two, adv, out, '<div class="nx">%s</div>' % nx if nx else '', FT[L])


def sentence(X, ds, L, TW):
    """The weekly card's sentence (tpl.html ?card=week, wording of 24 and 26 Dec 2026): rain first, then the worst air and when."""
    en = L == 'en'; lv = lambda x: lvl(x, en)
    D_ = {d: X.dp(d) for d in ds}; E_ = {d: (X.evp(d) or (None,))[0] for d in ds}
    lvD = lambda d: max(lv(D_[d]) if D_[d] is not None else -1, lv(E_[d]) if E_[d] is not None else -1)
    air = [d for d in ds if lvD(d) >= 0]; m = max([lvD(d) for d in air] or [-1])
    rain = [d for d in ds if X.wx(d) and X.wx(d)['p'] >= 50]
    wl = (lambda d: WDL[d.weekday()]) if en else (lambda d: 'วัน' + WD['th'][d.weekday()])
    def andl(a, c, l): return l.join(a) if len(a) < 3 else c.join(a[:-1]) + l + a[-1]
    r = (('Rain likely %s.' % andl([wl(d) for d in rain], ', ', ' and ') if rain else 'No rain in the forecast.') if en
         else ('มีโอกาสฝนตกใน' + andl([wl(d) for d in rain], ' ', ' และ' if len(rain) > 2 else 'และ') if rain else 'ไม่มีฝนในพยากรณ์'))
    if X.unc: return r + ' ' + TW[L]['unc']
    h = [d for d in air if lvD(d) == m]; n = len(h)
    ev = not any(D_[d] is not None and lv(D_[d]) == m for d in h); b = [d for d in air if E_[d] is not None] if ev else air
    if not h: return r
    if n < 3: when = ('on ' + ' and '.join(wl(d) for d in h)) if en else 'ใน' + 'และ'.join(wl(d) for d in h)
    elif h[0] in b and n == len(b) - b.index(h[0]): when = ('from ' if en else 'ตั้งแต่') + wl(h[0])
    else: when = ('on %d of the next %d %s' % (n, len(b), 'evenings' if ev else 'days')) if en else '%d จาก %d วันข้างหน้า' % (n, len(b))
    if en:
        a = ('Hazardous air (maroon) %s.' % when if m >= 5 else 'Very unhealthy air (purple) %s.' % when if m == 4 else 'Unhealthy air (red) %s.' % when if m == 3
             else '%s unhealthy for sensitive groups (orange) %s.' % ('Evening air may be' if ev else 'Air', when) if m == 2 else 'Air moderate (yellow) at times.' if m == 1 else 'Good air for the next %d days.' % len(air))
    else:
        a = ('คุณภาพอากาศมีผลกระทบต่อสุขภาพ (สีแดง) ' + when if m >= 4 else ('ช่วงค่ำอาจ' if ev else '') + 'มีฝุ่นควันมากขึ้น (สีส้ม) ' + when if m == 3
             else 'คุณภาพอากาศปานกลางเป็นบางช่วง' if m == 2 else 'คุณภาพอากาศดีใน %d วันข้างหน้า' % len(air))
    return r + ' ' + a


def week_page(X, L, TW):
    en = L == 'en'; S = US if en else TH; lv = lambda x: lvl(x, en); w = W[L]
    ds = [date.fromisoformat(d) for d in X.day['time'] if d > X.today.isoformat()][:6]
    if len(ds) < 3: return None
    seen = set(); gaps = [False]
    def pill(x, pre=''):
        if x is None: gaps[0] = True; return '<div class="p n">–</div>'
        l = lv(x); seen.add(l); return '<div class="p%s" style="background:%s">%s%s</div>' % (' dk' if en and l >= 3 else '', S['col'][l], pre, about(x, en))
    g = '<div></div>' + ''.join('<div class="h"><b>%s</b><span>%s</span></div>' % ((WD['en'] if en else WDS)[d.weekday()], dm(d, L)) for d in ds)
    wx = [X.wx(d) for d in ds]
    g += '<div class="l">%s</div>' % w['hl'] + ''.join('<div class="t">%s</div>' % ('%d°<small>%d°</small>' % (x['hi'], x['lo']) if x else '') for x in wx)
    g += '<div class="l">%s</div>' % w['rn'] + ''.join('<div class="r">%s</div>' % ('%d%%' % x['p'] if x else '') for x in wx)
    g += '<div class="sep"></div><div class="l">%s<small>06–19</small></div>' % w['day'] + ''.join(pill(X.dp(d)) for d in ds)
    g += '<div class="l">%s<small>17–22</small></div>' % w['evp'] + ''.join(pill((X.evp(d) or (None,))[0], '~') for d in ds)
    kk = ''.join('<span><i style="background:%s"></i>%s</span>' % (S['col'][l], S['band'][l]) for l in sorted(seen)) + ('<span>%s</span>' % w['no'] if gaps[0] else '')
    st = [step(max(x for x in (X.dp(d), (X.evp(d) or (None,))[0]) if x is not None)) for d in ds if X.dp(d) is not None or X.evp(d)]
    haze = 0 if not st else .62 if 2 * sum(x >= 4 for x in st) >= len(st) else .42 if 2 * sum(x >= 3 for x in st) >= len(st) else 0
    sub = ' · '.join([w['city'], w['unit'], '%s – %s' % (dm(ds[0], L) if ds[0].month != ds[-1].month else str(ds[0].day), dm(ds[-1], L))])
    return head(L, 'outdoor_bg_dusk.svg', haze, X.today, w['week'] if en else w['week'] % len(ds), sub, ' wk') + '''
<div class="pan"><p class="hl">%s</p><div class="gr" style="grid-template-columns:150px repeat(%d,1fr)">%s</div><div class="kk">%s</div></div><div class="ft">%s</div></body></html>''' % (sentence(X, ds, L, TW), len(ds), g, kk, FT[L])


def draw(exe, D, now=None, out=None):
    X = Data(D, now or datetime.now(BKK)); TW = words(); made = {}
    for name, fn in (('day', day_page), ('wk', week_page)):
        for L in ('en', 'th'):
            h = fn(X, L, TW); ok = bool(h) and dp.shoot(exe, h, os.path.join(out or SITE, '%s_%s.png' % (name, L)))
            made['%s_%s' % (name, L)] = ok; print('og: new card %s_%s' % (name, L), 'made' if ok else 'not made')
    return made


if __name__ == '__main__':
    from og_make import chrome
    s = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    now = datetime.fromisoformat(sys.argv[2] + ':00:00+07:00') if len(sys.argv) > 2 else datetime.now(BKK)
    draw(chrome(), D, now, sys.argv[1])
