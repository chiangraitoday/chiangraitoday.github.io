"""Topic pages for search engines, in English and Thai: /<slug>/ and /th/<slug>/.
Each answers one question people search for (smoke season, the PM2.5 forecast, Kok River arsenic, earthquakes),
with a few live figures baked in at every build and a button to the live card on the main page.
Run by site.py after the main page is written; reads ../_site/index.html (the page's data), seasons.json and
eq_hist.json; also rewrites ../_site/sitemap.xml to list every page with its language pair.
A problem here never stops the build: site.py calls it inside try/except."""
import html, json, os, re, statistics as S, datetime as dt
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.abspath('../_site')
SLUGS = ['smoke-season', 'air-quality-forecast', 'kok-river-arsenic', 'earthquakes']
LIM = 37.5                                       # Thai 24-hour PM2.5 standard since June 2023
BAND = {'en': ["Very good", "Good", "Moderate", "Starting to affect health", "Affects health"],
        'th': ["ดีมาก", "ดี", "ปานกลาง", "เริ่มมีผลกระทบต่อสุขภาพ", "มีผลกระทบต่อสุขภาพ"]}
DIRS = {'en': ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"],
        'th': ["เหนือ", "ตะวันออกเฉียงเหนือ", "ตะวันออก", "ตะวันออกเฉียงใต้", "ใต้", "ตะวันตกเฉียงใต้", "ตะวันตก", "ตะวันตกเฉียงเหนือ"]}
MON = {'en': "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
       'th': "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()}


def lvl(v): return 0 if v <= 15 else 1 if v <= 25 else 2 if v <= 37.5 else 3 if v <= 75 else 4
def e(s): return html.escape(str(s), quote=True)
def pct(a, b): return round(100 * a / b) if b else 0
def felt(m, km): return 2 if km <= 10 ** (.4 * m - .05) else 1 if m >= 2.5 and km <= min(350, 10 ** (.4 * m + .3)) else 0   # same rule as the quake card


def day(d, L, year=True):
    d = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d)[:10])
    y = f" {d.year + 543 if L == 'th' else d.year}" if year else ""
    return f"{d.day} {MON[L][d.month - 1]}{y}"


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
    over = [i for i, m in enumerate(med) if m > LIM]
    bad = [i for i, m in enumerate(med) if m > 75]
    pk = med.index(max(med))
    a, b, p = (d0 + dt.timedelta(over[0])), (d0 + dt.timedelta(over[-1])), (d0 + dt.timedelta(pk))
    ba, bb = (d0 + dt.timedelta(bad[0])), (d0 + dt.timedelta(bad[-1])) if bad else (None, None)
    rows = []
    for y in reversed(ys):
        pm = [x for x in seasons[y]['pm'] if x is not None]
        rows.append((y, sum(x > LIM for x in pm), sum(x > 75 for x in pm)))
    worst = max(rows, key=lambda r: r[1]); best = min(rows, key=lambda r: r[1])
    fy = (D.get('fy') or {}).get('y') or {}
    last = max(fy) if fy else None
    st = next((s for s in (D.get('st') or {}).get('list', []) if s['id'] == '57t'), None)
    t = (D.get('st') or {}).get('time', '')
    if L == 'en':
        title = "Chiang Rai smoke season: when it starts and how bad it gets"
        desc = f"When is burning season in Chiang Rai? Typically {day(a,L,0)} to {day(b,L,0)}, worst around {day(p,L,0)}. Eight seasons of official PM2.5 data, fires by country, and today's reading."
        h1 = "Chiang Rai smoke season"
        lead = f"In a typical year the air is over the Thai safe limit from about <b>{day(a,L,0)}</b> to <b>{day(b,L,0)}</b>, worst in early April. November to January is usually clean."
        live = f"<p>City station now (24-hour average, {e(t[11:16])}): <b>{st['pm']:.0f}</b> µg/m³ · {dot(st['pm'],L)}</p>" if st else ""
        body = [
            ("When it happens", [
                f"Typical day over the {LIM} limit: {day(a,L,0)} to {day(b,L,0)} (median of the {len(ys)} seasons {ys[0]} to {ys[-1]}).",
                f"Worst stretch, typically over 75: {day(ba,L,0)} to {day(bb,L,0)}. Peak around {day(p,L,0)}, near {max(med):.0f}." if bad else f"Peak around {day(p,L,0)}, near {max(med):.0f}.",
                "Rain ends it. The first storms of late April or May usually clear the air within days."]),
            ("How bad each season was", [f"Days over {LIM}, by season (1 Jan to 15 May, city station):"] + [
                f"{y}: {o} days ({o75} over 75)" for y, o, o75 in rows] + [
                f"Worst: {worst[0]} ({worst[1]} days). Best: {best[0]} ({best[1]} days). Weather drives much of the swing."]),
            ("Where the smoke comes from", ([
                f"Fires seen by satellite in the map area, {last} season: Myanmar {fy[last]['MM']:,}, Thailand {fy[last]['TH']:,}, Laos {fy[last]['LA']:,}.",
                "Most smoke is crop and forest burning, in Thailand and across the borders. Satellites miss fires under cloud and thick smoke."] if last else [])),
            ("If you live here or are visiting", [
                "Check the hour-by-hour forecast. Smoke often builds in the evening and clears a little by afternoon.",
                "On orange and red days, wear a well-fitted N95 or KN95 mask outdoors and keep windows shut.",
                "A HEPA air purifier in the bedroom helps most.",
                "Get free alerts on LINE or Telegram when the air turns worse."])]
        faq = [(f"When is smoke season in Chiang Rai?", f"Typically from about {day(a,L,0)} to {day(b,L,0)}, worst in early April. Days over 75 are most common from {day(ba,L,0)} to {day(bb,L,0)}." if bad else f"Typically from about {day(a,L,0)} to {day(b,L,0)}."),
               ("Is March a good time to visit Chiang Rai?", "Early March is often moderate; late March and April are usually the smokiest weeks of the year. November to January is the clearest time to visit."),
               ("What causes the smoke?", "Crop and forest burning in northern Thailand, Myanmar and Laos, trapped by dry, still air until the rains come.")]
        btn = "See this season on the live page"
    else:
        title = "ฤดูหมอกควันเชียงราย เริ่มเมื่อไร และหนักแค่ไหน"
        desc = f"ฝุ่น PM2.5 เชียงรายเกินมาตรฐานช่วงไหน โดยทั่วไป {day(a,L,0)} ถึง {day(b,L,0)} หนักสุดราว {day(p,L,0)} ข้อมูลทางการ 8 ฤดู จุดความร้อนแยกประเทศ และค่าฝุ่นวันนี้"
        h1 = "ฤดูหมอกควันเชียงราย"
        lead = f"ในปีปกติ ค่าฝุ่นเกินมาตรฐานของไทยตั้งแต่ราว <b>{day(a,L,0)}</b> ถึง <b>{day(b,L,0)}</b> หนักสุดต้นเดือนเมษายน ช่วงพฤศจิกายนถึงมกราคมอากาศมักดี"
        live = f"<p>สถานีในตัวเมืองตอนนี้ (ค่าเฉลี่ย 24 ชั่วโมง {e(t[11:16])} น.): <b>{st['pm']:.0f}</b> มคก./ลบ.ม. · {dot(st['pm'],L)}</p>" if st else ""
        body = [
            ("ช่วงเวลาที่เกิด", [
                f"ช่วงที่ค่าฝุ่นมักเกิน {LIM}: {day(a,L,0)} ถึง {day(b,L,0)} (ค่ามัธยฐานของ {len(ys)} ฤดู ปี {int(ys[0])+543} ถึง {int(ys[-1])+543})",
                f"ช่วงหนักที่สุด มักเกิน 75: {day(ba,L,0)} ถึง {day(bb,L,0)} สูงสุดราว {day(p,L,0)} ประมาณ {max(med):.0f}" if bad else f"สูงสุดราว {day(p,L,0)} ประมาณ {max(med):.0f}",
                "ฝนช่วยยุติฤดูหมอกควัน พายุฝนแรกปลายเมษายนหรือพฤษภาคมมักทำให้อากาศดีขึ้นภายในไม่กี่วัน"]),
            ("แต่ละฤดูหนักแค่ไหน", [f"จำนวนวันที่เกิน {LIM} แยกตามฤดู (1 ม.ค. ถึง 15 พ.ค. สถานีในตัวเมือง):"] + [
                f"{int(y)+543}: {o} วัน (เกิน 75: {o75} วัน)" for y, o, o75 in rows] + [
                f"หนักที่สุด: {int(worst[0])+543} ({worst[1]} วัน) เบาที่สุด: {int(best[0])+543} ({best[1]} วัน) สภาพอากาศมีผลต่อความแตกต่างมาก"]),
            ("ควันมาจากไหน", ([
                f"จุดความร้อนจากดาวเทียมในพื้นที่แผนที่ ฤดูปี {int(last)+543}: เมียนมา {fy[last]['MM']:,} ไทย {fy[last]['TH']:,} ลาว {fy[last]['LA']:,}",
                "ควันส่วนใหญ่มาจากการเผาพื้นที่เกษตรและป่า ทั้งในไทยและข้ามพรมแดน ดาวเทียมมองไม่เห็นไฟใต้เมฆและควันหนา"] if last else [])),
            ("สำหรับคนในพื้นที่และผู้มาเยือน", [
                "ดูพยากรณ์รายชั่วโมง ควันมักสะสมช่วงเย็นและเบาลงเล็กน้อยช่วงบ่าย",
                "วันที่เป็นสีส้มหรือแดง สวมหน้ากาก N95 หรือ KN95 ให้กระชับเมื่ออยู่กลางแจ้ง และปิดหน้าต่าง",
                "เครื่องฟอกอากาศแบบ HEPA ในห้องนอนช่วยได้มากที่สุด",
                "รับการแจ้งเตือนฟรีทาง LINE หรือ Telegram เมื่ออากาศแย่ลง"])]
        faq = [("ฤดูหมอกควันเชียงรายช่วงไหน", f"โดยทั่วไปราว {day(a,L,0)} ถึง {day(b,L,0)} หนักสุดต้นเดือนเมษายน"),
               ("ไปเชียงรายเดือนมีนาคมดีไหม", "ต้นมีนาคมมักอยู่ระดับปานกลาง ปลายมีนาคมและเมษายนมักเป็นช่วงที่ควันหนักที่สุดของปี ช่วงพฤศจิกายนถึงมกราคมอากาศดีที่สุด"),
               ("ควันเกิดจากอะไร", "การเผาพื้นที่เกษตรและป่าในภาคเหนือของไทย เมียนมา และลาว ประกอบกับอากาศแห้งและนิ่งจนกว่าฝนจะมา")]
        btn = "ดูฤดูนี้บนหน้าหลัก"
    return title, desc, h1, lead, live, body, faq, ('raceSec', btn)


def forecast(D, L):
    lg = (D.get('log') or [])
    last = lg[-1] if lg else None
    sc = D.get('score') or {}
    bk, se = sc.get('back') or {}, sc.get('season') or {}
    st = next((s for s in (D.get('st') or {}).get('list', []) if s['id'] == '57t'), None)
    rows = ""
    if last:
        for d in sorted(last['f']):
            v = last['f'][d]; w = (last.get('m') or {}).get(d)
            rows += f"<tr><td>{e(day(d,L,0))}</td><td><b>{v:.0f}</b> {dot(v,L)}</td><td>{'' if w is None else f'{w:.0f}'}</td></tr>"
    if L == 'en':
        title = "Chiang Rai PM2.5 forecast for the next 3 days, and how accurate it is"
        desc = "Tomorrow's PM2.5 for Chiang Rai city, built on the official station and checked every day. Right on about 2 in 3 days in past smoke seasons, against 3 in 10 for the raw world model."
        h1 = "Chiang Rai PM2.5 forecast"
        lead = "Daily 24-hour PM2.5 for the city for the next three days, beside the worldwide model it starts from. Hour by hour is on the live page."
        live = (f"<p>Forecast made {e(day(last['d'],L))}:</p><table><tr><th>Day</th><th>This page</th><th>Worldwide model</th></tr>{rows}</table>" if rows else "") + \
               (f"<p>City station now (24-hour average): <b>{st['pm']:.0f}</b> · {dot(st['pm'],L)}</p>" if st else "")
        body = [
            ("How accurate it is", [x for x in [
                f"Smoke seasons {se['years']} ({se['n']} days), next day's color right: this page {pct(se['hit'],se['n'])}%, worldwide model {pct(se['mhit'],se['n'])}%, \"same as yesterday\" {pct(se['phit'],se['n'])}%." if se.get('n') else None,
                f"Last {bk['n']} days: this page {bk['hit']} of {bk['n']}, worldwide model {bk['mhit']} of {bk['n']}." if bk.get('n') else None,
                "These are tests on past days. The live record started 11 Dec 2026 and is shown on the live page as it grows.",
                "Weak spot: the days the air turns. It catches some rises and falls, not most."] if x]),
            ("How it works", [
                "Start from the city station's last 24 hours (the official Pollution Control Department station).",
                "Add half the change the worldwide model (CAMS, from Open-Meteo) expects. The raw model reads low here.",
                "Hour by hour it follows the city's own daily rhythm, so evening smoke is not missed.",
                "Everything is checked against what the station later measures. The method and data are public."])]
        faq = [("How accurate is the Chiang Rai air forecast?", f"In past smoke seasons this page had the next day's color right on {pct(se.get('hit',0),se.get('n',0))}% of days, against {pct(se.get('mhit',0),se.get('n',0))}% for the raw worldwide model." if se.get('n') else "It is checked daily against the official station."),
               ("Where does the forecast come from?", "The official city station's last 24 hours plus half the change the CAMS worldwide model expects.")]
        btn = "Open the hour-by-hour forecast"
    else:
        title = "พยากรณ์ฝุ่น PM2.5 เชียงราย 3 วันข้างหน้า และแม่นแค่ไหน"
        desc = "พยากรณ์ฝุ่น PM2.5 ตัวเมืองเชียงรายวันพรุ่งนี้ อิงสถานีตรวจวัดทางการ ตรวจสอบทุกวัน ในฤดูหมอกควันที่ผ่านมาถูกราว 2 ใน 3 วัน เทียบกับ 3 ใน 10 ของแบบจำลองโลก"
        h1 = "พยากรณ์ฝุ่น PM2.5 เชียงราย"
        lead = "ค่าฝุ่นเฉลี่ย 24 ชั่วโมงของตัวเมือง 3 วันข้างหน้า เทียบกับแบบจำลองโลกที่ใช้เป็นจุดตั้งต้น รายชั่วโมงดูได้ที่หน้าหลัก"
        live = (f"<p>พยากรณ์เมื่อ {e(day(last['d'],L))}:</p><table><tr><th>วัน</th><th>หน้านี้</th><th>แบบจำลองโลก</th></tr>{rows}</table>" if rows else "") + \
               (f"<p>สถานีในตัวเมืองตอนนี้ (ค่าเฉลี่ย 24 ชั่วโมง): <b>{st['pm']:.0f}</b> · {dot(st['pm'],L)}</p>" if st else "")
        body = [
            ("แม่นแค่ไหน", [x for x in [
                f"ฤดูหมอกควันปี {se['years']} ({se['n']} วัน) ทายสีของวันถัดไปถูก: หน้านี้ {pct(se['hit'],se['n'])}% แบบจำลองโลก {pct(se['mhit'],se['n'])}% \"เท่ากับเมื่อวาน\" {pct(se['phit'],se['n'])}%" if se.get('n') else None,
                f"{bk['n']} วันล่าสุด: หน้านี้ถูก {bk['hit']} จาก {bk['n']} วัน แบบจำลองโลก {bk['mhit']} จาก {bk['n']} วัน" if bk.get('n') else None,
                "ตัวเลขเหล่านี้ทดสอบกับวันที่ผ่านมา ผลจริงเริ่มบันทึก 11 ธ.ค. 2569 และแสดงบนหน้าหลัก",
                "จุดอ่อน: วันที่ค่าฝุ่นเปลี่ยนทิศ จับได้บางวัน ไม่ใช่ส่วนใหญ่"] if x]),
            ("ทำงานอย่างไร", [
                "เริ่มจากค่า 24 ชั่วโมงล่าสุดของสถานีในตัวเมือง (สถานีของกรมควบคุมมลพิษ)",
                "บวกครึ่งหนึ่งของการเปลี่ยนแปลงที่แบบจำลองโลก (CAMS ผ่าน Open-Meteo) คาดไว้ แบบจำลองดิบมักต่ำกว่าจริงในพื้นที่นี้",
                "รายชั่วโมงใช้จังหวะประจำวันของตัวเมืองเอง จึงไม่พลาดควันช่วงเย็น",
                "ทุกค่าตรวจกับค่าที่สถานีวัดได้ภายหลัง วิธีและข้อมูลเปิดเผยทั้งหมด"])]
        faq = [("พยากรณ์ฝุ่นเชียงรายแม่นแค่ไหน", f"ในฤดูหมอกควันที่ผ่านมา หน้านี้ทายสีของวันถัดไปถูก {pct(se.get('hit',0),se.get('n',0))}% ของวัน เทียบกับ {pct(se.get('mhit',0),se.get('n',0))}% ของแบบจำลองโลก" if se.get('n') else "ตรวจสอบทุกวันกับสถานีทางการ"),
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
        desc = f"Arsenic in the Kok River at Chiang Rai: the latest Pollution Control Department round ({rd.get('when_en','')}), every round since March 2025, and tap water."
        h1 = "Kok River arsenic"
        lead = e(rd.get('text_en', ''))
        live = (f"<p>Tap water: average {e(tap['avg'])} mg/L ({e(day(tap['avg_date'],L))}), limit {e(tap['limit'])}.</p>" if tap.get('avg') else "")
        body = [("Recent rounds", [hline(*h) for h in hist] + [f"Limit {lim:.3f} mg/L. Source: <a href=\"{e(src)}\">Pollution Control Department reports</a>."]),
                ("What it means", [
                    "The highest readings are often at the Myanmar border (Tha Ton), so the arsenic is coming from upstream.",
                    "Don't drink or cook with untreated river water.",
                    "Skip river shellfish; follow Fisheries notices on fish.",
                    "The WHO says water with arsenic in it can still be used for bathing and washing clothes. Low-arsenic water matters for drinking and cooking.",
                    "Skin irritation after river contact: call 1422 (disease control).",
                    "New official results appear here and in the free alerts, usually 3 to 4 weeks after sampling."])]
        faq = [("Is the Kok River safe to swim in?", "The WHO says water with arsenic in it can still be used for bathing; the concern is drinking and cooking with it. If your skin is irritated after river contact, call 1422. Check the latest round for the point nearest you."),
               ("Is Chiang Rai tap water safe from arsenic?", f"Tests reported an average of {tap.get('avg','')} mg/L in town tap water, under the {tap.get('limit','0.010')} limit." if tap.get('avg') else "Town water is treated; see the live card for the latest tests.")]
        btn = "Open the Kok River map"
    else:
        title = "สารหนูแม่น้ำกก ผลตรวจทางการล่าสุด"
        desc = f"สารหนูในแม่น้ำกก จังหวัดเชียงราย ผลตรวจรอบล่าสุดของกรมควบคุมมลพิษ ({rd.get('when_th','')}) ทุกรอบตั้งแต่มีนาคม 2568 และน้ำประปา"
        h1 = "สารหนูในแม่น้ำกก"
        lead = e(rd.get('text_th', ''))
        live = (f"<p>น้ำประปา: เฉลี่ย {e(tap['avg'])} มก./ล. ({e(day(tap['avg_date'],L))}) ค่ามาตรฐาน {e(tap['limit'])}</p>" if tap.get('avg') else "")
        body = [("ผลตรวจรอบล่าสุด", [hline(*h) for h in hist] + [f"ค่ามาตรฐาน {lim:.3f} มก./ล. ที่มา: <a href=\"{e(src)}\">รายงานของกรมควบคุมมลพิษ</a>"]),
                ("หมายความว่าอย่างไร", [
                    "ค่าสูงสุดมักอยู่ที่ชายแดนเมียนมา (ท่าตอน) แสดงว่าสารหนูมาจากต้นน้ำ",
                    "อย่าดื่มหรือใช้น้ำจากแม่น้ำที่ยังไม่ผ่านการบำบัดประกอบอาหาร",
                    "หลีกเลี่ยงหอยจากแม่น้ำ และติดตามประกาศกรมประมงเรื่องปลา",
                    "องค์การอนามัยโลก (WHO) ระบุว่าน้ำที่มีสารหนูยังใช้อาบน้ำและซักผ้าได้ ส่วนน้ำดื่มและน้ำประกอบอาหารควรเป็นน้ำที่มีสารหนูต่ำ",
                    "ระคายเคืองผิวหนังหลังสัมผัสน้ำในแม่น้ำ โทร 1422 (กรมควบคุมโรค)",
                    "ผลทางการรอบใหม่จะขึ้นที่นี่และในการแจ้งเตือนฟรี โดยปกติ 3 ถึง 4 สัปดาห์หลังเก็บตัวอย่าง"])]
        faq = [("เล่นน้ำในแม่น้ำกกปลอดภัยไหม", "องค์การอนามัยโลกระบุว่าน้ำที่มีสารหนูยังใช้อาบน้ำได้ ความกังวลหลักคือการดื่มและประกอบอาหาร หากผิวหนังระคายเคืองหลังสัมผัสน้ำในแม่น้ำ โทร 1422 ดูผลรอบล่าสุดของจุดที่ใกล้คุณ"),
               ("น้ำประปาเชียงรายมีสารหนูไหม", f"ผลตรวจรายงานค่าเฉลี่ย {tap.get('avg','')} มก./ล. ในน้ำประปาในเมือง ต่ำกว่าค่ามาตรฐาน {tap.get('limit','0.010')}" if tap.get('avg') else "น้ำประปาในเมืองผ่านการบำบัด ดูผลล่าสุดบนหน้าหลัก")]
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
                    "Felt quake alerts go out on LINE and Telegram, day or night."])]
        faq = [("Was there an earthquake in Chiang Rai today?", "The live quake card shows every quake on the map for the last 30 days, updated every hour and sooner after a felt quake."),
               ("Does Chiang Rai get strong earthquakes?", f"Rarely. Since {frm}, {len(hf)} quakes of magnitude 5.5 or more were likely felt in the city. The closest was magnitude {cl[1]}, {cl[4]} km {DIRS[L][cl[5]]} of the city, on {day(cl[0],L)}{' (the Mae Lao quake)' if cl[0] == '2014-05-05' else ''}." if hf else "Rarely.")]
        btn = "Open the earthquake map"
    else:
        title = "แผ่นดินไหวที่รู้สึกได้ในเชียงราย วันนี้ เดือนนี้ และตั้งแต่ปี 2519"
        desc = f"แผ่นดินไหวเชียงรายวันนี้ รายการแผ่นดินไหว 30 วันล่าสุดใกล้เชียงราย เมียนมา และลาว ครั้งไหนน่าจะรู้สึกได้ในตัวเมือง และครั้งรุนแรงตั้งแต่ปี {frm+543}"
        h1 = "แผ่นดินไหวกับเชียงราย"
        lead = f"30 วันล่าสุดมีแผ่นดินไหวบนแผนที่ <b>{len(rec)}</b> ครั้ง" + (f" <b>{len(rf)}</b> ครั้งแรงหรือใกล้พอที่จะรู้สึกได้ในตัวเมือง" if rf else " ไม่มีครั้งที่น่าจะรู้สึกได้ในตัวเมือง")
        live = "".join(f"<p>{e(rl(x))} · {'น่าจะรู้สึกได้' if felt(x[1],x[5])==2 else 'อาจรู้สึกได้เล็กน้อย'}</p>" for x in rf[-5:]) or \
               (f"<p>ครั้งใหญ่สุดใน 30 วัน: {e(rl(big))}</p>" if big else "")
        body = [(f"แผ่นดินไหวที่น่าจะรู้สึกได้ในตัวเมืองตั้งแต่ปี {frm+543} (ขนาด 5.5 ขึ้นไป)", [e(hl(x)) for x in hf] + ["ภาคเหนือของไทยอยู่ใกล้รอยเลื่อนที่มีพลังในเมียนมาและลาว การสั่นไหวรุนแรงในตัวเมืองเกิดไม่บ่อย การสั่นเบา ๆ จากแผ่นดินไหวใหญ่ที่อยู่ไกลพบได้บ่อยกว่า"]),
                ("ตัดสินอย่างไรว่า \"รู้สึกได้\"", [
                    "นับว่าน่าจะรู้สึกได้เมื่อขนาดใหญ่พอสำหรับระยะห่างจากตัวเมือง ครั้งที่เล็กหรือไกลกว่าอาจรู้สึกได้เล็กน้อยบนชั้นสูง",
                    "ที่มา: กรมอุตุนิยมวิทยา และสำนักงานสำรวจธรณีวิทยาสหรัฐฯ สำหรับข้อมูลย้อนหลัง รายการอาจช้าเป็นนาทีถึงชั่วโมง",
                    "การแจ้งเตือนแผ่นดินไหวที่รู้สึกได้ส่งทาง LINE และ Telegram ทั้งกลางวันและกลางคืน"])]
        faq = [("วันนี้เชียงรายมีแผ่นดินไหวไหม", "การ์ดแผ่นดินไหวบนหน้าหลักแสดงทุกครั้งบนแผนที่ใน 30 วันล่าสุด อัปเดตทุกชั่วโมง และเร็วขึ้นหลังแผ่นดินไหวที่รู้สึกได้"),
               ("เชียงรายมีแผ่นดินไหวรุนแรงไหม", f"ไม่บ่อย ตั้งแต่ปี {frm+543} มีแผ่นดินไหวขนาด 5.5 ขึ้นไปที่น่าจะรู้สึกได้ในตัวเมือง {len(hf)} ครั้ง ครั้งที่ใกล้ที่สุดคือขนาด {cl[1]} ห่าง {cl[4]} กม. ทางทิศ{DIRS[L][cl[5]]} เมื่อ {day(cl[0],L)}{' (แผ่นดินไหวแม่ลาว)' if cl[0] == '2014-05-05' else ''}" if hf else "ไม่บ่อย")]
        btn = "เปิดแผนที่แผ่นดินไหว"
    return title, desc, h1, lead, live, body, faq, ('eqSec', btn)


# ---------- page shell ----------
NAV = {'en': {'smoke-season': "Smoke season", 'air-quality-forecast': "PM2.5 forecast", 'kok-river-arsenic': "Kok River arsenic", 'earthquakes': "Earthquakes"},
       'th': {'smoke-season': "ฤดูหมอกควัน", 'air-quality-forecast': "พยากรณ์ฝุ่น", 'kok-river-arsenic': "สารหนูแม่น้ำกก", 'earthquakes': "แผ่นดินไหว"}}
UI = {'en': {'home': "Chiang Rai Today", 'live': "Live now", 'upd': "Updated", 'more': "More guides", 'other': "อ่านภาษาไทย", 'free': "Free community page · no ads, no sponsors. Made by a Chiang Rai resident.", 'alerts': "Get free alerts"},
      'th': {'home': "เชียงรายวันนี้", 'live': "ตอนนี้", 'upd': "อัปเดต", 'more': "คู่มืออื่น", 'other': "Read in English", 'free': "หน้าชุมชน ใช้ฟรี ไม่มีโฆษณา ไม่มีผู้สนับสนุน จัดทำโดยผู้อยู่อาศัยในเชียงราย", 'alerts': "รับการแจ้งเตือนฟรี"}}
CSS = """:root{color-scheme:light;--bg:#E8EEEC;--surface:#FFF;--ink:#10202F;--ink2:#35465A;--ink3:#5A6978;--rule:#CCD6D4;--accent:#234E7D;--accent-bg:#DDE8F2;--sh:0 1px 2px rgba(16,32,47,.05),0 6px 18px rgba(16,32,47,.06);--b0:#3BA7E0;--b1:#45A862;--b2:#F0C030;--b3:#EE8A2B;--b4:#E5574B}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#0D151D;--surface:#17222E;--ink:#EEF3F7;--ink2:#B7C4CF;--ink3:#8896A3;--rule:#2C3B4A;--accent:#8DB8E8;--accent-bg:#1B2E42;--sh:none;--b0:#4AA9DC;--b1:#4FAE6B;--b2:#E6BA36;--b3:#E88B33;--b4:#E2635A}}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 "IBM Plex Sans Thai","Anuphan",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:760px;margin:0 auto;padding:18px max(16px,env(safe-area-inset-left,0px)) 56px}
a{color:var(--accent)}.top{display:flex;justify-content:space-between;gap:12px;font-size:14px;margin-bottom:14px}.top a{text-decoration:none;font-weight:600}
h1{font:600 28px/1.25 "Anuphan","IBM Plex Sans Thai",system-ui,sans-serif;margin:6px 0 8px}h2{font:600 19px/1.35 "Anuphan","IBM Plex Sans Thai",system-ui,sans-serif;margin:0 0 6px}
.lead{font-size:17px;color:var(--ink2);margin:0 0 16px}.card{background:var(--surface);border:1px solid var(--rule);border-radius:14px;box-shadow:var(--sh);padding:14px 16px;margin:0 0 14px}
.live{border-left:4px solid var(--accent)}.live p{margin:4px 0}.k{font-size:13px;color:var(--ink3);text-transform:uppercase;letter-spacing:.04em;margin:0 0 4px}
ul{margin:0;padding-left:20px}li{margin:3px 0}table{border-collapse:collapse;width:100%;font-size:15px;margin:6px 0}th,td{text-align:left;padding:5px 8px 5px 0;border-bottom:1px solid var(--rule)}th{font-weight:600;color:var(--ink3);font-size:13px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin:0 5px 0 4px;vertical-align:baseline}
.btn{display:inline-block;background:var(--accent);color:var(--surface);padding:10px 16px;border-radius:999px;text-decoration:none;font-weight:600;margin:4px 8px 4px 0}.btn.alt{background:var(--surface);color:var(--accent);border:1px solid var(--rule)}
details summary{cursor:pointer;font-weight:600}.foot{font-size:13px;color:var(--ink3);margin-top:22px}.nav a{margin-right:12px;white-space:nowrap}"""


def page(cfg, slug, L, parts, gen, gc):
    title, desc, h1, lead, live, body, faq, (sec, btn) = parts
    base = cfg['url']
    url = f"{base}{'th/' if L == 'th' else ''}{slug}/"
    alt = f"{base}{'' if L == 'th' else 'th/'}{slug}/"
    en, th = f"{base}{slug}/", f"{base}th/{slug}/"
    home = f"/?from=g-{slug}#{L}"
    secs = "".join(f'<section class="card"><h2>{e(h)}</h2><ul>{"".join(f"<li>{x}</li>" for x in xs)}</ul></section>' for h, xs in body if xs)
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
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{base}share.png?v=dark1"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon-192.png?v=2"><link rel="apple-touch-icon" href="/icon-180.png?v=2"><meta name="theme-color" content="#E8EEEC">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anuphan:wght@400;600&family=IBM+Plex+Sans+Thai:wght@400;500;600&display=swap">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
{gc}
</head>
<body>
<div class="wrap">
<div class="top"><a href="{home}">← {e(UI[L]['home'])}</a><a href="{alt}" hreflang="{'en' if L == 'th' else 'th'}" lang="{'en' if L == 'th' else 'th'}">{e(UI[L]['other'])}</a></div>
<h1>{e(h1)}</h1>
<p class="lead">{lead}</p>
{f'<section class="card live"><p class="k">{e(UI[L]["live"])} · {e(UI[L]["upd"])} {e(day(upd.date(),L))} {upd:%H:%M}</p>{live}</section>' if live else ''}
<p><a class="btn" href="/?from=g-{slug}#{sec}">{e(btn)}</a></p>
{secs}
{q}
<p class="foot nav">{e(UI[L]['more'])}: {nav}</p>
<p class="foot">{e(UI[L]['free'])} <a href="/">chiangraitoday.org</a></p>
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
    for L in ('en', 'th'):
        for slug in SLUGS:
            try:
                parts = {'smoke-season': lambda: smoke(D, seasons, L), 'air-quality-forecast': lambda: forecast(D, L),
                         'kok-river-arsenic': lambda: kok(D, L), 'earthquakes': lambda: quakes(D, hist, L)}[slug]()
            except Exception as x:
                print(f"guides: {slug} {L} skipped ({type(x).__name__}: {x})"); continue
            d = os.path.join(SITE, *(['th'] if L == 'th' else []), slug)
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page(cfg, slug, L, parts, D['gen'], gc))
            made.append((L, slug))
    if cfg.get('index'):                                   # sitemap: the main page plus each guide with its language pair
        b = cfg['url']
        urls = [f'<url><loc>{b}</loc><changefreq>hourly</changefreq></url>']
        for slug in SLUGS:
            if ('en', slug) in made and ('th', slug) in made:
                pair = f'<xhtml:link rel="alternate" hreflang="en" href="{b}{slug}/"/><xhtml:link rel="alternate" hreflang="th" href="{b}th/{slug}/"/>'
                urls += [f'<url><loc>{b}{slug}/</loc>{pair}<changefreq>daily</changefreq></url>', f'<url><loc>{b}th/{slug}/</loc>{pair}<changefreq>daily</changefreq></url>']
        open(os.path.join(SITE, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + ''.join(urls) + '</urlset>\n')
    print(f"guides: {len(made)} pages")


if __name__ == '__main__':
    main()
