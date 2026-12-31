"""Topic pages for search engines, in English and Thai: /<slug>/ and /th/<slug>/.
Each answers one question people search for (smoke season, the PM2.5 forecast, Kok River arsenic, earthquakes),
with a few live figures baked in at every build and a button to the live card on the main page.
Run by site.py after the main page is written; reads ../_site/index.html (the page's data), seasons.json and
eq_hist.json; also rewrites ../_site/sitemap.xml to list every page with its language pair.
A problem here never stops the build: site.py calls it inside try/except."""
import html, json, os, re, shutil, statistics as S, datetime as dt
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.abspath('../_site')
SLUGS = ['smoke-season', 'air-quality-forecast', 'kok-river-arsenic', 'earthquakes', 'phu-chi-fa', 'mae-sai-air', 'kok-river-level', 'about']
LIM = 37.5                                       # Thai 24-hour PM2.5 standard since June 2023
BAND = {'en': ["Very good", "Good", "Moderate", "Starting to affect health", "Affects health"],
        'th': ["ดีมาก", "ดี", "ปานกลาง", "เริ่มมีผลกระทบต่อสุขภาพ", "มีผลกระทบต่อสุขภาพ"]}
DIRS = {'en': ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"],
        'th': ["เหนือ", "ตะวันออกเฉียงเหนือ", "ตะวันออก", "ตะวันออกเฉียงใต้", "ใต้", "ตะวันตกเฉียงใต้", "ตะวันตก", "ตะวันตกเฉียงเหนือ"]}
MON = {'en': "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
       'th': "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()}



def be(s):
    """Western years to Thai Buddhist years in a text: 2023-2026 becomes 2566-2569."""
    import re
    return re.sub(r'\b(19|20)\d\d\b', lambda m: str(int(m[0]) + 543), str(s))


def lvl(v): return 0 if v <= 15 else 1 if v <= 25 else 2 if v <= 37.5 else 3 if v <= 75 else 4
def e(s): return html.escape(str(s), quote=True)
def pct(a, b): return round(100 * a / b) if b else 0
def felt(m, km): return 2 if km <= 10 ** (.4 * m - .05) else 1 if m >= 2.5 and km <= min(350, 10 ** (.4 * m + .3)) else 0   # same rule as the quake card


def day(d, L, year=True):
    d = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d)[:10])
    y = f" {d.year + 543 if L == 'th' else d.year}" if year else ""
    return f"{d.day} {MON[L][d.month - 1]}{y}"


# English pages use the US AQI and its colors, Thai pages PM2.5 and Thailand's (house rule; smoke and forecast pages since 24 Dec 2026)
def ulv(v): return sum(int(v * 10 + 1e-9) / 10 > b for b in (9, 35.4, 55.4, 125.4, 225.4))
def lv(v, L): return ulv(v) if L == 'en' else lvl(v)
def col(k, L): return USC[k] if L == 'en' else f'var(--b{k})'
def num(v, L): return str(aqi(v)) if L == 'en' else f'{v:.0f}'
def lims(L): return (35.4, 55.4) if L == 'en' else (LIM, 75)          # US AQI 100 and 150; Thailand's standard and twice that


def udot(v, L): return f'<span class="dot" style="background:{col(lv(v, L), L)}"></span>{e((USB if L == "en" else BAND)[L][lv(v, L)])}'


def early_march(seasons, lim):
    """(days over lim, days with a reading) for 1 to 10 March, all past seasons."""
    o = n = 0
    for y, s in seasons.items():
        for i, v in enumerate(s['pm']):
            x = dt.date(int(y), 1, 1) + dt.timedelta(i)
            if v is not None and x.month == 3 and x.day <= 10: n += 1; o += int(v * 10 + 1e-9) / 10 > lim
    return o, n


def dot(v, L):
    b = lvl(v)
    return f'<span class="dot" style="background:var(--b{b})"></span>{e(BAND[L][b])}'


# ---------- the four pages: each returns title, description, h1, lead, live box, body, FAQ, card anchor ----------

def smoke(D, seasons, L):
    ys = sorted(seasons)
    n = min(len(seasons[y]['pm']) for y in ys)
    med = []
    for i in range(n):                                    # typical day: median of all past seasons over the week around it
        v = [seasons[y]['pm'][j] for y in ys for j in range(max(0, i - 3), min(n, i + 4)) if seasons[y]['pm'][j] is not None]
        med.append(S.median(v) if v else 0)
    d0 = dt.date(2025, 1, 1)                              # a non-leap year: day numbers line up with the card
    l1, l2 = lims(L)
    over = [i for i, m in enumerate(med) if m > l1]
    bad = [i for i, m in enumerate(med) if m > l2]
    pk = med.index(max(med))
    a, b, p = (d0 + dt.timedelta(over[0])), (d0 + dt.timedelta(over[-1])), (d0 + dt.timedelta(pk))
    ba, bb = (d0 + dt.timedelta(bad[0])), (d0 + dt.timedelta(bad[-1])) if bad else (None, None)
    rows = []
    for y in reversed(ys):
        pm = [x for x in seasons[y]['pm'] if x is not None]
        rows.append((y, sum(int(x * 10 + 1e-9) / 10 > l1 for x in pm), sum(int(x * 10 + 1e-9) / 10 > l2 for x in pm)))
    worst = max(rows, key=lambda r: r[1]); best = min(rows, key=lambda r: r[1])
    fy = (D.get('fy') or {}).get('y') or {}
    last = max(fy) if fy else None
    st = next((s for s in (D.get('st') or {}).get('list', []) if s['id'] == '57t'), None)
    t = (D.get('st') or {}).get('time', '')
    mo, mn = early_march(seasons, l1)
    # From 1 Feb 2027 (the owner's yes, 22 Dec 2026): how often a clean day turns smoky within 3 days. Checked on build/seasons.json,
    # Feb-Apr 2019-2026: US scale 93 of 219 clean days (AQI 100 or less) went over 100 within 3 days; Thai scale 110 of 256 (37.5).
    feb = dt.datetime.fromisoformat(D['gen']).astimezone(dt.timezone(dt.timedelta(hours=7))).date() >= dt.date(2027, 2, 1)
    if L == 'en':
        title = "Chiang Rai smoke season: when it starts and how bad it gets"
        desc = f"When is burning season in Chiang Rai? Typically {day(a,L,0)} to {day(b,L,0)}, worst around {day(p,L,0)}. Eight seasons of official PM2.5 data, fires by country, and today's reading."
        h1 = "Chiang Rai smoke season"
        lead = f"In a typical year the air is over US AQI 100 from about <b>{day(a,L,0)}</b> to <b>{day(b,L,0)}</b>, worst in early April. November to January is usually much cleaner."
        live = f"<p>City station, 24-hour average at {e(t[11:16])}: US AQI <b>{num(st['pm'],L)}</b> · {udot(st['pm'],L)}</p>" if st else ""
        body = [
            ("When it happens", [
                f"Typical day over US AQI 100: {day(a,L,0)} to {day(b,L,0)} (median of the {len(ys)} seasons {ys[0]} to {ys[-1]}).",
                f"Worst stretch, typically over US AQI 150: {day(ba,L,0)} to {day(bb,L,0)}. Peak around {day(p,L,0)}, near US AQI {num(max(med),L)}." if bad else f"Peak around {day(p,L,0)}, near US AQI {num(max(med),L)}.",
                "Rain ends it. The first storms of late April or May usually clear the air within days."] + ([
                "From February to April in 2019 to 2026, when a day was at AQI 100 or below, the air went over AQI 100 within the next 3 days about 4 times in 10. One clear day in smoke season doesn't mean the next few will be clear."] if feb else [])),
            ("How bad each season was", [f"Days over US AQI 100, by season (1 Jan to 15 May, city station):"] + [
                f"{y}: {o} days ({o75} over 150)" for y, o, o75 in rows] + [
                f"Worst: {worst[0]} ({worst[1]} days). Best: {best[0]} ({best[1]} days). Weather drives much of the swing."]),
            ("Where the smoke comes from", ([
                f"Fires seen by satellite in the map area, {last} season: Myanmar {fy[last]['MM']:,}, Thailand {fy[last]['TH']:,}, Laos {fy[last]['LA']:,}.",
                "Most smoke is crop and forest burning, in Thailand and across the borders. Satellites miss fires under cloud and thick smoke."] if last else [])),
            ("If you live here or are visiting", [
                "Check the hour-by-hour forecast. Smoke often builds in the evening and clears a little by afternoon.",
                "On orange days and worse, wear a well-fitted N95 or KN95 mask outdoors and keep windows shut.",
                "Get free alerts on LINE, on Telegram or as phone notifications when the air turns worse."])]
        faq = [(f"When is smoke season in Chiang Rai?", f"Typically from about {day(a,L,0)} to {day(b,L,0)}, worst in early April. Days over US AQI 150 are most common from {day(ba,L,0)} to {day(bb,L,0)}." if bad else f"Typically from about {day(a,L,0)} to {day(b,L,0)}."),
               ("Is March a good time to visit Chiang Rai?", f"The air is usually smoky by then. From 1 to 10 March, {mo} of {mn} days in {ys[0]} to {ys[-1]} were over US AQI 100, and late March to mid-April is typically worse. November to January is usually much cleaner."),
               ("What causes the smoke?", "Crop and forest burning in northern Thailand, Myanmar and Laos, trapped by dry, still air until the rains come.")]
        btn = "See this season on the live page"
    else:
        title = "ฤดูหมอกควันเชียงราย เริ่มเมื่อไร และหนักแค่ไหน"
        desc = f"ฝุ่น PM2.5 เชียงรายเกินมาตรฐานช่วงไหน โดยทั่วไป {day(a,L,0)} ถึง {day(b,L,0)} หนักสุดราว {day(p,L,0)} ข้อมูลทางการ 8 ฤดู จุดความร้อนแยกประเทศ และค่าฝุ่นวันนี้"
        h1 = "ฤดูหมอกควันเชียงราย"
        lead = f"ในปีปกติ ค่าฝุ่นเกินมาตรฐานของไทยตั้งแต่ราว <b>{day(a,L,0)}</b> ถึง <b>{day(b,L,0)}</b> หนักสุดต้นเดือนเมษายน ช่วงพฤศจิกายนถึงมกราคมอากาศมักดี"
        live = f"<p>สถานีในตัวเมือง ค่าเฉลี่ย 24 ชั่วโมง เวลา {e(t[11:16])} น.: <b>{st['pm']:.0f}</b> มคก./ลบ.ม. · {dot(st['pm'],L)}</p>" if st else ""
        body = [
            ("ช่วงเวลาที่เกิด", [
                f"ช่วงที่ค่าฝุ่นมักเกิน {LIM}: {day(a,L,0)} ถึง {day(b,L,0)} (ค่ามัธยฐานของ {len(ys)} ฤดู ปี {int(ys[0])+543} ถึง {int(ys[-1])+543})",
                f"ช่วงหนักที่สุด มักเกิน 75: {day(ba,L,0)} ถึง {day(bb,L,0)} สูงสุดราว {day(p,L,0)} ประมาณ {max(med):.0f}" if bad else f"สูงสุดราว {day(p,L,0)} ประมาณ {max(med):.0f}",
                "ฝนช่วยยุติฤดูหมอกควัน พายุฝนแรกปลายเมษายนหรือพฤษภาคมมักทำให้อากาศดีขึ้นภายในไม่กี่วัน"] + (["ช่วงกุมภาพันธ์ถึงเมษายน ปี 2562 ถึง 2569 วันที่ค่า PM2.5 ไม่เกิน 37.5 มคก./ลบ.ม. ประมาณ 4 ใน 10 ครั้ง ค่าฝุ่นจะเกิน 37.5 ภายใน 3 วันถัดไป อากาศดีหนึ่งวันในฤดูหมอกควันจึงไม่ได้แปลว่าวันถัดไปจะดีด้วย"] if feb else [])),
            ("แต่ละฤดูหนักแค่ไหน", [f"จำนวนวันที่เกิน {LIM} แยกตามฤดู (1 ม.ค. ถึง 15 พ.ค. สถานีในตัวเมือง):"] + [
                f"{int(y)+543}: {o} วัน (เกิน 75: {o75} วัน)" for y, o, o75 in rows] + [
                f"หนักที่สุด: {int(worst[0])+543} ({worst[1]} วัน) เบาที่สุด: {int(best[0])+543} ({best[1]} วัน) สภาพอากาศมีผลต่อความแตกต่างมาก"]),
            ("ควันมาจากไหน", ([
                f"จุดความร้อนจากดาวเทียมในพื้นที่แผนที่ ฤดูปี {int(last)+543}: เมียนมา {fy[last]['MM']:,} ไทย {fy[last]['TH']:,} ลาว {fy[last]['LA']:,}",
                "ควันส่วนใหญ่มาจากการเผาพื้นที่เกษตรและป่า ทั้งในไทยและข้ามพรมแดน ดาวเทียมมองไม่เห็นไฟใต้เมฆและควันหนา"] if last else [])),
            ("สำหรับคนในพื้นที่และผู้มาเยือน", [
                "ดูพยากรณ์รายชั่วโมง ควันมักสะสมช่วงเย็นและเบาลงเล็กน้อยช่วงบ่าย",
                "วันที่เป็นสีส้มหรือแดง สวมหน้ากาก N95 หรือ KN95 ให้กระชับเมื่ออยู่กลางแจ้ง และปิดหน้าต่าง",
                "รับการแจ้งเตือนฟรีทาง LINE, Telegram หรือการแจ้งเตือนบนมือถือ เมื่อคุณภาพอากาศแย่ลง"])]
        faq = [("ฤดูหมอกควันของเชียงรายอยู่ในช่วงไหน", f"โดยทั่วไปราว {day(a,L,0)} ถึง {day(b,L,0)} หนักสุดต้นเดือนเมษายน"),
               ("ไปเชียงรายเดือนมีนาคมดีไหม", f"ช่วงนั้นมักมีหมอกควันแล้ว วันที่ 1 ถึง 10 มีนาคม ปี {int(ys[0])+543} ถึง {int(ys[-1])+543} ฝุ่นเกินมาตรฐาน {mo} จาก {mn} วัน และปลายเดือนมีนาคมถึงกลางเดือนเมษายนมักหนักกว่านั้น ส่วนพฤศจิกายนถึงมกราคมฝุ่นมักน้อยกว่ามาก"),
               ("ควันเกิดจากอะไร", "ควันเกิดจากการเผาในพื้นที่เกษตรและพื้นที่ป่าในภาคเหนือของไทย เมียนมา และลาว เมื่ออากาศแห้งและลมนิ่ง ควันจึงมักสะสมอยู่จนกว่าฝนจะตก")]
        btn = "ดูข้อมูลฤดูหมอกควันปีนี้ที่หน้าหลัก"
    return title, desc, h1, lead, live, body, faq, ('raceSec', btn)


def forecast(D, L):
    lg = (D.get('log') or [])
    last = lg[-1] if lg else None
    sc = D.get('score') or {}
    bk, se = sc.get('back') or {}, sc.get('season') or {}
    if L == 'en' and se.get('us'):                         # the same tests counted on the US scale, as the front page does
        se = {**se, **se['us']}; dd = sc.get('days') or []
        bk = {'n': len(dd), 'hit': sum(ulv(r[1]) == ulv(r[3]) for r in dd), 'mhit': sum(ulv(r[2]) == ulv(r[3]) for r in dd)}
    st = next((s for s in (D.get('st') or {}).get('list', []) if s['id'] == '57t'), None)
    rows = ""
    if last:
        for d in sorted(last['f']):
            v = last['f'][d]; w = (last.get('m') or {}).get(d)
            rows += f"<tr><td>{e(day(d,L,0))}</td><td><b>{num(v,L)}</b> {udot(v,L)}</td><td>{'' if w is None else num(w,L)}</td></tr>"
    if L == 'en':
        title = "Chiang Rai PM2.5 forecast for the next 3 days, and how accurate it is"
        desc = "Tomorrow's PM2.5 and AQI for Chiang Rai city, built on the official station and checked every day. In past smoke seasons right on 7 in 10 days for the first 24 hours and 6 in 10 for the next, against about 4 in 10 for the raw world model."
        h1 = "Chiang Rai PM2.5 forecast"
        lead = "Daily air quality for the city for the next three days, in US AQI worked out from 24-hour PM2.5, beside the worldwide model it starts from. Hour by hour is on the live page."
        live = (f"<p>Forecast made {e(day(last['d'],L))}:</p><table><tr><th>Day</th><th>This page, US AQI</th><th>Worldwide model</th></tr>{rows}</table>" if rows else "") + \
               (f"<p>City station, 24-hour average: US AQI <b>{num(st['pm'],L)}</b> · {udot(st['pm'],L)}</p>" if st else "")
        body = [
            ("How accurate it is", [x for x in [
                f"Smoke seasons {se['years']} ({se['n']} days), right color for the first 24 hours: this page {pct(se['hit'],se['n'])}%, worldwide model {pct(se['mhit'],se['n'])}%, guessing \"no change\" {pct(se['phit'],se['n'])}%." if se.get('n') else None,
                f"For the 24 hours after that: this page {pct(se['h2'],se['n'])}%, worldwide model {pct(se['m2'],se['n'])}%, guessing \"no change\" {pct(se['p2'],se['n'])}%. What the page calls tomorrow falls between the two." if se.get('h2') else None,
                f"Last {bk['n']} days: this page {bk['hit']} of {bk['n']}, worldwide model {bk['mhit']} of {bk['n']}." if bk.get('n') else None,
                "These are tests on past days. The live record started 11 Dec 2026 and is shown on the live page as it grows.",
                "Weak spot: the days the air turns. It catches some rises and falls, not most."] if x]),
            ("How it works", [
                "Start from the city station's last 24 hours (the official Pollution Control Department station).",
                "Add half the change the worldwide model (CAMS, from Open-Meteo) expects. The raw model reads low here.",
                "Hour by hour it follows the city's own daily rhythm, so it shows the usual evening rise. How high a given evening goes can still be off.",
                "Everything is checked against what the station later measures. The method and data are public."])]
        faq = [("How accurate is the Chiang Rai air forecast?", f"In past smoke seasons this page had the right color for the first 24 hours on {pct(se.get('hit',0),se.get('n',0))}% of days, and for the 24 hours after that on {pct(se.get('h2',0),se.get('n',0))}%. The raw worldwide model was right on {pct(se.get('mhit',0),se.get('n',0))}%. Guessing that nothing changes does about as well as this page." if se.get('n') else "It is checked daily against the official station."),
               ("Where does the forecast come from?", "The official city station's last 24 hours plus half the change the CAMS worldwide model expects.")]
        btn = "Open the hour-by-hour forecast"
    else:
        title = "พยากรณ์ฝุ่น PM2.5 เชียงราย 3 วันข้างหน้า และแม่นแค่ไหน"
        desc = "พยากรณ์ฝุ่น PM2.5 ตัวเมืองเชียงรายวันพรุ่งนี้ อิงสถานีตรวจวัดทางการ ตรวจสอบทุกวัน ในฤดูหมอกควันที่ผ่านมา ช่วง 24 ชั่วโมงแรกถูกราว 2 ใน 3 วัน ช่วงถัดไปถูกราวครึ่งหนึ่ง เทียบกับ 3 ใน 10 ของแบบจำลองโลก"
        h1 = "พยากรณ์ฝุ่น PM2.5 เชียงราย"
        lead = "ค่าฝุ่นเฉลี่ย 24 ชั่วโมงของตัวเมือง 3 วันข้างหน้า เทียบกับแบบจำลองโลกที่ใช้เป็นจุดตั้งต้น รายชั่วโมงดูได้ที่หน้าหลัก"
        live = (f"<p>พยากรณ์เมื่อ {e(day(last['d'],L))}:</p><table><tr><th>วัน</th><th>หน้านี้</th><th>แบบจำลองโลก</th></tr>{rows}</table>" if rows else "") + \
               (f"<p>สถานีในตัวเมือง ค่าเฉลี่ย 24 ชั่วโมง: <b>{st['pm']:.0f}</b> · {dot(st['pm'],L)}</p>" if st else "")
        body = [
            ("แม่นแค่ไหน", [x for x in [
                f"ฤดูหมอกควันปี {be(se['years'])} ({se['n']} วัน) ทายสีของ 24 ชั่วโมงแรกถูก: หน้านี้ {pct(se['hit'],se['n'])}% แบบจำลองโลก {pct(se['mhit'],se['n'])}% เดาว่าไม่เปลี่ยนแปลง {pct(se['phit'],se['n'])}%" if se.get('n') else None,
                f"24 ชั่วโมงถัดไป: หน้านี้ {pct(se['h2'],se['n'])}% แบบจำลองโลก {pct(se['m2'],se['n'])}% เดาว่าไม่เปลี่ยนแปลง {pct(se['p2'],se['n'])}% ส่วนคำว่าพรุ่งนี้บนหน้าเว็บอยู่ระหว่างสองช่วงนี้" if se.get('h2') else None,
                f"{bk['n']} วันล่าสุด: หน้านี้ถูก {bk['hit']} จาก {bk['n']} วัน แบบจำลองโลก {bk['mhit']} จาก {bk['n']} วัน" if bk.get('n') else None,
                "ตัวเลขเหล่านี้ทดสอบกับวันที่ผ่านมา ผลจริงเริ่มบันทึก 11 ธ.ค. 2569 และแสดงบนหน้าหลัก",
                "จุดอ่อน: วันที่ระดับฝุ่นเปลี่ยน ซึ่งทายถูกได้เพียงบางวัน ไม่ใช่ส่วนใหญ่"] if x]),
            ("ทำงานอย่างไร", [
                "เริ่มจากค่า 24 ชั่วโมงล่าสุดของสถานีในตัวเมือง (สถานีของกรมควบคุมมลพิษ)",
                "บวกครึ่งหนึ่งของการเปลี่ยนแปลงที่แบบจำลองโลก (CAMS ผ่าน Open-Meteo) คาดไว้ ค่าจากแบบจำลองโดยตรงมักต่ำกว่าความจริงในพื้นที่นี้",
                "รายชั่วโมงใช้จังหวะประจำวันของตัวเมืองเอง จึงแสดงช่วงค่ำที่ฝุ่นมักสูงขึ้น แต่ค่าสูงสุดที่เราคาดไว้สำหรับแต่ละคืนยังคลาดเคลื่อนได้",
                "ทุกค่าตรวจกับค่าที่สถานีวัดได้ภายหลัง วิธีและข้อมูลเปิดเผยทั้งหมด"])]
        faq = [("พยากรณ์ฝุ่นเชียงรายแม่นแค่ไหน", f"ในฤดูหมอกควันที่ผ่านมา หน้านี้ทายสีของ 24 ชั่วโมงแรกถูก {pct(se.get('hit',0),se.get('n',0))}% ของจำนวนวัน และ 24 ชั่วโมงถัดไปถูก {pct(se.get('h2',0),se.get('n',0))}% แบบจำลองโลกถูก {pct(se.get('mhit',0),se.get('n',0))}% การเดาว่าไม่เปลี่ยนแปลงก็ถูกใกล้เคียงกับหน้านี้" if se.get('n') else "ตรวจสอบทุกวันกับสถานีทางการ"),
               ("พยากรณ์มาจากไหน", "ค่า 24 ชั่วโมงล่าสุดของสถานีในตัวเมือง บวกครึ่งหนึ่งของการเปลี่ยนแปลงที่แบบจำลองโลก CAMS คาดไว้")]
        btn = "เปิดพยากรณ์รายชั่วโมง"
    return title, desc, h1, lead, live, body, faq, ('airSec', btn)


def kok(D, L):
    rv = D.get('river') or {}
    rd, tap = rv.get('round') or {}, rv.get('tap') or {}
    rp = D.get('riverPts') or {}
    lim = float(rp.get('limit') or 0.010)
    names = {p['c']: p for p in rp.get('pts', [])}
    hist = []
    for r in reversed(rp.get('rounds', [])[-8:]):
        vals = {k: v for k, v in r.get('v', {}).items() if v and v[0] not in '<-n'}
        ov = [k for k, v in vals.items() if re.fullmatch(r'[0-9.]+', v) and float(v) > lim]
        top = max(ov, key=lambda k: float(vals[k])) if ov else None
        hist.append((r, len(r.get('v', {})), ov, top, vals.get(top)))
    def hline(r, n, ov, top, val):
        when = f"{day(r['a'],L,0)} – {day(r['b'],L)}"
        if L == 'en': return f"Round {r['n']}, {when}: " + (f"<b>{len(ov)} of {n}</b> points over, highest {e(names.get(top,{}).get('en',top))} {val}" if ov else f"all {n} points within the limit")
        return f"ครั้งที่ {r['n']} {when}: " + (f"<b>เกิน {len(ov)} จาก {n}</b> จุด สูงสุด {e(names.get(top,{}).get('th',top))} {val}" if ov else f"ทั้ง {n} จุดอยู่ในเกณฑ์")
    src = rv.get('round', {}).get('url') or "https://epo01.pcd.go.th/th/information/more/358"
    if L == 'en':
        title = "Kok River arsenic: latest official test results"
        desc = f"Arsenic in the Kok River at Chiang Rai: the latest Pollution Control Department round ({rd.get('when_en','')}), every round since March 2025."
        h1 = "Kok River arsenic"
        lead = e(rd.get('text_en', ''))
        live = ""   # no tap-water figure here (22 Dec 2026 rule): the measured result stays only in the Kok card's Tap water tab
        body = [("Recent rounds", [hline(*h) for h in hist] + [f"Limit {lim:.3f} mg/L. Source: <a href=\"{e(src)}\">Pollution Control Department reports</a>."]),
                ("What it means", ([e(rd['note_en'])] if rd.get('note_en') else []) + [
                    "The highest readings are often at the Myanmar border (Tha Ton), so the arsenic is coming from upstream.",
                    "Don't drink or cook with untreated river water.",
                    "Skip river shellfish; follow Fisheries notices on fish.",
                    "The WHO says water with arsenic in it can still be used for bathing and washing clothes. Low-arsenic water matters for drinking and cooking.",
                    "Skin irritation after river contact: call 1422 (disease control).",
                    "New official results appear here and in the free alerts, usually 3 to 4 weeks after sampling."])]
        faq = [("Is the Kok River safe to swim in?", "The WHO says water with arsenic in it can still be used for bathing; the concern is drinking and cooking with it. If your skin is irritated after river contact, call 1422. Check the latest round for the point nearest you."),
               ("Is Chiang Rai tap water safe from arsenic?", "We don't rate tap water. The latest figure published by the waterworks, with its date and source, is in the Kok River card's Tap water tab. If you have doubts, use bottled or filtered water for drinking and cooking.")]
        btn = "Open the Kok River map"
    else:
        title = "สารหนูแม่น้ำกก ผลตรวจทางการล่าสุด"
        desc = f"สารหนูในแม่น้ำกก จังหวัดเชียงราย ผลตรวจรอบล่าสุดของกรมควบคุมมลพิษ ({rd.get('when_th','')}) ทุกรอบตั้งแต่มีนาคม 2568"
        h1 = "สารหนูในแม่น้ำกก"
        lead = e(rd.get('text_th', ''))
        live = ""
        body = [("ผลตรวจรอบล่าสุด", [hline(*h) for h in hist] + [f"ค่ามาตรฐาน {lim:.3f} มก./ล. ที่มา: <a href=\"{e(src)}\">รายงานของกรมควบคุมมลพิษ</a>"]),
                ("หมายความว่าอย่างไร", ([e(rd['note_th'])] if rd.get('note_th') else []) + [
                    "ค่าสูงสุดมักอยู่ที่ชายแดนเมียนมา (ท่าตอน) แสดงว่าสารหนูมาจากต้นน้ำ",
                    "อย่าดื่มน้ำจากแม่น้ำที่ยังไม่ผ่านการบำบัด และอย่านำมาประกอบอาหาร",
                    "หลีกเลี่ยงการกินหอยจากแม่น้ำ และติดตามประกาศของกรมประมงเรื่องปลา",
                    "องค์การอนามัยโลก (WHO) ระบุว่าน้ำที่มีสารหนูยังใช้อาบน้ำและซักผ้าได้ ส่วนน้ำดื่มและน้ำประกอบอาหารควรเป็นน้ำที่มีสารหนูต่ำ",
                    "หากผิวหนังระคายเคืองหลังสัมผัสน้ำในแม่น้ำ โทร 1422 (กรมควบคุมโรค)",
                    "ผลทางการรอบใหม่จะขึ้นที่นี่และในการแจ้งเตือนฟรี โดยปกติ 3 ถึง 4 สัปดาห์หลังเก็บตัวอย่าง"])]
        faq = [("เล่นน้ำในแม่น้ำกกปลอดภัยไหม", "องค์การอนามัยโลกระบุว่าน้ำที่มีสารหนูยังใช้อาบน้ำได้ แต่สิ่งที่น่ากังวลที่สุดคือการใช้น้ำดังกล่าวดื่มและประกอบอาหาร หากผิวหนังระคายเคืองหลังสัมผัสน้ำในแม่น้ำ ให้โทร 1422 ดูผลตรวจล่าสุดจากจุดเก็บตัวอย่างใกล้คุณ"),
               ("น้ำประปาเชียงรายมีสารหนูไหม", "เราไม่ประเมินความปลอดภัยของน้ำประปา ตัวเลขล่าสุดที่การประปาเผยแพร่ พร้อมวันที่และแหล่งที่มา อยู่ในแท็บ \"น้ำประปา\" ของการ์ดแม่น้ำกก ถ้าไม่แน่ใจ ใช้น้ำขวดหรือน้ำกรองสำหรับดื่มและประกอบอาหาร")]
        btn = "เปิดแผนที่แม่น้ำกก"
    return title, desc, h1, lead, live, body, faq, ('rvSec', btn)


def quakes(D, hist, L):
    ev = (D.get('eq') or {}).get('ev') or []
    now = dt.datetime.fromisoformat(D['gen']).astimezone(dt.timezone(dt.timedelta(hours=7))).replace(tzinfo=None)
    rec = [x for x in ev if (now - dt.datetime.fromisoformat(x[0])).days < 30]
    rf = [x for x in rec if felt(x[1], x[5])]
    big = max(rec, key=lambda x: x[1]) if rec else None
    hv = (hist or {}).get('ev') or []
    hf = sorted([x for x in hv if felt(x[1], x[4]) == 2], key=lambda x: x[0], reverse=True)
    frm = (hist or {}).get('from', 1976)
    cl = min(hf, key=lambda x: x[4]) if hf else None
    def hl(x): return (f"{day(x[0],L)}: magnitude {x[1]}, {x[4]} km {DIRS[L][x[5]]}" if L == 'en' else f"{day(x[0],L)}: ขนาด {x[1]} ห่าง {x[4]} กม. ทางทิศ{DIRS[L][x[5]]}")
    def rl(x): return (f"{day(x[0],L)} {x[0][11:16]}: magnitude {x[1]}, {x[5]} km {DIRS[L][x[6]]}" if L == 'en' else f"{day(x[0],L)} {x[0][11:16]} น.: ขนาด {x[1]} ห่าง {x[5]} กม. ทางทิศ{DIRS[L][x[6]]}")
    if L == 'en':
        title = "Earthquakes felt in Chiang Rai: today, this month and since 1976"
        desc = f"Was that an earthquake in Chiang Rai? Quakes in the last 30 days near Chiang Rai and in Myanmar and Laos, which ones could be felt in the city, and the strong ones since {frm}."
        h1 = "Earthquakes and Chiang Rai"
        lead = f"<b>{len(rec)}</b> quakes on the map in the last 30 days" + (f", <b>{len(rf)}</b> strong or close enough to be felt in the city." if rf else ", none likely felt in the city.")
        live = "".join(f"<p>{e(rl(x))} · {'likely felt' if felt(x[1],x[5])==2 else 'may have been felt lightly'}</p>" for x in rf[-5:]) or \
               (f"<p>Largest in 30 days: {e(rl(big))}.</p>" if big else "")
        body = [(f"Quakes likely felt in the city since {frm} (magnitude 5.5 or more)", [e(hl(x)) for x in hf] + ["Northern Thailand sits near active faults in Myanmar and Laos. Strong shaking in the city is rare; light shaking from distant big quakes is more common."]),
                ("How \"felt\" is decided", [
                    "A quake counts as likely felt when it is big enough for its distance from the city; smaller or farther ones may be felt lightly on upper floors.",
                    "Source: Thai Meteorological Department, with US Geological Survey for history. Lists can lag minutes to hours.",
                    "Felt quake alerts go out on LINE, on Telegram and as phone notifications, day or night."])]
        faq = [("Was there an earthquake in Chiang Rai today?", "The live quake card shows every quake on the map for the last 30 days, updated every hour and sooner after a felt quake."),
               ("Does Chiang Rai get strong earthquakes?", f"Rarely. Since {frm}, {len(hf)} quakes of magnitude 5.5 or more were likely felt in the city. The closest was magnitude {cl[1]}, {cl[4]} km {DIRS[L][cl[5]]} of the city, on {day(cl[0],L)}{' (the Mae Lao quake)' if cl[0] == '2014-05-05' else ''}." if hf else "Rarely.")]
        btn = "Open the earthquake map"
    else:
        title = "แผ่นดินไหวที่รู้สึกได้ในเชียงราย วันนี้ เดือนนี้ และตั้งแต่ปี 2519"
        desc = f"แผ่นดินไหวเชียงรายวันนี้ รายการแผ่นดินไหว 30 วันล่าสุดใกล้เชียงราย เมียนมา และลาว ครั้งไหนน่าจะรู้สึกได้ในตัวเมือง และครั้งรุนแรงตั้งแต่ปี {frm+543}"
        h1 = "แผ่นดินไหวกับเชียงราย"
        lead = f"30 วันล่าสุดมีแผ่นดินไหวบนแผนที่ <b>{len(rec)}</b> ครั้ง" + (f" <b>{len(rf)}</b> ครั้งแรงหรือใกล้พอที่จะรู้สึกได้ในตัวเมือง" if rf else " ไม่มีครั้งที่น่าจะรู้สึกได้ในตัวเมือง")
        live = "".join(f"<p>{e(rl(x))} · {'น่าจะรู้สึกได้' if felt(x[1],x[5])==2 else 'อาจรู้สึกได้เล็กน้อย'}</p>" for x in rf[-5:]) or \
               (f"<p>แผ่นดินไหวครั้งใหญ่ที่สุดในรอบ 30 วัน เกิดเมื่อ {e(day(big[0],L))} เวลา {big[0][11:16]} น. ขนาด {big[1]} ห่างออกไป {big[5]} กม. ทางทิศ{DIRS[L][big[6]]}</p>" if big else "")
        body = [(f"แผ่นดินไหวที่น่าจะรู้สึกได้ในตัวเมืองตั้งแต่ปี {frm+543} (ขนาด 5.5 ขึ้นไป)", [e(hl(x)) for x in hf] + ["ภาคเหนือของไทยอยู่ใกล้รอยเลื่อนมีพลังในเมียนมาและลาว ในตัวเมืองไม่ค่อยเกิดแรงสั่นสะเทือนรุนแรง แต่ที่พบบ่อยกว่าคือแรงสั่นสะเทือนเบา ๆ จากแผ่นดินไหวขนาดใหญ่ที่เกิดขึ้นไกลออกไป"]),
                ("ตัดสินอย่างไรว่า \"รู้สึกได้\"", [
                    "นับว่าน่าจะรู้สึกได้เมื่อขนาดใหญ่พอสำหรับระยะห่างจากตัวเมือง ครั้งที่เล็กหรือไกลกว่าอาจรู้สึกได้เล็กน้อยบนชั้นสูง",
                    "ที่มา: กรมอุตุนิยมวิทยา และสำนักงานสำรวจธรณีวิทยาสหรัฐฯ สำหรับข้อมูลย้อนหลัง ข้อมูลอาจล่าช้าตั้งแต่ไม่กี่นาทีถึงหลายชั่วโมง",
                    "การแจ้งเตือนแผ่นดินไหวที่รู้สึกได้ส่งทาง LINE, Telegram และการแจ้งเตือนบนมือถือ ทั้งกลางวันและกลางคืน"])]
        faq = [("วันนี้เชียงรายมีแผ่นดินไหวไหม", "การ์ดแผ่นดินไหวบนหน้าหลักแสดงทุกครั้งบนแผนที่ใน 30 วันล่าสุด อัปเดตทุกชั่วโมง และเร็วขึ้นหลังแผ่นดินไหวที่รู้สึกได้"),
               ("เชียงรายมีแผ่นดินไหวรุนแรงไหม", f"ไม่บ่อย ตั้งแต่ปี {frm+543} มีแผ่นดินไหวขนาด 5.5 ขึ้นไปที่น่าจะรู้สึกได้ในตัวเมือง {len(hf)} ครั้ง ครั้งที่ใกล้ที่สุดคือขนาด {cl[1]} ห่าง {cl[4]} กม. ทางทิศ{DIRS[L][cl[5]]} เมื่อ {day(cl[0],L)}{' (แผ่นดินไหวแม่ลาว)' if cl[0] == '2014-05-05' else ''}" if hf else "ไม่บ่อย")]
        btn = "เปิดแผนที่แผ่นดินไหว"
    return title, desc, h1, lead, live, body, faq, ('eqSec', btn)


# ---------- pictures: static SVG drawn at build time (no script, readable by search engines); colors are the page's own tokens ----------
VW = 400                                                   # viewBox width; the picture scales to the column, max 600 px


def svg(h, inner, label):
    return f'<svg class="viz" viewBox="0 0 {VW} {h}" role="img" aria-label="{e(label)}">{inner}</svg>'


def stripes(seasons, L, cur=None):
    """One row per season, one sliver per day from 1 Jan to 15 May, in the air colors; 'Typical' on top."""
    ys = sorted(seasons, reverse=True)
    n = min(len(seasons[y]['pm']) for y in ys)
    med = []
    for i in range(n):
        v = [seasons[y]['pm'][j] for y in ys for j in range(max(0, i - 3), min(n, i + 4)) if seasons[y]['pm'][j] is not None]
        med.append(S.median(v) if v else None)
    rows = [("Typical" if L == 'en' else "ปกติ", med, True)] + [(y if L == 'en' else str(int(y) + 543), seasons[y]['pm'], False) for y in ys]
    x0, w, rh, gap, top = 44, VW - 48, 14, 3, 16
    dw = w / n
    out = []
    d0 = dt.date(2025, 1, 1)
    for m in range(5):                                     # month ticks
        i = (dt.date(2025, m + 1, 1) - d0).days
        out.append(f'<text class="ax" x="{x0 + i * dw + 2:.1f}" y="10">{MON[L][m]}</text><line class="gr" x1="{x0 + i * dw:.1f}" x2="{x0 + i * dw:.1f}" y1="12" y2="{top + len(rows) * (rh + gap) + (6 if True else 0)}"/>')
    y = top
    for k, (name, pm, typ) in enumerate(rows):
        out.append(f'<text class="lb{" b" if typ else ""}" x="{x0 - 6}" y="{y + rh - 3}" text-anchor="end">{e(name)}</text>')
        for i in range(n):
            v = pm[i] if i < len(pm) else None
            dd = d0 + dt.timedelta(i)
            tip = f"{name} · {day(dd, L, 0)}: " + (num(v, L) if v is not None else ("no data" if L == 'en' else "ไม่มีข้อมูล"))
            fill = col(lv(v, L), L) if v is not None else "var(--soft)"
            out.append(f'<rect x="{x0 + i * dw:.2f}" y="{y}" width="{dw + .3:.2f}" height="{rh}" style="fill:{fill}"><title>{e(tip)}</title></rect>')
        y += rh + gap + (6 if typ else 0)
    h = y + 2
    return svg(h, "".join(out), "Daily PM2.5, 1 January to 15 May, each season" if L == 'en' else "ค่าฝุ่น PM2.5 รายวัน 1 ม.ค. ถึง 15 พ.ค. ของแต่ละฤดู")


def key(L):
    return '<p class="key">' + "".join(f'<span><i style="background:{col(i, L)}"></i>{e(b)}</span>' for i, b in enumerate((USB if L == 'en' else BAND)[L])) + '</p>'


def fy_lines(fy, L):
    """Fires per season by country, three lines, direct labels at the right end."""
    ys = sorted(fy)
    C = [("MM", "Myanmar" if L == 'en' else "เมียนมา", "--cMM"), ("TH", "Thailand" if L == 'en' else "ไทย", "--cTH"), ("LA", "Laos" if L == 'en' else "ลาว", "--cLA")]
    mx = max(fy[y][c] for y in ys for c, _, _ in C)
    mx = (int(mx / 10000) + 1) * 10000
    x0, x1, y0, y1 = 40, VW - 70, 10, 150
    X = lambda i: x0 + (x1 - x0) * i / (len(ys) - 1)
    Y = lambda v: y1 - (y1 - y0) * v / mx
    out = []
    for t in range(0, mx + 1, 10000):
        out.append(f'<line class="gr" x1="{x0}" x2="{x1}" y1="{Y(t):.1f}" y2="{Y(t):.1f}"/><text class="ax" x="{x0 - 4}" y="{Y(t) + 4:.1f}" text-anchor="end">{t // 1000}k</text>')
    for i, y in enumerate(ys):
        if i % 2 == 0 or i == len(ys) - 1: out.append(f'<text class="ax" x="{X(i):.1f}" y="{y1 + 14}" text-anchor="middle">{y if L == "en" else int(y) + 543}</text>')
    ends = []
    for c, name, col in C:
        pts = " ".join(f"{X(i):.1f},{Y(fy[y][c]):.1f}" for i, y in enumerate(ys))
        out.append(f'<polyline points="{pts}" style="fill:none;stroke:var({col});stroke-width:2;stroke-linejoin:round"/>')
        for i, y in enumerate(ys):
            out.append(f'<circle cx="{X(i):.1f}" cy="{Y(fy[y][c]):.1f}" r="3" style="fill:var({col});stroke:var(--surface);stroke-width:1.5"><title>{e(name)} {y if L == "en" else int(y) + 543}: {fy[y][c]:,}</title></circle>')
        ends.append([Y(fy[ys[-1]][c]), name, col])
    ends.sort()
    for k in range(1, len(ends)):                          # keep end labels at least 13 px apart
        ends[k][0] = max(ends[k][0], ends[k - 1][0] + 13)
    for yy, name, col in ends:
        out.append(f'<text class="lb" x="{x1 + 8}" y="{yy + 4:.1f}">{e(name)}</text>')
    return svg(y1 + 20, "".join(out), "Fires seen by satellite each season, by country" if L == 'en' else "จุดความร้อนแต่ละฤดู แยกประเทศ")


def fc_chart(D, L):
    """Last 21 days measured (dots in their air color on a line) and the next 3 days forecast: this page and the world model."""
    yr, lg = D.get('year') or {}, (D.get('log') or [])
    if not yr.get('pm') or not lg: return ""
    d0 = dt.date.fromisoformat(yr['d0'])
    meas = [(d0 + dt.timedelta(i), v) for i, v in enumerate(yr['pm']) if v is not None][-21:]
    last = lg[-1]
    fc = sorted((dt.date.fromisoformat(k), v) for k, v in last['f'].items())
    wm = sorted((dt.date.fromisoformat(k), v) for k, v in (last.get('m') or {}).items())
    days = [d for d, _ in meas] + [d for d, _ in fc]
    a, b = min(days), max(days)
    span = (b - a).days or 1
    vals = [v for _, v in meas + fc + wm]
    mx = max(50, (int(max(vals) / 25) + 1) * 25)
    x0, x1, y0, y1 = 30, VW - 74, 8, 160
    X = lambda d: x0 + (x1 - x0) * (d - a).days / span
    Y = lambda v: y1 - (y1 - y0) * min(v, mx) / mx
    out = []
    bands = ((0, 9, 0), (9, 35.4, 1), (35.4, 55.4, 2), (55.4, 125.4, 3), (125.4, 225.4, 4), (225.4, 999, 5)) if L == 'en' else ((0, 15, 0), (15, 25, 1), (25, 37.5, 2), (37.5, 75, 3), (75, 999, 4))
    for lo, hi, k in bands:   # faint air-color bands behind
        if lo >= mx: break
        out.append(f'<rect x="{x0}" y="{Y(min(hi, mx)):.1f}" width="{x1 - x0}" height="{Y(lo) - Y(min(hi, mx)):.1f}" style="fill:{col(k, L)};opacity:.13"/>')
    for t, tl in ((9, 50), (35.4, 100), (55.4, 150), (125.4, 200), (225.4, 300)) if L == 'en' else ((15, 15), (25, 25), (37.5, 37.5), (75, 75)):
        if t < mx: out.append(f'<text class="ax" x="{x0 - 4}" y="{Y(t) + 4:.1f}" text-anchor="end">{tl:g}</text>')
    today = meas[-1][0]
    out.append(f'<line class="gr" x1="{X(today):.1f}" x2="{X(today):.1f}" y1="{y0}" y2="{y1}" style="stroke-dasharray:2 3"/>')
    out.append(f'<polyline points="{" ".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in meas)}" style="fill:none;stroke:var(--ink2);stroke-width:2"/>')
    for d, v in meas:
        out.append(f'<circle cx="{X(d):.1f}" cy="{Y(v):.1f}" r="3.5" style="fill:{col(lv(v, L), L)};stroke:var(--surface);stroke-width:1.5"><title>{e(day(d,L,0))}: {num(v, L)}</title></circle>')
    j = [(today, meas[-1][1])]
    out.append(f'<polyline points="{" ".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in j + wm)}" style="fill:none;stroke:var(--ink3);stroke-width:1.5;stroke-dasharray:3 3"/>')
    out.append(f'<polyline points="{" ".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in j + fc)}" style="fill:none;stroke:var(--accent);stroke-width:2.5;stroke-dasharray:6 4"/>')
    for d, v in fc:
        out.append(f'<circle cx="{X(d):.1f}" cy="{Y(v):.1f}" r="4.5" style="fill:{col(lv(v, L), L)};stroke:var(--accent);stroke-width:2"><title>{e(day(d,L,0))}: {num(v, L)}</title></circle>')
    for d, v in wm:
        out.append(f'<circle cx="{X(d):.1f}" cy="{Y(v):.1f}" r="3" style="fill:var(--surface);stroke:var(--ink3);stroke-width:1.5"><title>{e(day(d,L,0))}: {num(v, L)}</title></circle>')
    lab = [[Y(fc[-1][1]), "This page" if L == 'en' else "หน้านี้", "lb b"], [Y(wm[-1][1]) if wm else 0, "World model" if L == 'en' else "แบบจำลองโลก", "lb m"]]
    if not wm: lab = lab[:1]
    lab.sort()
    for k in range(1, len(lab)): lab[k][0] = max(lab[k][0], lab[k - 1][0] + 13)
    for yy, t, c in lab: out.append(f'<text class="{c}" x="{x1 + 8}" y="{yy + 4:.1f}">{e(t)}</text>')
    out.append(f'<text class="ax" x="{X(a):.1f}" y="{y1 + 14}">{e(day(a,L,0))}</text><text class="ax" x="{X(today):.1f}" y="{y1 + 14}" text-anchor="middle">{"today" if L == "en" else "วันนี้"}</text><text class="ax" x="{X(b):.1f}" y="{y1 + 14}" text-anchor="end">{e(day(b,L,0))}</text>')
    return svg(y1 + 20, "".join(out), "Air quality in US AQI, last three weeks measured and the next three days forecast" if L == 'en' else "ค่าฝุ่น PM2.5 ที่วัดได้ในช่วง 3 สัปดาห์ที่ผ่านมา และค่าพยากรณ์ 3 วันข้างหน้า")


def acc_bars(se, L):
    """Next day's color right, smoke seasons: this page, same as yesterday, world model."""
    if not se.get('n'): return ""
    R = [("This page" if L == 'en' else "หน้านี้", se['hit'], "var(--accent)"), ("No change" if L == 'en' else "เดาว่าไม่เปลี่ยน", se['phit'], "var(--ink3)"),
         ("World model" if L == 'en' else "แบบจำลองโลก", se['mhit'], "var(--ink3)")]
    x0, x1, rh = 128, VW - 40, 22
    out = []
    for k, (name, hit, col) in enumerate(R):
        y = 4 + k * (rh + 10); p = pct(hit, se['n']); w = (x1 - x0) * p / 100
        out.append(f'<text class="lb{" b" if k == 0 else ""}" x="{x0 - 8}" y="{y + 15}" text-anchor="end">{e(name)}</text>'
                   f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="{rh}" rx="4" style="fill:var(--soft)"/>'
                   f'<rect x="{x0}" y="{y}" width="{w:.1f}" height="{rh}" rx="4" style="fill:{col}"><title>{e(name)}: {hit} of {se["n"]}</title></rect>'
                   f'<text class="lb b" x="{x0 + w + 6:.1f}" y="{y + 15}">{p}%</text>')
    return svg(4 + 3 * (rh + 10), "".join(out), "Share of days with the right air color for the first 24 hours" if L == 'en' else "สัดส่วนวันที่ทายสี 24 ชั่วโมงแรกถูก")


def kok_grid(rp, L):
    """Every official round (rows, newest on top) at each Kok River point (columns, upstream to downstream): over the limit, at it, under it, or not sampled."""
    pts, rounds = rp.get('pts') or [], rp.get('rounds') or []
    if not pts or not rounds: return "", ""
    lim = float(rp.get('limit') or 0.010)
    codes = [p['c'] for p in pts]
    x0, cw, rh, top = 70, (VW - 84) / len(codes), 11, 26
    out = []
    for j, p in enumerate(pts):
        cx = x0 + j * cw + cw / 2
        out.append(f'<text class="ax{" b" if p.get("city") else ""}" x="{cx:.1f}" y="24" text-anchor="middle">{j + 1}</text>')
    cj = [j for j, p in enumerate(pts) if p.get('city')]
    if cj:                                                 # one bracket over the city's points
        a, b = x0 + cj[0] * cw + 2, x0 + (cj[-1] + 1) * cw - 2
        out.append(f'<path class="gr" d="M{a:.1f} 14V11H{b:.1f}V14" style="fill:none"/><text class="ax b" x="{(a + b) / 2:.1f}" y="8" text-anchor="middle">{"city" if L == "en" else "ตัวเมือง"}</text>')
    for i, r in enumerate(reversed(rounds)):
        y = top + 4 + i * (rh + 2)
        out.append(f'<text class="ax" x="{x0 - 6}" y="{y + 9}" text-anchor="end">{int(r["a"][8:10])} {e(MON[L][int(r["a"][5:7]) - 1])} {(int(r["a"][:4]) + (543 if L == "th" else 0)) % 100:02d}</text>')
        for j, c in enumerate(codes):
            v = (r.get('v') or {}).get(c)
            if v and re.fullmatch(r'[0-9.]+', v):
                f = float(v); k = 4 if f > lim else 2
            elif v and v.startswith('<'): k = 1
            else: k = None
            name = pts[j]['en' if L == 'en' else 'th']
            tip = f"{name} · {day(r['b'], L)}: " + (v if v and k else ("not sampled" if L == 'en' else "ไม่ได้เก็บตัวอย่าง"))
            fill = f"var(--b{k})" if k is not None else "var(--soft)"
            out.append(f'<rect x="{x0 + j * cw + 1:.1f}" y="{y}" width="{cw - 2:.1f}" height="{rh}" rx="2" style="fill:{fill}"><title>{e(tip)}</title></rect>')
    h = top + 4 + len(rounds) * (rh + 2) + 2
    flow = "→ flows downstream" if L == 'en' else "→ ไหลไปทางท้ายน้ำ"
    out.append(f'<text class="ax" x="{VW - 6}" y="{h + 10}" text-anchor="end">{flow}</text>')
    pic = svg(h + 14, "".join(out), "Arsenic test results at each Kok River point, every round" if L == 'en' else "ผลตรวจสารหนูในแม่น้ำกกทุกรอบ แยกตามจุดเก็บตัวอย่าง")
    kk = '<p class="key">' + "".join(f'<span><i style="background:var(--b{k})"></i>{e(t)}</span>' for k, t in ((4, "over the limit" if L == 'en' else "เกินมาตรฐาน"), (2, "at the limit" if L == 'en' else "เท่ากับค่ามาตรฐาน"), (1, "under the limit" if L == 'en' else "ต่ำกว่ามาตรฐาน"))) + \
         f'<span><i style="background:var(--soft)"></i>{"not sampled" if L == "en" else "ไม่ได้เก็บตัวอย่าง"}</span></p>'
    names = '<ol class="pts">' + "".join(f'<li>{e(p["en" if L == "en" else "th"])}</li>' for p in pts) + '</ol>'
    return pic + kk, names


def eq_scatter(hist, L):
    """Strong quakes (5.5+) since 1976: year across, distance from the city down; filled = likely felt in the city."""
    hv = (hist or {}).get('ev') or []
    if not hv: return ""
    y0y, y1y = int(hv[0][0][:4]), 2027
    mxk = 700
    x0, x1, t, b = 34, VW - 8, 8, 200
    X = lambda d: x0 + (x1 - x0) * ((int(d[:4]) + (int(d[5:7]) - .5) / 12) - y0y) / (y1y - y0y)
    Y = lambda k: t + (b - t) * min(k, mxk) / mxk
    out = []
    for k in (0, 100, 200, 400, 700):
        out.append(f'<line class="gr" x1="{x0}" x2="{x1}" y1="{Y(k):.1f}" y2="{Y(k):.1f}"/><text class="ax" x="{x0 - 4}" y="{Y(k) + 4:.1f}" text-anchor="end">{k}</text>')
    for yy in range(1980, y1y, 10):
        out.append(f'<text class="ax" x="{X(f"{yy}-01"):.1f}" y="{b + 14}" text-anchor="middle">{yy if L == "en" else yy + 543}</text>')
    out.append(f'<text class="ax" x="{x0 + 4}" y="{Y(0) + 12:.1f}">{"Chiang Rai · km away ↓" if L == "en" else "เชียงราย · ระยะทาง (กม.) ↓"}</text>')
    for x in sorted(hv, key=lambda x: x[1]):
        f = felt(x[1], x[4]) == 2
        r = max(2.5, 1.6 ** (x[1] - 3.5))
        tip = f"{day(x[0], L)}: " + (f"magnitude {x[1]}, {x[4]} km {DIRS[L][x[5]]}" if L == 'en' else f"ขนาด {x[1]} ห่าง {x[4]} กม. ทางทิศ{DIRS[L][x[5]]}") + ((" · likely felt" if L == 'en' else " · น่าจะรู้สึกได้") if f else "")
        st = "fill:var(--fire);fill-opacity:.85;stroke:var(--surface);stroke-width:1.5" if f else "fill:none;stroke:var(--ink3);stroke-width:1.2"
        out.append(f'<circle cx="{X(x[0]):.1f}" cy="{Y(x[4]):.1f}" r="{r:.1f}" style="{st}"><title>{e(tip)}</title></circle>')
    pic = svg(b + 20, "".join(out), "Strong earthquakes since 1976 by year and distance from Chiang Rai" if L == 'en' else "แผ่นดินไหวรุนแรงตั้งแต่ปี 2519 ตามปีและระยะห่างจากเชียงราย")
    kk = f'<p class="key"><span><i class="c" style="background:var(--fire)"></i>{"likely felt in the city" if L == "en" else "น่าจะรู้สึกได้ในตัวเมือง"}</span><span><i class="c o"></i>{"not felt" if L == "en" else "ไม่น่าจะรู้สึกได้"}</span><span>{"bigger circle = stronger quake" if L == "en" else "วงใหญ่ = แรงกว่า"}</span></p>'
    return pic + kk


def pics(slug, D, seasons, hist, L):
    """The pictures for each page: (heading, picture html, short caption)."""
    en = L == 'en'
    if slug == 'smoke-season':
        out = [("Every day of every smoke season" if en else "ทุกวันของทุกฤดูหมอกควัน", stripes(seasons, L) + key(L),
                "Each sliver is one day at the city station (24-hour average). The top row is a typical season." if en else "แต่ละแถบคือหนึ่งวันที่สถานีในตัวเมือง (ค่าเฉลี่ย 24 ชั่วโมง) แถวบนสุดคือฤดูปกติ")]
        fy = (D.get('fy') or {}).get('y')
        if fy: out.append(("Fires each season, by country" if en else "จุดความร้อนแต่ละฤดู แยกประเทศ", fy_lines(fy, L),
                           "Satellite fire counts in the map area, 1 Jan to 15 May. Weather drives big swings from year to year." if en else "จำนวนจุดความร้อนจากดาวเทียมในพื้นที่แผนที่ 1 ม.ค. ถึง 15 พ.ค. สภาพอากาศทำให้แต่ละปีต่างกันมาก"))
        return out
    if slug == 'air-quality-forecast':
        se = (D.get('score') or {}).get('season') or {}
        if en and se.get('us'): se = {**se, **se['us']}
        return [x for x in [
            ("Last three weeks and the next three days" if en else "3 สัปดาห์ที่ผ่านมาและ 3 วันข้างหน้า", fc_chart(D, L) + key(L),
             "Dots: measured, 24-hour average. Dashed: forecasts. Numbers and faint bands: US AQI." if en else "จุด: ค่าฝุ่นเฉลี่ย 24 ชั่วโมงที่วัดได้ เส้นประ: พยากรณ์ แถบจาง: สีคุณภาพอากาศของไทย"),
            (f"Right color for the first 24 hours, smoke seasons {se.get('years','')}" if en else f"ทายสี 24 ชั่วโมงแรกถูก ฤดูหมอกควัน {be(se.get('years',''))}", acc_bars(se, L),
             f"{se.get('n','')} days, on the US AQI scale. In smoke season \"no change\" does about as well. For the 24 hours after that, this page is right {pct(se.get('h2',0),se.get('n',0))}% of the time." if en else f"{se.get('n','')} วัน ในฤดูหมอกควัน การเดาว่าไม่เปลี่ยนแปลงถูกใกล้เคียงกัน ส่วน 24 ชั่วโมงถัดไป หน้านี้ถูก {pct(se.get('h2',0),se.get('n',0))}%")] if x[1]]
    if slug == 'kok-river-arsenic':
        pic, names = kok_grid(D.get('riverPts') or {}, L)
        if not pic: return []
        return [("Every official round at every point" if en else "ผลตรวจทุกจุด ทุกรอบ", pic + f'<details class="pn"><summary>{"Which point is which" if en else "หมายเลขและชื่อจุดตรวจ"}</summary>{names}</details>',
                 "Columns run from the Myanmar border (1) down to where the Kok meets the Mekong. Tap a square for the value." if en else "คอลัมน์เรียงจากชายแดนเมียนมา (1) ไปถึงจุดที่แม่น้ำกกไหลลงแม่น้ำโขง แตะช่องเพื่อดูค่า")]
    if slug == 'mae-sai-air':
        return [("Bad-air days each season" if en else "จำนวนวันที่ฝุ่นเกินมาตรฐานในแต่ละฤดู", maesai_bars(L),
                 "Days over US AQI 100 (24-hour average), 1 January to 15 May." if en else "จำนวนวันที่ค่าเฉลี่ย 24 ชั่วโมงเกิน 37.5 มคก./ลบ.ม. ช่วง 1 ม.ค. ถึง 15 พ.ค.")]
    if slug == 'kok-river-level':
        return [] if not kok_years(D, L) else [("Highest level each year" if en else "ระดับน้ำสูงสุดของแต่ละปี", kok_years(D, L),
                 "Meters above or below the top of the bank (dashed line) at the city gauge. Red: over the bank." if en else "หน่วยเป็นเมตร เทียบกับขอบตลิ่ง (เส้นประ) ที่จุดวัดในตัวเมือง สีแดง: น้ำล้นตลิ่ง")]
    if slug == 'phu-chi-fa':
        return [("Mornings with a sea of mist" if en else "เช้าที่มีทะเลหมอกที่ภูชี้ฟ้า", mist(L),
                 "Counted from satellite pictures at 08:00 on 294 mornings since December 2023. This is what happened in past winters, not a forecast." if en else
                 "นับจากภาพดาวเทียมเวลา 08:00 น. จำนวน 294 เช้า ตั้งแต่เดือนธันวาคม 2566 เป็นสถิติที่ผ่านมา ไม่ใช่พยากรณ์"),
                ("Clear mornings by month" if en else "ช่วงเช้าที่ฟ้าโปร่ง แยกตามเดือน", pcf_months(L),
                 "Bars: % of mornings that were mostly clear at dawn. Below: usual dawn low in °C. From 10 years of weather-model history (2016 to 2025), not a sensor." if en else
                 "แท่งกราฟแสดงร้อยละของวันที่ท้องฟ้าโปร่งในช่วงเช้า ตัวเลขด้านล่างแสดงอุณหภูมิต่ำสุดในช่วงเช้าที่พบบ่อย (°C) ข้อมูลนี้มาจากแบบจำลองสภาพอากาศย้อนหลัง 10 ปี (2559 ถึง 2568) ไม่ใช่ค่าที่วัดได้จากเครื่องมือ")]
    if slug == 'earthquakes':
        pic = eq_scatter(hist, L)
        return [("Strong quakes since 1976" if en else "แผ่นดินไหวรุนแรงตั้งแต่ปี 2519", pic,
                 "Magnitude 5.5 or more within about 700 km. Filled circles were likely felt in the city." if en else "แผ่นดินไหวขนาด 5.5 ขึ้นไป ในรัศมีประมาณ 700 กม. วงกลมทึบแทนแผ่นดินไหวที่น่าจะรู้สึกได้ในตัวเมือง")] if pic else []
    return []



# ---------- Phu Chi Fa at sunrise (24 Dec 2026): the next mornings, and what dawn is usually like in each month ----------
USB = {'en': ["Good", "Moderate", "Unhealthy for sensitive groups", "Unhealthy", "Very unhealthy", "Hazardous"]}
USC = ['#2EA86E', '#F5CE2E', '#F7851B', '#DC2F2F', '#8E44AD', '#6E1530']


def aqi(v):
    """US AQI from PM2.5: same table and rounding as the page (tpl.html aqi)."""
    c = int(v * 10) / 10
    if c > 325.4: return 500
    r = next(b for b in ((0, 9, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150), (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500)) if c <= b[1])
    return int((r[3] - r[2]) / (r[1] - r[0]) * (c - r[0]) + r[2] + .5)


def air(v, L):
    """English in US AQI, Thai in PM2.5 and Thailand's levels (house rule)."""
    if v is None: return "–"
    if L == 'th': return f"PM2.5 {rnd(v)}<br>{dot(v, L)}"
    k = 0 if v <= 9 else 1 if v < 35.5 else 2 if v < 55.5 else 3 if v < 125.5 else 4 if v < 225.5 else 5
    nm = USB["en"][k]; nw = ' style="white-space:nowrap"' if len(nm) < 15 else ''
    return f'US\xa0AQI\xa0{aqi(v)}<br><small{nw}><span class="dot" style="background:{USC[k]};margin-left:0"></span>{e(nm)}</small>'


def rnd(x): return int(x + .5)                              # rounds halves up, as the page does


def tmp(c, L): return f"{rnd(c)}°C" if L == 'th' else f"{rnd(c)}°C ({rnd(c * 9 / 5 + 32)}°F)"


def sky(cc, L):
    k = 0 if cc < 30 else 1 if cc < 70 else 2
    return (["Mostly clear", "Partly cloudy", "Cloudy"] if L == 'en' else ["ฟ้าโปร่ง", "มีเมฆบางส่วน", "เมฆมาก"])[k]


WDAY = {'en': "Mon Tue Wed Thu Fri Sat Sun".split(), 'th': "จ. อ. พ. พฤ. ศ. ส. อา.".split()}
MONF = {'en': "January February March April May June July August September October November December".split(),
        'th': "มกราคม กุมภาพันธ์ มีนาคม เมษายน พฤษภาคม มิถุนายน กรกฎาคม สิงหาคม กันยายน ตุลาคม พฤศจิกายน ธันวาคม".split()}


PCF_FB = 'https://www.facebook.com/profile.php?id=100069372229150'          # the park's own page: it posts the measured summit low in the morning
PCF_JS = """<script>(function(){var T0=@T0,V=@V,M=@M,$=function(i){return document.getElementById(i)},r=function(x){return Math.floor(x+.5)};
function go(){var k=Math.floor((Date.now()/1000-T0)/3600),v=V[k];if(k<0)return;$("pn").hidden=v==null;if(v==null)return;
var d=new Date((T0+k*3600+25200)*1000);$("pnV").textContent=r(v);if($("pnF"))$("pnF").textContent="("+r(v*9/5+32)+"°F)";
$("pnT").textContent=d.getUTCDate()+" "+M[d.getUTCMonth()]+"@A "+("0"+d.getUTCHours()).slice(-2)+":00@B"}go();setInterval(go,60000)})()</script>"""


def pcf_now(s, now, L):
    """Temperature now at the summit, from the hourly forecast (hills_fetch.py 'hr'; 27 Dec 2026). Written with its date and hour, because Google
    may show it days later. The script moves it to the reader's hour, and hides the card once the hours we hold run out."""
    hr = (s or {}).get('hr')
    if not hr: return ''
    t0 = dt.datetime.fromisoformat(hr[0] + ':00+07:00'); k = int((now - t0).total_seconds() // 3600)
    if not 0 <= k < len(hr[1]) or hr[1][k] is None: return ''
    en = L == 'en'; v = hr[1][k]; t = t0 + dt.timedelta(hours=k)
    f = f' <small id="pnF">({rnd(v * 9 / 5 + 32)}°F)</small>' if en else ''
    cap = (f'An estimate for the summit from a weather model, not a thermometer. The park often posts the low it measured that morning on <a href="{PCF_FB}" rel="noopener">its Facebook page</a>.' if en else
           f'ค่าประมาณบนยอดดอยจากแบบจำลองอากาศ ไม่ใช่ค่าจากเครื่องวัด อุทยานฯ มักโพสต์อุณหภูมิต่ำสุดที่วัดได้ในตอนเช้าทาง<a href="{PCF_FB}" rel="noopener">เฟซบุ๊กของอุทยานฯ</a>')
    js = PCF_JS.replace('@T0', str(int(t0.timestamp()))).replace('@V', json.dumps(hr[1])).replace('@M', json.dumps(MON[L], ensure_ascii=False)).replace('@A', ',' if en else '').replace('@B', '' if en else ' น.')
    return (f'<section class="card live" id="pn"><p class="k">{"Phu Chi Fa now" if en else "ภูชี้ฟ้าตอนนี้"} · <span id="pnT">{e(day(t.date(), L, 0))}{"," if en else ""} {t:%H:%M}{"" if en else " น."}</span></p>'
            f'<p style="font-size:32px;font-weight:600;line-height:1.25;margin:4px 0">{"About" if en else "ประมาณ"} <span id="pnV">{rnd(v)}</span>°C{f}</p><p class="cap">{cap}</p>{js}</section>')


def phuchifa(D, L):
    H = D.get('hills') or {}
    s = next((x for x in H.get('spots', []) if x['en'] == 'Phu Chi Fa'), None)
    M = json.load(open('pcf_months.json'))['m']
    mor = (s.get('mor') or [dict(s, day=H['day'])]) if s else []
    today = dt.datetime.fromisoformat(D['gen']).astimezone(dt.timezone(dt.timedelta(hours=7)))
    mor = [m for m in mor if m['day'] > today.date().isoformat() or (m['day'] == today.date().isoformat() and today.hour < 9)]
    en = L == 'en'
    rows = "".join(f"<tr><td style=\"white-space:nowrap\">{WDAY[L][dt.date.fromisoformat(m['day']).weekday()]} {e(day(m['day'], L, 0))}<br><small>{'sunrise' if en else 'ตะวันขึ้น'} {m['rise']}</small></td>"
                   f"<td style=\"white-space:nowrap\"><b>{rnd(m['t'])}°C</b>{'' if L == 'th' else '<br><small>' + str(rnd(m['t'] * 9 / 5 + 32)) + '°F</small>'}</td><td>{sky(m['cc'], L)}<br><small>{'rain' if en else 'ฝน'} {m['pp']}%</small></td><td>{air(m['pm'], L)}</td></tr>" for m in mor)
    at = dt.datetime.fromisoformat(H['at']).astimezone(dt.timezone(dt.timedelta(hours=7))) if H.get('at') else None
    n = s.get('fires', 0) if s else 0
    nq = n is None                                                           # NASA has not answered for over 12 hours (build.py, fstale)
    if nq: n = 'not known just now' if en else 'ยังไม่ทราบในขณะนี้'
    mm = today.month - 1; x = M[mm]
    clear3 = [M[i]['clear'] for i in (11, 0, 1)]; wet = [M[i] for i in (5, 6, 7)]
    if en:
        head = "<tr><th>Morning</th><th>Dawn low</th><th>Sky</th><th>Air</th></tr>"
        live = (f"<table>{head}{rows}</table><p>Fires seen by satellite within 20 km in the last 24 hours: <b>{n}</b>.</p><p class=\"cap\">Weather forecast made {at:%H:%M}. The table is a forecast, not measured on the hill.</p>") if rows else ""
        title = "Phu Chi Fa sunrise forecast: dawn temperature, sky, rain and air"
        desc = "The next mornings at Phu Chi Fa (Phu Chi Fah), Chiang Rai: dawn temperature, cloud, chance of rain, air quality and sunrise time. And what dawn is usually like in each month."
        h1 = "Phu Chi Fa at sunrise"
        lead = "The forecast for the next mornings on the hill, and what dawn is usually like in each month."
        body = [("How to read this", [
                    "Dawn low is the coldest hour from 05:00 to 07:59, at about 1,490 m. Wind makes it feel colder.",
                    "Sky is cloud cover at dawn. It does not tell you whether there will be a sea of mist in the valley below.",
                    "Rain is the highest chance from 05:00 to 09:59.",
                    "Air is the average from 05:00 to 09:59 from a worldwide model, which often reads low in this area.",
                    "Weather and air from Open-Meteo, asked again about every three hours."]),
                ("Which month to go", [
                    f"December to February is the best mix: {min(clear3)} to {max(clear3)}% of mornings were mostly clear, and it is usually before the worst smoke.",
                    f"December and January are the coldest: usually about {rnd(M[0]['t'])}°C at dawn, and {rnd(M[0]['lo'])} to {rnd(M[11]['lo'])}°C or below on one morning in ten.",
                    f"March is often clear of cloud too, but smoke builds up. See <a href=\"/smoke-season/\">smoke season</a>.",
                    f"June to August: {min(w['clear'] for w in wet)} to {max(w['clear'] for w in wet)}% of mornings were mostly clear, and {min(w['rain'] for w in wet)} to {max(w['rain'] for w in wet)}% had rain."]),
                ("Before you go", ["Bring a warm layer and a light for the walk up in the dark.", "Trails may close in fire season and heavy rain: check park notices.",
                    'Roads: <a href="tel:1586">1586</a> (24 h) · Highway Police <a href="tel:1193">1193</a>'])]
        faq = ([(f"What time is sunrise at Phu Chi Fa?", f"On {day(mor[0]['day'], L)} the sun rises at {mor[0]['rise']}. The sky starts to get light about 25 minutes earlier.")] if mor else []) + [
               ("How cold is Phu Chi Fa in the morning?", f"In {MONF[L][mm]} the coldest dawn hour is usually about {tmp(x['t'], L)}. On one morning in ten it is {tmp(x['lo'], L)} or below."),
               ("Will there be a sea of mist?", "We do not forecast it. In past winters, satellite pictures at 08:00 showed one on about 7 in 10 mornings in December, half in early January, 2 in 10 in late January and 1 in 14 in February. It is more likely after a clear, still and damp night.")]
        btn = "All five hill spots on the live page"
    else:
        head = "<tr><th>วัน</th><th>ต่ำสุดยามเช้า</th><th>ท้องฟ้า</th><th>ฝุ่น</th></tr>"
        live = (f"<table>{head}{rows}</table><p>จุดความร้อนจากดาวเทียมในรัศมี 20 กม. ใน 24 ชั่วโมงที่ผ่านมา: <b>{n}</b>{'' if nq else ' จุด'}</p><p class=\"cap\">พยากรณ์อากาศเมื่อ {at:%H:%M} น. ตารางนี้เป็นค่าพยากรณ์ ไม่ใช่ค่าที่วัดบนดอย</p>") if rows else ""
        title = "อุณหภูมิภูชี้ฟ้าตอนนี้ และพยากรณ์อากาศช่วงพระอาทิตย์ขึ้น"
        desc = "ตอนนี้ภูชี้ฟ้ากี่องศา เช้าวันถัดไปหนาวแค่ไหน ฟ้าโปร่งไหม ฝนตกหรือเปล่า ค่าฝุ่นเท่าไร และพระอาทิตย์ขึ้นกี่โมง พร้อมข้อมูลว่าแต่ละเดือนยามเช้ามักเป็นอย่างไร"
        h1 = "อุณหภูมิภูชี้ฟ้าตอนนี้ และช่วงพระอาทิตย์ขึ้น"
        lead = "อุณหภูมิโดยประมาณบนยอดดอยตอนนี้ พยากรณ์เช้าวันถัดไป และข้อมูลว่าแต่ละเดือนยามเช้ามักเป็นอย่างไร"
        body = [("อ่านตารางนี้อย่างไร", [
                    "ต่ำสุดยามเช้า คืออุณหภูมิต่ำสุดช่วง 05:00 ถึง 07:59 น. ที่ความสูงประมาณ 1,490 เมตร ถ้ามีลมจะรู้สึกหนาวกว่านี้",
                    "ท้องฟ้า คือปริมาณเมฆในช่วงเช้า ไม่ได้บอกว่าจะมีทะเลหมอกในหุบเขาด้านล่างหรือไม่",
                    "ฝน คือโอกาสฝนสูงสุดช่วง 05:00 ถึง 09:59 น.",
                    "ฝุ่น คือค่าเฉลี่ยช่วง 05:00 ถึง 09:59 น. จากแบบจำลองโลก ซึ่งมักให้ค่าต่ำกว่าความจริงในพื้นที่นี้",
                    "ข้อมูลอากาศและฝุ่นจาก Open-Meteo อัปเดตประมาณทุก 3 ชั่วโมง"]),
                ("ไปเดือนไหนดี", [
                    f"ธันวาคมถึงกุมภาพันธ์เหมาะที่สุด: {min(clear3)} ถึง {max(clear3)}% ของช่วงเช้ามีฟ้าโปร่ง และมักยังไม่ถึงช่วงที่ควันหนักที่สุด",
                    f"ธันวาคมและมกราคมหนาวที่สุด อุณหภูมิช่วงเช้ามักอยู่ที่ประมาณ {rnd(M[0]['t'])}°C และราว 1 ใน 10 วัน อุณหภูมิจะลดลงมาอยู่ที่ {rnd(M[0]['lo'])} ถึง {rnd(M[11]['lo'])}°C หรือต่ำกว่า",
                    f"มีนาคมเมฆน้อยเช่นกัน แต่ควันเริ่มสะสม ดู<a href=\"/th/smoke-season/\">ฤดูหมอกควัน</a>",
                    f"มิถุนายนถึงสิงหาคม: ช่วงเช้าที่ฟ้าโปร่งมีเพียง {min(w['clear'] for w in wet)} ถึง {max(w['clear'] for w in wet)}% และมีฝนตก {min(w['rain'] for w in wet)} ถึง {max(w['rain'] for w in wet)}% ของช่วงเช้า"]),
                ("ก่อนออกเดินทาง", ["เตรียมเสื้อกันหนาวและไฟฉายสำหรับเดินขึ้นเขาตอนที่ฟ้ายังมืด", "เส้นทางอาจปิดในฤดูไฟป่าและช่วงฝนตกหนัก โปรดตรวจสอบประกาศของอุทยาน",
                    'สภาพเส้นทาง: <a href="tel:1586">1586</a> (24 ชม.) · ตำรวจทางหลวง <a href="tel:1193">1193</a>'])]
        faq = ([("พระอาทิตย์ขึ้นที่ภูชี้ฟ้ากี่โมง", f"วันที่ {day(mor[0]['day'], L)} พระอาทิตย์ขึ้นเวลา {mor[0]['rise']} น. ท้องฟ้าจะเริ่มสว่างก่อนหน้านั้นประมาณ 25 นาที")] if mor else []) + [
               ("ภูชี้ฟ้าตอนเช้าหนาวแค่ไหน", f"เดือน{MONF[L][mm]} อุณหภูมิต่ำสุดช่วงเช้ามักอยู่ที่ประมาณ {tmp(x['t'], L)} และราว 1 ใน 10 วันจะอยู่ที่ {tmp(x['lo'], L)} หรือต่ำกว่า"),
               ("จะมีทะเลหมอกไหม", "เราไม่ได้พยากรณ์ว่าจะเกิดทะเลหมอกหรือไม่ แต่จากภาพดาวเทียมเวลา 08:00 น. ในฤดูหนาวที่ผ่านมา พบว่าในเดือนธันวาคมมีทะเลหมอกตอนเช้าประมาณ 7 ใน 10 วัน ช่วงต้นเดือนมกราคมพบประมาณครึ่งหนึ่งของจำนวนวัน ช่วงปลายเดือนมกราคมพบ 2 ใน 10 วัน และเดือนกุมภาพันธ์พบ 1 ใน 14 วัน หมอกมักเกิดหลังคืนที่ฟ้าโปร่ง ลมสงบ และอากาศชื้น")]
        btn = "ดูยอดดอยทั้ง 5 จุดบนหน้าหลัก"
    return title, desc, h1, lead, pcf_now(s, today, L) + '<!--mor-->' + live, body, faq, ('hillSec', btn)


def pcf_months(L):
    """Twelve bars: share of mostly clear mornings, with the usual dawn temperature under each month."""
    M = json.load(open('pcf_months.json'))['m']; en = L == 'en'
    x0, w, H0, top = 4, (VW - 8) / 12, 118, 20
    out = []
    for i, m in enumerate(M):
        x = x0 + i * w; h = max(2, (H0 - top) * m['clear'] / 100); best = i in (11, 0, 1)
        out.append(f'<rect x="{x + 3:.1f}" y="{H0 - h:.1f}" width="{w - 6:.1f}" height="{h:.1f}" rx="3" style="fill:var({"--accent" if best else "--ink3"});opacity:{1 if best else .45}"><title>{MONF[L][i]}: {m["clear"]}%, {rnd(m["t"])}°C</title></rect>'
                   f'<text class="lb{" b" if best else ""}" x="{x + w / 2:.1f}" y="{H0 - h - 5:.1f}" text-anchor="middle">{m["clear"]}</text>'
                   f'<text class="ax" x="{x + w / 2:.1f}" y="{H0 + 15}" text-anchor="middle">{MON[L][i]}</text>'
                   f'<text class="lb{" b" if best else ""}" x="{x + w / 2:.1f}" y="{H0 + 32}" text-anchor="middle">{rnd(m["t"])}°</text>')
    return svg(H0 + 38, "".join(out), "Percent of mostly clear mornings and usual dawn temperature by month" if en else "ร้อยละของช่วงเช้าที่ฟ้าโปร่ง และอุณหภูมิช่วงเช้าที่พบบ่อย แยกตามเดือน")

def mist(L):
    """One real morning seen by satellite, and how often each part of the winter had a sea of mist (25 Dec 2026).
    Counted at 08:00 from Himawari pictures, winters 2023-24 to 24 Dec 2026: Dec 84 of 117, 1-15 Jan 22 of 44, 16-31 Jan 10 of 48, Feb 6 of 85 (private repo, future/mist)."""
    if not os.path.exists('../assets/mist_phu_chi_fa.jpg'): return ''
    en = L == 'en'
    B = ([(84, 117, '7 in 10', 'Dec'), (22, 44, 'Half', '1–15 Jan'), (10, 48, '2 in 10', '16–31 Jan'), (6, 85, '1 in 14', 'Feb')] if en else
         [(84, 117, '7 ใน 10', 'ธ.ค.'), (22, 44, 'ครึ่งหนึ่ง', '1–15 ม.ค.'), (10, 48, '2 ใน 10', '16–31 ม.ค.'), (6, 85, '1 ใน 14', 'ก.พ.')])
    w, H0, top = (VW - 8) / 4, 104, 22; out = []
    for i, (a, n, t, m) in enumerate(B):
        x = 4 + i * w; h = (H0 - top) * a / n / .75
        out.append(f'<rect x="{x + 8:.1f}" y="{H0 - h:.1f}" width="{w - 16:.1f}" height="{h:.1f}" rx="4" style="fill:var(--accent)"><title>{a} / {n}</title></rect>'
                   f'<text class="lb b" x="{x + w / 2:.1f}" y="{H0 - h - 6:.1f}" text-anchor="middle">{t}</text><text class="ax" x="{x + w / 2:.1f}" y="{H0 + 16}" text-anchor="middle">{m}</text>')
    alt = "Satellite view: white mist fills the valleys east of Phu Chi Fa on 14 December 2026" if en else "ภาพดาวเทียม: หมอกสีขาวเต็มหุบเขาทางตะวันออกของภูชี้ฟ้า เช้าวันที่ 14 ธันวาคม 2569"
    pic = (f'<div style="position:relative;border-radius:12px;overflow:hidden;margin:0 0 6px"><img src="/mist_phu_chi_fa.jpg" width="1080" height="930" loading="lazy" alt="{e(alt)}" style="display:block;width:100%;height:auto">'
           '<span style="position:absolute;left:48%;top:51.3%;width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;background:#FF7A3C;border:3px solid #fff;box-sizing:border-box"></span>'
           f'<span style="position:absolute;right:55%;top:51.3%;transform:translateY(-50%);background:rgba(18,36,46,.9);color:#fff;font-weight:600;font-size:14px;line-height:1.3;padding:4px 9px;border-radius:8px;white-space:nowrap">{"Phu Chi Fa" if en else "ภูชี้ฟ้า"}</span></div>'
           f'<p class="cap" style="margin:0 0 12px">{"14 December 2026, 08:00. Satellite data over a terrain map. Himawari-9, JMA / NOAA." if en else "14 ธ.ค. 2569 เวลา 08:00 น. ภาพจากดาวเทียม Himawari-9 ซ้อนทับบนแผนที่ภูมิประเทศ ที่มา: JMA / NOAA"}</p>')
    return pic + svg(H0 + 22, "".join(out), "Mornings with a sea of mist: " + ", ".join(f"{m} {t}" for _, _, t, m in B) if en else "เช้าที่มีทะเลหมอก: " + ", ".join(f"{m} {t}" for _, _, t, m in B))


# ---------- Mae Sai air and Kok River level (24 Dec 2026). Past figures: place_stats.json (made by tests/place_stats.py in the private repo) ----------
def md(s, L): return day('2025-' + s, L, 0)                # '02-13' as a date without a year


def line_now(v, L):
    """English in US AQI, Thai in PM2.5, on one line."""
    return air(v, L).replace('<br>', ' · ')


def maesai(D, L):
    P = json.load(open('place_stats.json'))['maesai']; en = L == 'en'; Q = P['us' if en else 'th']
    st = D.get('st') or {}; by = {s['id']: s for s in st.get('list', [])}; m, c = by.get('73t'), by.get('57t'); t = st.get('time', '')
    gen = dt.datetime.fromisoformat(D['gen']).astimezone(dt.timezone(dt.timedelta(hours=7)))
    if t and (gen - dt.datetime.fromisoformat(t + ':00+07:00')).total_seconds() > 6 * 3600: m = None          # an old reading is not "now"
    sai = next((w for w in (D.get('wl') or {}).get('st', []) if w['id'] == 1225531), None)
    p, n = pct(P['higher'], P['pairs']), len(Q['days']); mo = Q['months']; worst = max(Q['days'], key=lambda y: Q['days'][y][0]); best = min(Q['days'], key=lambda y: Q['days'][y][0])
    adv = ''
    if m:
        from alert import advice
        adv = advice(m['pm'])[0 if en else 1]
    if en:
        live = (f"<p>Mae Sai: <b>{line_now(m['pm'], L)}</b></p>" + (f"<p>Chiang Rai city: {line_now(c['pm'], L)}</p>" if c else "") + f"<p>{e(adv)}</p>"
                f"<p class=\"cap\">Official stations, average of the last 24 hours, read at {t[11:16]}. Mae Sai's is at the Mae Sai Health Office. Advice based on Thai health guidance.</p>") if m else "<p>The Mae Sai station has no recent reading. Please check again later.</p>"
        title = "Mae Sai air quality today: AQI and smoke season"
        desc = f"Mae Sai's official air quality reading, beside Chiang Rai city's. In eight smoke seasons Mae Sai's air was worse than the city's on {p}% of days, and its season starts earlier."
        h1 = "Mae Sai air quality"
        lead = f"The official reading for Mae Sai, beside Chiang Rai city's. In smoke season, Mae Sai's air was worse than the city's on <b>{p}% of days</b>."
        body = [("When smoke season comes to Mae Sai", [
                    f"In a typical year Mae Sai's air is over US AQI 100 from about {md(Q['season'][0], L)} to {md(Q['season'][1], L)}. In Chiang Rai city that starts about {md(Q['city'][0], L)}.",
                    f"February shows the difference most: {mo['2'][0]}% of days over US AQI 100 in Mae Sai, {mo['2'][1]}% in the city.",
                    f"March is the worst month: {mo['3'][0]}% of days in Mae Sai, {mo['3'][1]}% in the city. April: {mo['4'][0]}% and {mo['4'][1]}%."]),
                ("How bad it gets", [
                    f"Most days over US AQI 100 in one season: {Q['days'][worst][0]} of 135, in {worst}. Fewest: {Q['days'][best][0]}, in {best}.",
                    f"The worst day was {day(P['max'][1], L)}, when the day's average went past the top of the US scale (500)."]),
                ("What this page can't tell you", [
                    "It is one station in the town. Air near a fire or a busy road can be much worse.",
                    "We don't make a forecast for Mae Sai. Our forecast is for Chiang Rai city.",
                    f"Past figures: {P['pairs']:,} days with a reading at both stations, 1 January to 15 May, {P['from']} to {P['to']}, from the Pollution Control Department's yearly reports."])]
        if sai: body.append(("The Sai River", [f"At the First Friendship Bridge the water is <b>{abs(sai['below']):.1f} m {'below' if sai['below'] >= 0 else 'above'}</b> the top of the bank (read {sai['at'][11:16]}).", "More rivers: <a href=\"/kok-river-level/\">river levels</a>."]))
        faq = [("Is the air in Mae Sai worse than in Chiang Rai city?", f"In smoke season, usually yes: on {p}% of days from January to mid-May, {P['from']} to {P['to']}."),
               ("When is smoke season in Mae Sai?", f"Typically from about {md(Q['season'][0], L)} to {md(Q['season'][1], L)}, worst in March and early April.")]
        btn = "See every area on the live page"
    else:
        live = (f"<p>แม่สาย: <b>{line_now(m['pm'], L)}</b></p>" + (f"<p>ตัวเมืองเชียงราย: {line_now(c['pm'], L)}</p>" if c else "") + f"<p>{e(adv)}</p>"
                f"<p class=\"cap\">สถานีทางการ ค่าเฉลี่ย 24 ชั่วโมงล่าสุด ณ เวลา {t[11:16]} น. สถานีแม่สายตั้งอยู่ที่สำนักงานสาธารณสุขอำเภอแม่สาย คำแนะนำอ้างอิงกรมอนามัย</p>") if m else "<p>ขณะนี้ไม่มีค่าล่าสุดจากสถานีแม่สาย โปรดกลับมาดูใหม่ภายหลัง</p>"
        title = "ฝุ่น PM2.5 แม่สายวันนี้ และฤดูหมอกควัน"
        desc = f"ค่าฝุ่น PM2.5 แม่สายจากสถานีทางการ เทียบกับตัวเมืองเชียงราย ใน 8 ฤดูหมอกควันที่ผ่านมา แม่สายมีฝุ่นสูงกว่าตัวเมือง {p}% ของจำนวนวัน และเริ่มเร็วกว่า"
        h1 = "ฝุ่น PM2.5 แม่สาย"
        lead = f"ค่าฝุ่นแม่สายจากสถานีทางการ เทียบกับตัวเมืองเชียงราย ในฤดูหมอกควัน แม่สายมีฝุ่นสูงกว่าตัวเมือง <b>{p}% ของจำนวนวัน</b>"
        body = [("ฤดูหมอกควันของแม่สาย", [
                    f"ในปีปกติ ค่าฝุ่นแม่สายเกินมาตรฐาน 37.5 ตั้งแต่ราว {md(Q['season'][0], L)} ถึง {md(Q['season'][1], L)} ส่วนตัวเมืองเชียงรายเริ่มราว {md(Q['city'][0], L)}",
                    f"เดือนกุมภาพันธ์ต่างกันมากที่สุด: แม่สายเกินมาตรฐาน {mo['2'][0]}% ของจำนวนวัน ตัวเมือง {mo['2'][1]}%",
                    f"เดือนมีนาคมหนักที่สุด: แม่สาย {mo['3'][0]}% ของจำนวนวัน ตัวเมือง {mo['3'][1]}% เดือนเมษายน: {mo['4'][0]}% และ {mo['4'][1]}%"]),
                ("หนักแค่ไหน", [
                    f"ฤดูที่เกินมาตรฐานมากวันที่สุด: {Q['days'][worst][0]} จาก 135 วัน ในปี {be(worst)} น้อยที่สุด: {Q['days'][best][0]} วัน ในปี {be(best)}",
                    f"วันที่หนักที่สุดคือ {day(P['max'][1], L)} ค่าเฉลี่ย 24 ชั่วโมงสูงถึง {P['max'][0]:.0f} มคก./ลบ.ม."]),
                ("สิ่งที่หน้านี้บอกไม่ได้", [
                    "ค่านี้มาจากสถานีเดียวในตัวอำเภอ บริเวณใกล้จุดเผาหรือถนนที่รถมากอาจมีฝุ่นสูงกว่านี้มาก",
                    "เราไม่ได้พยากรณ์ฝุ่นของแม่สาย พยากรณ์ของเราเป็นของตัวเมืองเชียงราย",
                    f"ข้อมูลย้อนหลัง: {P['pairs']:,} วันที่มีค่าจากทั้งสองสถานี 1 ม.ค. ถึง 15 พ.ค. ปี {be(P['from'])} ถึง {be(P['to'])} จากรายงานประจำปีของกรมควบคุมมลพิษ"])]
        if sai: body.append(("แม่น้ำสาย", [f"ที่สะพานมิตรภาพแห่งที่ 1 ระดับน้ำ<b>{'ต่ำกว่า' if sai['below'] >= 0 else 'สูงกว่า'}ขอบตลิ่ง {abs(sai['below']):.1f} เมตร</b> (เวลา {sai['at'][11:16]} น.)", "แม่น้ำอื่น ๆ ในจังหวัด: <a href=\"/th/kok-river-level/\">ระดับน้ำ</a>"]))
        faq = [("ฝุ่นแม่สายหนักกว่าตัวเมืองเชียงรายไหม", f"ในฤดูหมอกควันมักหนักกว่า: {p}% ของจำนวนวันช่วงมกราคมถึงกลางพฤษภาคม ปี {be(P['from'])} ถึง {be(P['to'])}"),
               ("ฤดูหมอกควันที่แม่สายอยู่ในช่วงไหน", f"โดยทั่วไปราว {md(Q['season'][0], L)} ถึง {md(Q['season'][1], L)} หนักที่สุดในเดือนมีนาคมและต้นเดือนเมษายน")]
        btn = "ดูทุกพื้นที่บนหน้าหลัก"
    return title, desc, h1, lead, live, body, faq, ('nbSec', btn)


def about(D, L):
    """What this is, where the numbers come from, what we got wrong, how to reach us (24 Dec 2026)."""
    A = lambda u, t: f'<a href="{u}">{t}</a>'; r = '/th/' if L == 'th' else '/'
    M = 'chiangraitoday.org@gmail.com'
    try: cfg = json.load(open('../site.json'))
    except Exception: cfg = {}
    fb = str(cfg.get('feedback') or '')
    if L == 'en':
        return ("About this site, its sources and contact", "What Chiang Rai Today is, where its numbers come from, how often they change, what we have corrected, and how to reach us.",
            "About Chiang Rai Today", "A free, independent community page about air, smoke, fires, rivers and earthquakes in Chiang Rai. The readings come from official agencies and satellites, and are collected automatically about every hour. It is run from Chiang Rai. It is not a government site and not a business.", "", [
            ("Contact and corrections", [f"Email: {A('mailto:' + M, M)}"] + ([f"{A(fb, 'Send a note')}: tell us what is wrong or missing. No name needed."] if fb else []) + ["If a number looks wrong, tell us the time and what you saw. We check it against the source."]),
            ("Where the numbers come from", [
                f"<b>Air in the city:</b> {A('https://air4thai.pcd.go.th/', 'Air4Thai')}, Pollution Control Department. Hourly, usually 1 to 2 hours behind.",
                "<b>Air across the province:</b> GISTDA, Thailand's space agency. Estimates, not sensors.",
                f"<b>Air forecast:</b> our own, from the city station and the {A('https://atmosphere.copernicus.eu/', 'Copernicus (CAMS)')} model. {A(r + 'air-quality-forecast/', 'How it works and how accurate it is')}.",
                "<b>Weather now:</b> temperature, wind and visibility measured at Chiang Rai airport, every hour.",
                f"<b>Weather forecast:</b> {A('https://open-meteo.com/', 'Open-Meteo')}.",
                f"<b>Fires:</b> {A('https://firms.modaps.eosdis.nasa.gov/', 'NASA FIRMS')} satellites, several passes a day.",
                f"<b>Rivers:</b> {A('https://www.thaiwater.net/', 'ThaiWater')} gauges. Readings, not flood forecasts.",
                f"<b>Kok River arsenic:</b> {A(r + 'kok-river-arsenic/', 'official test rounds')} by the Pollution Control Department, about once a month.",
                f"<b>Earthquakes:</b> {A('https://earthquake.tmd.go.th/', 'Thai Meteorological Department')} and {A('https://earthquake.usgs.gov/', 'USGS')}.",
                "The page is rebuilt about every hour. Each card shows the time of its own data."]),
            ("What it is not", ["It is not an emergency service. For warnings, follow the authorities. Disaster hotline: <a href=\"tel:1784\">1784</a>.",
                "It does not say whether tap water or river water is fit to drink.", "Its forecast is a guide. In smoke season, air can change faster than any forecast shows."]),
            ("What we got wrong and changed", [
                "24 December 2026: we said our smoke-season score was for the next day. It covers the first 24 hours (70%). For the 24 hours after that it is 58%. Both are now shown.",
                "24 December 2026: when the city sensor went silent, the page showed a worldwide model that reads too low in smoke season. It now keeps the last measured level and says so.",
                "22 December 2026: we removed lines that said tap water tests were within the limit. We show the waterworks' published figure with its date and do not rate the water."]),
            ("Money and privacy", ["No ads, no sponsors, no donations. No money is made or taken.", f"No accounts. {A('/privacy/', 'What we keep and what we do not')}."])],
            [("Is Chiang Rai Today a government website?", "No. It is an independent community page, run from Chiang Rai. The air, river and water readings come from Thai government agencies. Fires come from NASA satellites, earthquakes from the Thai Meteorological Department and USGS, and weather forecasts from Open-Meteo. Our air forecast starts from Europe's Copernicus model. Each card names its source."),
             ("How often is Chiang Rai Today updated?", "About every hour. The city air reading usually arrives 1 to 2 hours after it is measured.")], ('airSec', "Open today's page"))
    return ("เกี่ยวกับเว็บนี้ แหล่งข้อมูล และการติดต่อ", "เชียงรายวันนี้คืออะไร ข้อมูลมาจากไหน อัปเดตบ่อยแค่ไหน เคยแก้ไขอะไรบ้าง และติดต่อได้อย่างไร",
        "เกี่ยวกับเชียงรายวันนี้", "หน้าเว็บชุมชนอิสระที่ใช้ฟรี เรื่องฝุ่น หมอกควัน จุดความร้อน แม่น้ำ และแผ่นดินไหวในเชียงราย ค่าต่าง ๆ มาจากหน่วยงานทางการและดาวเทียม ระบบรวบรวมให้อัตโนมัติประมาณทุกชั่วโมง จัดทำในเชียงราย ไม่ใช่เว็บของหน่วยงานรัฐและไม่ใช่ธุรกิจ", "", [
        ("ติดต่อและแจ้งแก้ไข", [f"อีเมล: {A('mailto:' + M, M)}"] + ([f"{A(fb, 'ส่งข้อความถึงเรา')} เพื่อแจ้งสิ่งที่ผิดหรือสิ่งที่ยังขาด ไม่ต้องระบุชื่อ"] if fb else []) + ["หากตัวเลขดูผิด โปรดแจ้งเวลาและสิ่งที่คุณเห็น เราจะตรวจกับแหล่งข้อมูล"]),
        ("ข้อมูลมาจากไหน", [
            f"<b>ฝุ่นในตัวเมือง:</b> ข้อมูลรายชั่วโมงจาก {A('https://air4thai.pcd.go.th/', 'Air4Thai')} ของกรมควบคุมมลพิษ มักช้ากว่าเวลาจริง 1 ถึง 2 ชั่วโมง",
            "<b>ฝุ่นทั่วจังหวัด:</b> ใช้ค่าประมาณจาก GISTDA ซึ่งเป็นหน่วยงานด้านอวกาศของไทย ไม่ใช่ค่าจากเครื่องวัด",
            f"<b>พยากรณ์ฝุ่น:</b> เราจัดทำเองโดยใช้ข้อมูลจากสถานีตรวจวัดในตัวเมืองและแบบจำลอง {A('https://atmosphere.copernicus.eu/', 'Copernicus (CAMS)')} {A(r + 'air-quality-forecast/', 'ดูวิธีพยากรณ์และความแม่นยำ')}",
            "<b>สภาพอากาศตอนนี้:</b> อุณหภูมิ ลม และทัศนวิสัย ตรวจวัดที่สนามบินเชียงรายทุกชั่วโมง",
            f"<b>พยากรณ์อากาศ:</b> {A('https://open-meteo.com/', 'Open-Meteo')}",
            f"<b>จุดความร้อน:</b> ใช้ข้อมูลดาวเทียมจาก {A('https://firms.modaps.eosdis.nasa.gov/', 'NASA FIRMS')} อัปเดตวันละหลายรอบ",
            f"<b>แม่น้ำ:</b> เครื่องวัดของ {A('https://www.thaiwater.net/', 'ThaiWater')} เป็นค่าที่วัดได้ ไม่ใช่การพยากรณ์น้ำท่วม",
            f"<b>สารหนูในแม่น้ำกก:</b> {A(r + 'kok-river-arsenic/', 'ผลตรวจทางการ')}ของกรมควบคุมมลพิษ ประมาณเดือนละครั้ง",
            f"<b>แผ่นดินไหว:</b> {A('https://earthquake.tmd.go.th/', 'กรมอุตุนิยมวิทยา')} และ {A('https://earthquake.usgs.gov/', 'USGS')}",
            "หน้าเว็บสร้างใหม่ประมาณทุกชั่วโมง การ์ดแต่ละใบแสดงเวลาของข้อมูลนั้น"]),
        ("สิ่งที่เว็บนี้ไม่ใช่", ["เว็บไซต์นี้ไม่ใช่บริการฉุกเฉิน หากต้องการรับคำเตือน โปรดติดตามประกาศจากหน่วยงานราชการ หรือโทรสายด่วนนิรภัย <a href=\"tel:1784\">1784</a>",
            "ไม่ได้บอกว่าน้ำประปาหรือน้ำในแม่น้ำดื่มได้หรือไม่", "ผลพยากรณ์เป็นเพียงแนวทาง ในฤดูหมอกควัน คุณภาพอากาศอาจเปลี่ยนแปลงเร็วกว่าที่คาดการณ์ไว้"]),
        ("ข้อผิดพลาดที่เราแก้ไขแล้ว", [
            "24 ธันวาคม 2569: เราเคยเขียนว่าคะแนนในฤดูหมอกควันเป็นของวันถัดไป ที่จริงคือ 24 ชั่วโมงแรก (67%) ส่วน 24 ชั่วโมงถัดไปคือ 55% ตอนนี้แสดงทั้งสองค่า",
            "24 ธันวาคม 2569: เมื่อเครื่องวัดในตัวเมืองไม่ส่งค่า หน้าเว็บเคยใช้แบบจำลองโลกซึ่งต่ำกว่าความจริงในฤดูหมอกควัน ตอนนี้ใช้ค่าที่วัดได้ล่าสุดและบอกไว้ชัดเจน",
            "22 ธันวาคม 2569: เราลบข้อความที่บอกว่าผลตรวจน้ำประปาไม่เกินเกณฑ์ ตอนนี้แสดงตัวเลขที่การประปาเผยแพร่พร้อมวันที่ และไม่ประเมินคุณภาพน้ำ"]),
        ("รายได้และความเป็นส่วนตัว", ["ไม่มีโฆษณา ไม่มีผู้สนับสนุน ไม่รับบริจาค ไม่มีรายได้", f"ไม่มีบัญชีผู้ใช้ {A('/privacy/', 'เราเก็บและไม่เก็บอะไรบ้าง')}"])],
        [("เชียงรายวันนี้เป็นเว็บของหน่วยงานรัฐหรือไม่", "ไม่ใช่ เป็นหน้าเว็บชุมชนอิสระ จัดทำในเชียงราย ค่าฝุ่น ระดับน้ำ และผลตรวจน้ำมาจากหน่วยงานรัฐของไทย จุดความร้อนมาจากดาวเทียมของ NASA แผ่นดินไหวมาจากกรมอุตุนิยมวิทยาและ USGS พยากรณ์อากาศมาจาก Open-Meteo ส่วนพยากรณ์ฝุ่นของเราเริ่มจากแบบจำลอง Copernicus ของยุโรป การ์ดแต่ละใบระบุแหล่งข้อมูลไว้"),
         ("เชียงรายวันนี้อัปเดตบ่อยแค่ไหน", "อัปเดตประมาณทุกชั่วโมง โดยปกติค่าฝุ่นในตัวเมืองจะแสดงบนเว็บไซต์หลังจากวัดได้ 1 ถึง 2 ชั่วโมง")], ('airSec', "เปิดหน้าวันนี้"))


def koklevel(D, L):
    P = json.load(open('place_stats.json'))['kok']; en = L == 'en'; W = D.get('wl') or {}; S_ = W.get('st') or []; w = next((x for x in S_ if x['id'] == 479230), None)
    gen = dt.datetime.fromisoformat(D['gen']).astimezone(dt.timezone(dt.timedelta(hours=7)))
    if w and (gen - dt.datetime.fromisoformat(w['at'] + ':00+07:00')).total_seconds() > 6 * 3600: w = None
    side = lambda x: (f"{abs(x['below']):.1f} m {'below' if x['below'] >= 0 else 'above'}" if en else f"{'ต่ำกว่า' if x['below'] >= 0 else 'สูงกว่า'} {abs(x['below']):.1f} ม.")
    rows = "".join(f"<tr><td>{e((x['en'] if en else x['th'])[0])}<br><small>{e((x['en'] if en else x['th'])[1])}</small></td><td><b style=\"white-space:nowrap\">{side(x)}</b></td><td>{max(0, round(x['pct']))}%</td></tr>" for x in S_)
    near = P['near']; ov = P['over']; ys = [y for y in (W.get('years') or {}).get('y', []) if y[1] > 0]; top = max(ys, key=lambda y: y[1]) if ys else None
    yl = ", ".join(str(y[0]) for y in ys[:-1]) + " and " + str(ys[-1][0]) if len(ys) > 1 else ""; ylt = " ".join(be(y[0]) for y in ys[:-1]) + " และ " + be(ys[-1][0]) if len(ys) > 1 else ""
    if en:
        live = (f"<p>Kok River at Mae Fah Luang Bridge: <b>{side(w)}</b> the top of the bank ({max(0, round(w['pct']))}% full).</p>"
                f"<table><tr><th>River</th><th>From the top of the bank</th><th>Full</th></tr>{rows}</table>"
                f"<p class=\"cap\">Gauges read at {w['at'][11:16]}. These are readings, not a forecast. In heavy rain, check official warnings. Disaster hotline: <a href=\"tel:1784\">1784</a>.</p>") if w else "<p>The city gauge has no recent reading. In heavy rain, check official warnings. Disaster hotline: <a href=\"tel:1784\">1784</a>.</p>"
        title = "Kok River level in Chiang Rai now, and past floods"
        desc = "How high the Kok River is in Chiang Rai city right now against the top of its bank, with five more gauges in the province, and how high it has gone each year since 2020."
        h1 = "Kok River level"
        lead = "How far the water is from the top of the bank in Chiang Rai city, and how high it has gone since 2020."
        body = [("When the river runs high", [
                    f"August and September: the water came within 2 m of the top of the bank on {near['8']}% of days in August and {near['9']}% in September.",
                    f"July {near['7']}%, October {near['10']}%. May, June and November: almost never.",
                    f"It went over the bank at the city gauge in {yl}, always between late July and mid-September." if yl else None]),
                ("How fast it can rise", [
                    f"The fastest rise since 2020 was in September 2024: about {P['rise'][0]:.1f} m in 24 hours.",
                    f"A rise of more than 1 m in 24 hours is rare: {P['fast'][0]} of the {P['fast'][1]:,} days measured."]),
                ("How to read this", [
                    "0% is the riverbed at the gauge and 100% is the top of the bank there. Low ground elsewhere can flood earlier.",
                    "The level says nothing about water quality. For that, see <a href=\"/kok-river-arsenic/\">Kok River arsenic</a>.",
                    f"Gauges: ThaiWater. Past figures: May to November, {P['from']} to {P['to']}."])]
        body = [(h, [x for x in xs if x]) for h, xs in body]
        faq = ([("How high is the Kok River right now?", f"At {w['at'][11:16]} on {day(w['at'], L)} the water at Mae Fah Luang Bridge was {side(w)} the top of the bank, {max(0, round(w['pct']))}% full.")] if w else []) + \
              ([("When did the Kok River last flood Chiang Rai city?", f"The city gauge last went over the bank around {day(ys[-1][2], L)}, by {ys[-1][1]:.1f} m. The highest since 2020 was {day(top[2], L)}, {top[1]:.1f} m over the bank.")] if top and yl else []) + \
              [("Is there a flood forecast here?", "No. This page shows readings only. For warnings, follow the Thai Meteorological Department and the disaster hotline, 1784.")]
        btn = "See the rivers on the live page"
    else:
        live = (f"<p>แม่น้ำกกที่สะพานแม่ฟ้าหลวง: <b>{'ต่ำกว่า' if w['below'] >= 0 else 'สูงกว่า'}ขอบตลิ่ง {abs(w['below']):.1f} เมตร</b> (เต็ม {max(0, round(w['pct']))}%)</p>"
                f"<table><tr><th>แม่น้ำ</th><th>เทียบกับขอบตลิ่ง</th><th>เต็ม</th></tr>{rows}</table>"
                f"<p class=\"cap\">ค่าจากเครื่องวัดเวลา {w['at'][11:16]} น. เป็นค่าที่วัดได้ ไม่ใช่การพยากรณ์ หากฝนตกหนัก โปรดติดตามประกาศเตือนของทางการ สายด่วนนิรภัย <a href=\"tel:1784\">1784</a></p>") if w else "<p>ขณะนี้ไม่มีค่าล่าสุดจากเครื่องวัดในตัวเมือง หากฝนตกหนัก โปรดติดตามประกาศเตือนของทางการ สายด่วนนิรภัย <a href=\"tel:1784\">1784</a></p>"
        title = "ระดับน้ำแม่น้ำกก เชียงราย ตอนนี้ และน้ำท่วมที่ผ่านมา"
        desc = "ระดับน้ำแม่น้ำกกในตัวเมืองเชียงรายตอนนี้เทียบกับขอบตลิ่ง พร้อมจุดวัดอีก 5 แห่งในจังหวัด และระดับสูงสุดของแต่ละปีตั้งแต่ปี 2563"
        h1 = "ระดับน้ำแม่น้ำกก"
        lead = "ระดับน้ำในตัวเมืองเชียงรายห่างจากขอบตลิ่งเท่าไร และเคยขึ้นสูงแค่ไหนตั้งแต่ปี 2563"
        body = [("ช่วงที่น้ำมาก", [
                    f"สิงหาคมและกันยายน: ระดับน้ำขึ้นมาห่างจากขอบตลิ่งไม่ถึง 2 เมตร {near['8']}% ของจำนวนวันในเดือนสิงหาคม และ {near['9']}% ในเดือนกันยายน",
                    f"กรกฎาคม {near['7']}% ตุลาคม {near['10']}% ส่วนพฤษภาคม มิถุนายน และพฤศจิกายนแทบไม่เคยเกิดขึ้น",
                    f"น้ำล้นตลิ่งที่จุดวัดในตัวเมืองในปี {ylt} ทุกครั้งอยู่ในช่วงปลายกรกฎาคมถึงกลางกันยายน" if ylt else None]),
                ("น้ำขึ้นเร็วแค่ไหน", [
                    f"นับตั้งแต่ปี 2563 น้ำขึ้นเร็วที่สุดในเดือนกันยายน 2567 โดยขึ้นประมาณ {P['rise'][0]:.1f} เมตรใน 24 ชั่วโมง",
                    f"น้ำขึ้นเกิน 1 เมตรใน 24 ชั่วโมงเกิดไม่บ่อย: {P['fast'][0]} วัน จาก {P['fast'][1]:,} วันที่มีการวัด"]),
                ("อ่านค่าอย่างไร", [
                    "0% คือท้องน้ำที่จุดวัด และ 100% คือขอบตลิ่งที่จุดนั้น พื้นที่ลุ่มต่ำบริเวณอื่นอาจท่วมก่อน",
                    "ระดับน้ำไม่ได้บอกคุณภาพน้ำ ดูเรื่องนี้ที่<a href=\"/th/kok-river-arsenic/\">สารหนูแม่น้ำกก</a>",
                    f"ข้อมูลจาก ThaiWater ครอบคลุมช่วงเดือนพฤษภาคมถึงพฤศจิกายนของแต่ละปี ตั้งแต่ปี {be(P['from'])} ถึง {be(P['to'])}"])]
        body = [(h, [x for x in xs if x]) for h, xs in body]
        faq = ([("ตอนนี้ระดับน้ำในแม่น้ำกกสูงแค่ไหน", f"วันที่ {day(w['at'], L)} เวลา {w['at'][11:16]} น. ระดับน้ำที่สะพานแม่ฟ้าหลวง{'ต่ำกว่า' if w['below'] >= 0 else 'สูงกว่า'}ขอบตลิ่ง {abs(w['below']):.1f} เมตร เต็ม {max(0, round(w['pct']))}%")] if w else []) + \
              ([("แม่น้ำกกล้นตลิ่งในตัวเมืองเชียงรายครั้งล่าสุดเมื่อไร", f"ครั้งล่าสุดที่น้ำล้นตลิ่งที่จุดวัดในตัวเมืองคือราววันที่ {day(ys[-1][2], L)} สูงกว่าขอบตลิ่ง {ys[-1][1]:.1f} เมตร ครั้งที่สูงที่สุดตั้งแต่ปี 2563 คือ {day(top[2], L)} สูงกว่าขอบตลิ่ง {top[1]:.1f} เมตร")] if top and ylt else []) + \
              [("หน้านี้พยากรณ์น้ำท่วมไหม", "ไม่ หน้านี้แสดงเฉพาะค่าที่วัดได้ หากต้องการคำเตือน โปรดติดตามกรมอุตุนิยมวิทยาและสายด่วนนิรภัย 1784")]
        btn = "ดูแม่น้ำบนหน้าหลัก"
    return title, desc, h1, lead, live, body, faq, ('wlSec', btn)


def maesai_bars(L):
    """Days over the line in each season: Mae Sai beside the city."""
    P = json.load(open('place_stats.json'))['maesai']; en = L == 'en'; T = P['us' if en else 'th']['days']; w = (VW - 8) / len(T); H0, top = 128, 18
    out = []
    for i, (y, (a, b)) in enumerate(T.items()):
        x = 4 + i * w
        for k, (v, col) in enumerate(((a, "var(--accent)"), (b, "var(--ink3)"))):
            h = (H0 - top) * v / 100; bx = x + 4 + k * (w - 8) / 2
            out.append(f'<rect x="{bx:.1f}" y="{H0 - h:.1f}" width="{(w - 8) / 2 - 1.5:.1f}" height="{h:.1f}" rx="2" style="fill:{col};opacity:{1 if k == 0 else .5}"><title>{y if en else be(y)}: {v}</title></rect>'
                       f'<text class="lb{" b" if k == 0 else ""}" x="{bx + (w - 8) / 4:.1f}" y="{H0 - h - 4:.1f}" text-anchor="middle">{v}</text>')
        out.append(f'<text class="ax" x="{x + w / 2:.1f}" y="{H0 + 15}" text-anchor="middle">{y if en else be(y)}</text>')
    k = "".join(f'<span><i style="background:{c};opacity:{o}"></i>{n}</span>' for n, c, o in ((("Mae Sai" if en else "แม่สาย"), "var(--accent)", 1), (("Chiang Rai city" if en else "ตัวเมืองเชียงราย"), "var(--ink3)", .5)))
    return svg(H0 + 22, "".join(out), "Days over US AQI 100 each season, Mae Sai and Chiang Rai city" if en else "จำนวนวันที่เกินมาตรฐานในแต่ละฤดู แม่สายและตัวเมืองเชียงราย") + f'<div class="key">{k}</div>'


def kok_years(D, L):
    """Each year's highest level at the city gauge, against the top of the bank."""
    Y = ((D.get('wl') or {}).get('years') or {}).get('y') or []; en = L == 'en'
    if not Y: return ""
    hi, lo = max(1, max(y[1] for y in Y)) + .5, -4.5; t, b = 10, 150; yy = lambda v: t + (hi - v) / (hi - lo) * (b - t); w = (VW - 8) / len(Y); out = []
    for i, (y, v, _d) in enumerate(Y):
        x = 4 + i * w; over = v > 0
        out.append(f'<rect x="{x + 9:.1f}" y="{yy(v):.1f}" width="{w - 18:.1f}" height="{b - yy(v):.1f}" rx="3" style="fill:var({"--fire" if over else "--accent"});opacity:{1 if over else .55}"><title>{y if en else be(y)}: {v:+.1f} m</title></rect>'
                   f'<text class="lb b" x="{x + w / 2:.1f}" y="{yy(v) - 5 if over else yy(v) + 15:.1f}" text-anchor="middle">{v:+.1f}</text><text class="ax" x="{x + w / 2:.1f}" y="{b + 15}" text-anchor="middle">{y if en else be(y)}</text>')
    out.append(f'<line x1="0" x2="{VW}" y1="{yy(0):.1f}" y2="{yy(0):.1f}" style="stroke:var(--ink);stroke-width:1.5;stroke-dasharray:5 4"/>')
    return svg(b + 22, "".join(out), "Highest level each year in meters above or below the top of the bank" if en else "ระดับน้ำสูงสุดของแต่ละปี เทียบกับขอบตลิ่ง (เมตร)")


OPEN = {'smoke-season': {3}, 'air-quality-forecast': set(), 'kok-river-arsenic': {1}, 'earthquakes': set(), 'phu-chi-fa': {1}, 'mae-sai-air': {0}, 'kok-river-level': {0}, 'about': {0, 1, 2, 3, 4}}   # body sections left open; the rest fold behind a tap


# ---------- page shell ----------
NAV = {'en': {'smoke-season': "Smoke season", 'air-quality-forecast': "PM2.5 forecast", 'kok-river-arsenic': "Kok River arsenic", 'earthquakes': "Earthquakes", 'phu-chi-fa': "Phu Chi Fa at dawn", 'mae-sai-air': "Mae Sai air", 'kok-river-level': "Kok River level", 'about': "About and contact"},
       'th': {'smoke-season': "ฤดูหมอกควัน", 'air-quality-forecast': "พยากรณ์ฝุ่น", 'kok-river-arsenic': "สารหนูแม่น้ำกก", 'earthquakes': "แผ่นดินไหว", 'phu-chi-fa': "ภูชี้ฟ้ายามเช้า", 'mae-sai-air': "ฝุ่นแม่สาย", 'kok-river-level': "ระดับน้ำแม่น้ำกก", 'about': "เกี่ยวกับและติดต่อ"}}
YEAR = {'en': "A year of air in Chiang Rai", 'th': "หนึ่งปีกับอากาศเชียงราย"}      # the story page, year.py
UI = {'en': {'home': "Chiang Rai Today", 'live': "As of", 'more': "More guides", 'other': "อ่านภาษาไทย", 'free': "Free community page · no ads, no sponsors. Independent, made in Chiang Rai.", 'alerts': "Get free alerts"},
      'th': {'home': "เชียงรายวันนี้", 'live': "ข้อมูล ณ วันที่", 'more': "คู่มืออื่น", 'other': "Read in English", 'free': "หน้าชุมชน ใช้ฟรี ไม่มีโฆษณา ไม่มีผู้สนับสนุน จัดทำโดยอิสระในเชียงราย", 'alerts': "รับการแจ้งเตือนฟรี"}}
CSS = """:root{color-scheme:light;--soft:#E1E8E7;--fire:#D43D1F;--cTH:#257de0;--cMM:#f47230;--cLA:#00b894;--bg:#E8EEEC;--surface:#FFF;--ink:#10202F;--ink2:#35465A;--ink3:#5A6978;--rule:#CCD6D4;--accent:#234E7D;--accent-bg:#DDE8F2;--sh:0 1px 2px rgba(16,32,47,.05),0 6px 18px rgba(16,32,47,.06);--b0:#3BA7E0;--b1:#45A862;--b2:#F0C030;--b3:#EE8A2B;--b4:#E5574B}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#0D151D;--surface:#17222E;--ink:#EEF3F7;--ink2:#B7C4CF;--ink3:#8896A3;--rule:#2C3B4A;--accent:#8DB8E8;--accent-bg:#1B2E42;--sh:none;--soft:#1F2D3A;--fire:#FF7A59;--cTH:#338ced;--cMM:#e76624;--cLA:#00a888;--b0:#4AA9DC;--b1:#4FAE6B;--b2:#E6BA36;--b3:#E88B33;--b4:#E2635A}}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 "IBM Plex Sans Thai","Anuphan",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:760px;margin:0 auto;padding:18px max(16px,env(safe-area-inset-left,0px)) 56px}
a{color:var(--accent)}.top{display:flex;justify-content:space-between;gap:12px;font-size:14px;margin-bottom:14px}.top a{text-decoration:none;font-weight:600}
h1{font:600 28px/1.25 "Anuphan","IBM Plex Sans Thai",system-ui,sans-serif;margin:6px 0 8px}h2{font:600 19px/1.35 "Anuphan","IBM Plex Sans Thai",system-ui,sans-serif;margin:0 0 6px}
.lead{font-size:17px;color:var(--ink2);margin:0 0 16px}.card{background:var(--surface);border:1px solid var(--rule);border-radius:14px;box-shadow:var(--sh);padding:14px 16px;margin:0 0 14px}
.live{border-left:4px solid var(--accent)}.live p{margin:4px 0}.k{font-size:13px;color:var(--ink3);text-transform:uppercase;letter-spacing:.04em;margin:0 0 4px}
ul{margin:0;padding-left:20px}li{margin:3px 0}table{border-collapse:collapse;width:100%;font-size:15px;margin:6px 0}th,td{text-align:left;padding:5px 8px 5px 0;border-bottom:1px solid var(--rule)}th{font-weight:600;color:var(--ink3);font-size:13px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin:0 5px 0 4px;vertical-align:baseline}
.btn{display:inline-flex;align-items:center;box-sizing:border-box;min-height:44px;background:var(--ink);color:var(--surface);padding:0 20px;border-radius:999px;text-decoration:none;font-weight:600;font-size:15px;line-height:1.2;margin:4px 8px 4px 0}.btn.alt{background:none;color:var(--ink2);border:1px solid var(--rule)}
details summary{cursor:pointer;font-weight:600;padding:10px 0;margin:-10px 0}.foot{font-size:13px;color:var(--ink3);margin-top:22px}
.viz{display:block;width:100%;max-width:600px;height:auto;margin:8px 0 4px;overflow:visible}.viz text{font:12px "IBM Plex Sans Thai","Anuphan",system-ui,sans-serif}
.viz .ax{fill:var(--ink3);font-size:11px}.viz .lb{fill:var(--ink2)}.viz .b{font-weight:600;fill:var(--ink)}.viz .m{fill:var(--ink3)}.viz .gr{stroke:var(--rule);stroke-width:1}
.viz rect:hover,.viz circle:hover{opacity:.75}.cap{font-size:13px;color:var(--ink3);margin:6px 0 0}
.key{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12.5px;color:var(--ink2);margin:6px 0 0}.key span{display:inline-flex;align-items:center;gap:6px}.key i{width:12px;height:12px;border-radius:3px;display:inline-block}.key i.c{border-radius:50%}.key i.o{border:1.5px solid var(--ink3)}
.pn{margin-top:8px;font-size:14px}.pn ol{margin:6px 0 0;padding-left:22px}details.card summary{font:600 17px/1.4 "Anuphan","IBM Plex Sans Thai",system-ui,sans-serif}details.card[open] summary{margin-bottom:6px}
.nav a{margin-right:12px;white-space:nowrap}"""

# The front page's sky, sun and hills behind each guide's title (the owner's yes, 27 Dec 2026); the charts stay on a plain ground. The shapes are
# read from tpl.html (CRL), so both always match. Each range is drawn across all pieces at once: no seams, and Phu Chi Fa appears once.
HCSS = """
.hd{--s1:#6DB6DF;--s2:#E3F0F2;--sun:#FFF3CF;--h0:#8DB8CC;--h1:#4A8494;--h1b:#386C7B;--h2:#2F6664;--h3:#1C484F;background:linear-gradient(var(--s1),var(--s2));overflow:hidden}
@media (prefers-color-scheme:dark){.hd{--s1:#0E2233;--s2:#2A4F64;--sun:#E9EEF0;--h0:#21414F;--h1:#1B3843;--h1b:#142C36;--h2:#122C2C;--h3:#0D2023}}
.hd .wrap{padding-bottom:0}.hd .top a,.hd .lead{color:var(--ink)}.hd .lead a{color:var(--ink)}.hh{display:block;width:100%;height:84px;margin-top:-22px}.hd+.wrap{padding-top:18px}
@media(min-width:760px){.hh{height:max(132px,7vw);margin-top:-16px}}"""


def hills():
    try:
        import tplsrc; t = tplsrc.read(); R = json.JSONDecoder().raw_decode(t[t.index('const CRL=') + 10:])[0]
        side = ('translate(-2376 0)', 'translate(12 0) scale(-1 1)', 'translate(2388 0) scale(-1 1)', 'translate(2376 0)')      # the picture is 1200 wide; the pieces overlap by 12
        g = ''.join(f'<g fill="var(--h{k})">' + ''.join(f'<path transform="{(x + " ") if x else ""}translate(0 {y})" d="{d}"/>' for x in ((side if k not in ('1', '1b') else ()) + ('',))) + '</g>' for k, y, d in R)
        return f'<svg class="hh" viewBox="-1780 300 4760 330" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><circle cx="770" cy="386" r="42" fill="var(--sun)"/>{g}</svg>'
    except Exception as x:
        print('guides: hills not drawn,', type(x).__name__); return ''


def page(cfg, slug, L, parts, gen, gc, pix=()):
    title, desc, h1, lead, live, body, faq, (sec, btn) = parts
    pre, live = live.split('<!--mor-->') if '<!--mor-->' in live else ('', live)          # Phu Chi Fa: 'now' has its own card above the mornings
    base = cfg['url']
    url = f"{base}{'th/' if L == 'th' else ''}{slug}/"
    alt = f"{base}{'' if L == 'th' else 'th/'}{slug}/"
    en, th = f"{base}{slug}/", f"{base}th/{slug}/"
    root = "/th/" if L == "th" else "/"            # Thai guides lead to the Thai front page (24 Dec 2026)
    home = f"{root}?from=g-{slug}" + ("" if L == "th" else "#en")
    secs = "".join((f'<section class="card"><h2>{e(h)}</h2><ul>{"".join(f"<li>{x}</li>" for x in xs)}</ul></section>' if k in OPEN.get(slug, ()) else
                    f'<details class="card"><summary>{e(h)}</summary><ul>{"".join(f"<li>{x}</li>" for x in xs)}</ul></details>') for k, (h, xs) in enumerate(body) if xs)
    figs = "".join(f'<section class="card fig"><h2>{e(h)}</h2>{p}<p class="cap">{e(c)}</p></section>' for h, p, c in pix if p)
    q = "".join(f"<details class=\"card\"><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in faq)
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": L,
          "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faq]}
    nav = " ".join(f'<a href="/{"th/" if L == "th" else ""}{s}/">{e(NAV[L][s])}</a>' for s in SLUGS if s != slug)
    upd = dt.datetime.fromisoformat(gen).astimezone(dt.timezone(dt.timedelta(hours=7)))
    return f'''<!doctype html>
<html lang="{L}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)} · {e(UI[L]['home'])}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{en}"><link rel="alternate" hreflang="th" href="{th}"><link rel="alternate" hreflang="x-default" href="{en}">
<meta property="og:type" content="article"><meta property="og:site_name" content="Chiang Rai Today"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{base}share.png?v=hills1"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon-192.png?v=3"><link rel="apple-touch-icon" href="/icon-180.png?v=3"><meta name="theme-color" content="#6DB6DF" media="(prefers-color-scheme:light)"><meta name="theme-color" content="#0E2233" media="(prefers-color-scheme:dark)">
<link rel="stylesheet" href="/fonts/fonts.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}{HCSS}</style>
{gc}
</head>
<body>
<header class="hd"><div class="wrap">
<div class="top"><a href="{home}">← {e(UI[L]['home'])}</a><a href="{alt}" hreflang="{'en' if L == 'th' else 'th'}" lang="{'en' if L == 'th' else 'th'}">{e(UI[L]['other'])}</a></div>
<h1>{e(h1)}</h1>
<p class="lead">{lead}</p>
</div>{hills()}</header>
<div class="wrap">
{pre}{f'<section class="card live"><p class="k">{e(("Next mornings · as of" if L == "en" else "เช้าวันถัดไป · ข้อมูล ณ วันที่") if slug == "phu-chi-fa" else UI[L]["live"])} {e(day(upd.date(),L))}{"," if L == "en" else ""} {upd:%H:%M}{"" if L == "en" else " น."}</p>{live}</section>' if live else ''}
{figs}
<p><a class="btn" href="{root}?from=g-{slug}#{sec}">{e(btn)}</a>{f'<a class="btn alt" href="/{"th/" if L == "th" else ""}year/">{e(YEAR[L])}</a>' if slug in ('smoke-season', 'phu-chi-fa') else ''}</p>
{secs}
{q}
<p class="foot nav">{e(UI[L]['more'])}: {nav}</p>
<p class="foot">{e(UI[L]['free'])} <a href="{root}">chiangraitoday.org</a></p>
</div>
</body>
</html>
'''


def main():
    cfg = json.load(open('../site.json'))
    s = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
    D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    seasons = json.load(open('seasons.json')) if os.path.exists('seasons.json') else None
    hist = json.load(open('eq_hist.json')) if os.path.exists('eq_hist.json') else None
    m = re.search(r'<script data-goatcounter=[^>]*></script>', s)
    gc = m.group(0) if m else ''
    made = []
    if os.path.exists('../assets/mist_phu_chi_fa.jpg'): shutil.copy('../assets/mist_phu_chi_fa.jpg', os.path.join(SITE, 'mist_phu_chi_fa.jpg'))
    for L in ('en', 'th'):
        for slug in SLUGS:
            try:
                parts = {'smoke-season': lambda: smoke(D, seasons, L), 'air-quality-forecast': lambda: forecast(D, L),
                         'kok-river-arsenic': lambda: kok(D, L), 'earthquakes': lambda: quakes(D, hist, L), 'phu-chi-fa': lambda: phuchifa(D, L),
                         'mae-sai-air': lambda: maesai(D, L), 'kok-river-level': lambda: koklevel(D, L), 'about': lambda: about(D, L)}[slug]()
            except Exception as x:
                print(f"guides: {slug} {L} skipped ({type(x).__name__}: {x})"); continue
            d = os.path.join(SITE, *(['th'] if L == 'th' else []), slug)
            os.makedirs(d, exist_ok=True)
            try:
                pix = pics(slug, D, seasons, hist, L)
            except Exception as x:
                print(f"guides: pictures for {slug} {L} skipped ({type(x).__name__}: {x})"); pix = []
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page(cfg, slug, L, parts, D['gen'], gc, pix))
            made.append((L, slug))
    if cfg.get('index'):                                   # sitemap: the main page plus each guide with its language pair
        b = cfg['url']
        pair = f'<xhtml:link rel="alternate" hreflang="en" href="{b}"/><xhtml:link rel="alternate" hreflang="th" href="{b}th/"/>'
        urls = [f'<url><loc>{b}</loc>{pair}<changefreq>hourly</changefreq></url>', f'<url><loc>{b}th/</loc>{pair}<changefreq>hourly</changefreq></url>']
        for slug in SLUGS:
            if ('en', slug) in made and ('th', slug) in made:
                pair = f'<xhtml:link rel="alternate" hreflang="en" href="{b}{slug}/"/><xhtml:link rel="alternate" hreflang="th" href="{b}th/{slug}/"/>'
                urls += [f'<url><loc>{b}{slug}/</loc>{pair}<changefreq>daily</changefreq></url>', f'<url><loc>{b}th/{slug}/</loc>{pair}<changefreq>daily</changefreq></url>']
        open(os.path.join(SITE, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + ''.join(urls) + '</urlset>\n')
    print(f"guides: {len(made)} pages")


if __name__ == '__main__':
    main()
