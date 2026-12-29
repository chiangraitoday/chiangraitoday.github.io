"""Today's air in plain words, both languages, for readers without scripts, search engines and AI assistants (24 Dec 2026).
Every number carries its time, so an old copy cannot pass for now. Same scales as the page: English US AQI, Thai PM2.5."""
import html, datetime as dt
from alert import advice, us_aqi, lvl, uql, strings


def block(D, first='en'):
    B = dt.timezone(dt.timedelta(hours=7)); gen = dt.datetime.fromisoformat(D['gen']).astimezone(B); th, us = strings(); e = html.escape
    MT = "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()
    dE = lambda d: f"{d.day} {d:%b} {d.year}"; dT = lambda d: f"{d.day} {MT[d.month - 1]} {d.year + 543}"
    aq = D.get('aq') or {}; t = aq.get('obsUntil'); V = dict(zip(aq.get('time') or [], aq.get('pm') or [])); en, tx = [], []
    if t and V.get(t) is not None:
        v = V[t]; a = dt.datetime.fromisoformat(t); b = a + dt.timedelta(hours=1); ae, at = advice(v)
        en.append(f"<b>Chiang Rai city air, measured {a:%H:%M} to {b:%H:%M} on {dE(a)}: US AQI {us_aqi(v)} ({us[uql(v)]}), PM2.5 {round(v)} \u00b5g/m\u00b3.</b> {e(ae)}")
        tx.append(f"<b>ฝุ่นในตัวเมืองเชียงราย วัดเวลา {a:%H:%M} ถึง {b:%H:%M} น. วันที่ {dT(a)}: PM2.5 {round(v)} มคก./ลบ.ม. ({th[lvl(v)]})</b> {e(at)}")
    else:
        en.append("<b>The city air sensor has no recent reading.</b>"); tx.append("<b>ยังไม่มีข้อมูลค่าฝุ่นล่าสุดจากสถานีวัดฝุ่นในตัวเมือง</b>")
    f = ((D.get('log') or [{}])[-1].get('f') or {}); ds = [k for k in sorted(f) if k > gen.date().isoformat()][:3]
    if ds:
        p = lambda k: dt.date.fromisoformat(k)
        en.append("Forecast, daily average: " + ", ".join(f"{p(k):%A} {dE(p(k))} US AQI {us_aqi(f[k])} ({us[uql(f[k])]})" for k in ds) + ".")
        tx.append("พยากรณ์ค่าเฉลี่ยรายวัน: " + " ".join(f"{dT(p(k))} PM2.5 {round(f[k])} ({th[lvl(f[k])]})" for k in ds))
    w = next((x for x in ((D.get('wl') or {}).get('st') or []) if x.get('id') == 479230), None)
    if w:
        up = w['below'] < 0
        en.append(f"Kok River in the city at {w['at'][11:16]}: {abs(w['below']):.1f} m {'above' if up else 'below'} the top of the bank.")
        tx.append(f"แม่น้ำกกในตัวเมือง เวลา {w['at'][11:16]} น.: {'สูงกว่า' if up else 'ต่ำกว่า'}ขอบตลิ่ง {abs(w['below']):.1f} เมตร")
    en.append(f"Page made {gen:%H:%M} on {dE(gen)}, rebuilt about every hour. Sources: Air4Thai (Pollution Control Department), Open-Meteo, CAMS, NASA FIRMS, ThaiWater.")
    tx.append(f"อัปเดตล่าสุดเมื่อ {gen:%H:%M} น. วันที่ {dT(gen)} อัปเดตประมาณทุกชั่วโมง แหล่งข้อมูล: Air4Thai (กรมควบคุมมลพิษ), Open-Meteo, CAMS, NASA FIRMS, ThaiWater")
    x = lambda L, r: f'<div class="pl" lang="{L}">' + "".join(f"<p>{i}</p>" for i in r) + "</div>"
    return ('<style>.pl p{margin:0 0 10px;font-size:15px;line-height:1.5}html[lang=en] .pl[lang=th],html[lang=th] .pl[lang=en]{display:none}</style>'
            + (x('th', tx) + x('en', en) if first == 'th' else x('en', en) + x('th', tx)))
