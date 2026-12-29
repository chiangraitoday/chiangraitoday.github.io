# Sends a LINE message when the air measured at the city station changes level in a way that matters.
# Runs in the workflow's gate job, about every 10 minutes, apart from the hourly build. It fetches the station's
# hourly readings itself (Air4Thai history feed, like obs_fetch.py) and falls back to the built page (index.html).
# The last alert state is ../data/alert.json.
# Needs the repo secret LINE_TOKEN (channel access token). Without it, it does nothing.
# Sends by broadcast: everyone who has added the account as a LINE friend gets it. Each follower counts
# against the monthly quota (free plan: 300), so check the follower count before sharing the QR code widely.
# Never fails the build: every problem is printed and the script exits 0.
#
# Rule (from 21 Dec 2026; before that, any change touching Thailand's moderate, about 87 messages a month):
#   - Only a fresh measured reading counts (under 3 hours old). Never the forecast.
#   - Alert levels on the US AQI: 0 up to 100 (good and moderate), 1 to 150 (unhealthy for sensitive groups),
#     2 to 200 (unhealthy), 3 the same band but PM2.5 over 75 (from 23 Dec 2026: Thailand's advice turns to "stay indoors" there),
#     4 to 300 (very unhealthy), 5 above. A message goes out when the alert level changes,
#     so mostly when the air crosses AQI 100 (PM2.5 35.4), about 36 to 48 a month in the 30-day replay.
#   - At most one message every 3 hours, and none from 23:00 to 06:00 Bangkok time,
#     except a rise to level 2 (red, AQI 151) or above, which always goes out. A change held back is looked at again next run.
#   - From 24 Dec 2026: one odd hour never sends a message. The newest reading and the one before it (up to 3 hours older, when hours are
#     missing) must both be past the line, and "better" also needs both to be 20% below it. Real hours 1 Oct to 20 Dec: 61 messages became 30.
#   - Readings that cannot be real are dropped first (readings.py).
#   - From 24 Dec 2026: when the station has been silent for 5 hours (or repeats one value for 12), followers get one message that
#     alerts are on hold, between 06:00 and 23:00, and one when readings are back. Silence must not read as "the air is fine".
#   - Words: the English part gives only the US AQI and its band; the Thai part gives only PM2.5 and Thailand's band.
#   - Advice (from 23 Dec 2026, the owner approved each line): one line per PM2.5 level, the same in both languages (ADVICE below).
#     It follows Thailand's Department of Health levels, plus the US caution at the low end.
#   - state "band" keeps Thailand's level for the desk history; "ab" is the alert level.
#   - The first run with secrets sends one "alerts are on" message with the current reading.
# ALERT_DRY=1 prints the message instead of sending it, and does not save the state.
import json, os, re, sys, urllib.request, urllib.error
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from readings import clean

BKK = ZoneInfo("Asia/Bangkok")
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "..", "data", "alert.json")
LOG = os.path.join(HERE, "..", "data", "alerts_log.jsonl")   # running history for the desk: one line per send, failure or first hold
COOL = timedelta(hours=3)
QUIET = (23, 6)
DOWN = 0.8                       # "better" needs two readings at or under this share of the line they came down through
FLOOR = [0, 35.5, 55.5, 75.1, 125.5, 225.5]      # the lowest PM2.5 of each alert level (abl)
FRESH = timedelta(hours=4)        # an older reading sends nothing (3 until 24 Dec: Air4Thai can be over 2 hours late, so one missing hour made us blind)
SILENT = timedelta(hours=5)       # no new reading for this long: tell followers
HOURS = os.path.join(HERE, "..", "data", "hours.csv")


def lvl(v):
    return 0 if v <= 15 else 1 if v <= 25 else 2 if v <= 37.5 else 3 if v <= 75 else 4


# US AQI from PM2.5 (EPA breakpoints, 2024 revision), shown beside the PM2.5 figure (20 Dec 2026). The alert still fires on Thailand's scale (lvl above).
AQB = [(0, 9, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150), (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500)]


def abl(v):
    """Alert level: US AQI 0 up to 100, 1 to 150, 2 to 200, 3 the same but PM2.5 over 75 (23 Dec 2026), 4 to 300, 5 above."""
    a = us_aqi(v)
    return 0 if a <= 100 else 1 if a <= 150 else (2 if v <= 75 else 3) if a <= 200 else 4 if a <= 300 else 5


def uql(v):
    """US band index, as on the page: 0 good ... 5 hazardous."""
    c = int(v * 10) / 10
    return 0 if c <= 9 else 1 if c <= 35.4 else 2 if c <= 55.4 else 3 if c <= 125.4 else 4 if c <= 225.4 else 5


RISK_EN = "Children, older people and anyone with heart or lung disease"
RISK_TH = "เด็ก ผู้สูงอายุ และผู้ที่มีโรคหัวใจหรือโรคปอด"
ADVICE = [   # (PM2.5 up to, English, Thai). Approved by the owner 23 Dec 2026; the Thai was back-translated. Change only with his yes.
    (15, "If you are very sensitive to dust, cut back on long, hard exercise outside.",
         "ผู้ที่ไวต่อฝุ่นมากควรลดการออกกำลังกายหนักกลางแจ้งเป็นเวลานาน"),
    (25, f"{RISK_EN}: avoid exercise outside.",
         f"{RISK_TH} ควรหลีกเลี่ยงการออกกำลังกายกลางแจ้ง"),
    (35.4, f"Everyone: avoid hard exercise outside. {RISK_EN}: wear a mask and cut time outside.",
         f"ทุกคนควรหลีกเลี่ยงการออกกำลังกายหนักกลางแจ้ง {RISK_TH} ควรสวมหน้ากากและลดเวลาอยู่กลางแจ้ง"),
    (75, f"Wear an N95 mask outside and cut time outside. {RISK_EN}: exercise indoors.",
         f"สวมหน้ากาก N95 เมื่ออยู่กลางแจ้ง และลดเวลาอยู่นอกอาคาร {RISK_TH} ควรออกกำลังกายในร่ม"),
    (float("inf"), "Avoid all outdoor activity. Stay indoors with windows shut, and run an air purifier if you have one. If you must go out, wear an N95 mask.",
         "งดกิจกรรมกลางแจ้ง อยู่ในอาคาร ปิดหน้าต่าง และเปิดเครื่องฟอกอากาศถ้ามี หากจำเป็นต้องออกไปข้างนอก ให้สวมหน้ากาก N95")]


def advice(v):
    """(English, Thai) for a PM2.5 reading. 35.4 is cut like the US AQI cuts it (one decimal), so the line changes with the alert."""
    c = int(v * 10) / 10
    return next((en, th) for top, en, th in ADVICE if (c if top == 35.4 else v) <= top)


UDOT = "🟢🟡🟠🔴🟣🟤"   # US colours: green, yellow, orange, red, purple, maroon
UCOL = ["#00A651", "#E8C200", "#F28C28", "#E5383B", "#8F3F97", "#7E0023"]
TDOT = "🔵🟢🟡🟠🔴"     # Thailand's colours on the page: blue, green, yellow, orange, red


def us_aqi(v):
    c = int(v * 10) / 10
    if c > 325.4:
        return 500
    lo, hi, a, b = next(r for r in AQB if c <= r[1])
    return int((b - a) / (hi - lo) * (c - lo) + a + 0.5)   # half up, as the page does


def strings():
    # The page's own band names, so the message never drifts from the page: Thailand's in Thai, the US AQI's in English.
    import tplsrc; t = tplsrc.read()
    band = [json.loads(m) for m in re.findall(r'\bband:(\[[^\]]*\])', t)]
    assert len(band) >= 2 and all(len(x) == 5 for x in band[:2])
    m = re.search(r'SCX=\{en:\{band:(\[[^\]]*\])', t)   # the page's US AQI words (21 Dec 2026)
    uband = json.loads(m.group(1))
    assert len(uband) == 6
    return band[1], uband


def last_two(h):
    """(newest value, its hour, the value before it or None when that is over 3 hours older) from {hour: value}, impossible readings dropped."""
    h = clean(h, datetime.now(BKK).replace(tzinfo=None) if not os.environ.get("ALERT_NOW") else None)
    if not h: return None
    ks = sorted(h)
    f = lambda k: datetime.fromisoformat(k).replace(tzinfo=BKK)
    at = f(ks[-1])
    return h[ks[-1]], at, (h[ks[-2]] if len(ks) > 1 and at - f(ks[-2]) <= timedelta(hours=3) else None)


def last_seen():
    """The newest measured hour in our own hourly record (data/hours.csv), for when Air4Thai cannot be read at all."""
    try:
        import csv
        t = max(r["hour"] for r in csv.DictReader(open(HOURS)) if r.get("measured"))
        return datetime.fromisoformat(t).replace(tzinfo=BKK)
    except Exception:
        return None


def reading_live():
    """(PM2.5, hour, value an hour before) for the city station (57t), straight from Air4Thai. None if it fails."""
    import ssl
    try:
        ctx = ssl.create_default_context()
        ctx.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN
        ctx.load_verify_locations(os.path.join(HERE, "le-chain.pem"))
        today = datetime.now(BKK).date()
        u = ("https://air4thai.pcd.go.th/webV2/history/api/data.php?stationID=57t&param=PM25&type=hr"
             f"&stime=00&etime=23&sdate={today - timedelta(days=1)}&edate={today}")
        req = urllib.request.Request(u, headers={"User-Agent": "ChiangRaiToday community page"})
        rows = json.load(__import__("a4ssl").urlopen(req, timeout=30))["stations"][0]["data"]
        return last_two({r["DATETIMEDATA"][:16].replace(" ", "T"): r.get("PM25") for r in rows if r.get("DATETIMEDATA")})
    except Exception as e:
        print("alert: station fetch failed,", type(e).__name__)
        return None


def reading(page):
    s = open(page, encoding="utf-8").read()
    i = s.index("const D=") + 8
    D, _ = json.JSONDecoder().raw_decode(s[i:])
    aq = D.get("aq") or {}
    t = aq.get("obsUntil")
    if not t or t not in aq.get("time", []):
        return None
    h = {k: v for k, v in zip(aq["time"], aq["pm"]) if v is not None and k <= t}
    return last_two(h) if t in h else None


HEAD = {"on": ("Air alerts are on", "เปิดการแจ้งเตือนฝุ่นแล้ว"), "up": ("Air got worse", "คุณภาพอากาศแย่ลง"),
        "back": ("Air alerts are back on", "กลับมาแจ้งเตือนฝุ่นแล้ว")}


def parts(kind, v, at, B):
    """The English half (US AQI only) and the Thai half (PM2.5 only), 21 Dec 2026."""
    bth, uband = B
    adv_en, adv_th = advice(v)
    l, u, hm, a = lvl(v), uql(v), at.strftime("%H:%M"), us_aqi(v)
    he, ht = HEAD.get(kind, ("Air got better", "คุณภาพอากาศดีขึ้น"))
    return {"dot_en": UDOT[u], "dot_th": TDOT[l], "he": he, "ht": ht,
            "en": f"US AQI {a} at {hm} · {uband[u]}", "en_adv": adv_en,
            "th": f"PM2.5 {round(v)} มคก./ลบ.ม. เวลา {hm} น. · {bth[l]}", "th_adv": adv_th}


def message(kind, v, at, B):
    # Short on purpose (15 Dec): one headline and one line of advice per language, then a link to the air card.
    p = parts(kind, v, at, B)
    return (f"{p['dot_en']} {p['he']} · {p['en']}\n{p['en_adv']}\n\n{p['dot_th']} {p['ht']} · {p['th']}\n{p['th_adv']}"
            "\n\nhttps://chiangraitoday.org/?from=alert")   # 22 Dec 2026: the home page, whose preview picture is the fixed share.png; the
                                                          # /s/air/ preview could show an older chart than the reading in the text


def silent_parts(at):
    """The "alerts are on hold" message. at = the last measured hour; it ended an hour later."""
    e = at + timedelta(hours=1)
    d_en, d_th = f"{e:%H:%M} on {e.day} {e:%b}", f"{e:%H:%M} น. วันที่ {e.day} {'ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.'.split()[e.month - 1]}"
    return (("Air alerts are on hold", f"We have had no new readings from the city air sensor since {d_en}. We can't tell you if the air changes until readings are back. The page shows a forecast until then."),
            ("หยุดแจ้งเตือนฝุ่นชั่วคราว", f"เราไม่ได้รับค่าใหม่จากสถานีวัดฝุ่นในตัวเมืองตั้งแต่เวลา {d_th} เราจึงแจ้งเตือนไม่ได้จนกว่าจะได้รับค่าอีกครั้ง ระหว่างนี้หน้าเว็บแสดงค่าพยากรณ์"))


def silent_message(at):
    (h1, t1), (h2, t2) = silent_parts(at)
    return f"⚪ {h1}\n{t1}\n\n⚪ {h2}\n{t2}\n\nhttps://chiangraitoday.org/?from=alert"


def card(kind, v, at, B):
    """LINE Flex card (15 Dec 2026): the air card's US AQI share picture on top, the alert in both languages, and an Open button.
    LINE counts messages per follower reached, not per message object, so this costs the same as plain text."""
    p = parts(kind, v, at, B)
    url = f"https://chiangraitoday.org/s/air/?v={at:%y%m%d%H}"
    t = lambda x, **k: {"type": "text", "text": x, "wrap": True, **k}
    body = [{"type": "box", "layout": "vertical", "height": "6px", "backgroundColor": UCOL[uql(v)], "cornerRadius": "3px", "contents": [{"type": "filler"}]},
            t(f"{p['dot_en']} {p['he']}", weight="bold", size="lg", margin="md", color="#10202F"),
            t(p["en"], size="sm", color="#5A6978"),
            t(p["en_adv"], size="md", margin="sm", color="#10202F"),
            {"type": "separator", "margin": "lg"},
            t(f"{p['dot_th']} {p['ht']}", weight="bold", size="md", margin="lg", color="#10202F"),
            t(p["th"], size="sm", color="#5A6978"),
            t(p["th_adv"], size="md", margin="sm", color="#10202F")]
    bubble = {"type": "bubble",
              "hero": {"type": "image", "url": f"https://chiangraitoday.org/s/air/og-us.png?v={at:%y%m%d%H}", "size": "full", "aspectRatio": "1200:630",
                       "aspectMode": "cover", "action": {"type": "uri", "uri": url}},
              "body": {"type": "box", "layout": "vertical", "spacing": "xs", "contents": body},
              "footer": {"type": "box", "layout": "vertical", "contents": [{"type": "button", "style": "primary", "color": "#234E7D", "height": "sm",
                         "action": {"type": "uri", "label": "Open · เปิดดู", "uri": url}}]}}
    return {"type": "flex", "altText": f"{p['he']} · {p['en']}", "contents": bubble}


def again(f, wait=15, only=(429,)):
    """Calls f; when the service answers with one of these codes, waits and tries once more. 429 = refused, too busy, so nothing went out. Never after a timeout.
    A 5xx can come after the message is already out: it is tried again only on LINE, whose retry key stops a second copy (Fable, 25 Dec 2026)."""
    try: return f()
    except urllib.error.HTTPError as e:
        if e.code not in only: raise
        print("alert: busy, one more try", e.code)
        import time; time.sleep(wait)
        return f()


def send(text, token, flex=None):
    """Broadcast to LINE. Sends the card when given; if LINE rejects the card (HTTP 400), sends the plain text instead."""
    def post(msgs):
        import uuid
        body, key, tries = json.dumps({"messages": msgs}).encode(), str(uuid.uuid4()), []
        def once():
            tries.append(1)
            req = urllib.request.Request("https://api.line.me/v2/bot/message/broadcast", data=body, method="POST",
                                         headers={"Content-Type": "application/json", "Authorization": "Bearer " + token, "X-Line-Retry-Key": key})
            try:
                with urllib.request.urlopen(req, timeout=20) as r: return r.status
            except urllib.error.HTTPError as e:
                if e.code == 409 and len(tries) > 1: return 200      # the first try did go out; LINE did not send it twice
                raise
        return again(once, only=(429, 500, 502, 503, 504))
    if flex:
        try:
            return post([flex])
        except urllib.error.HTTPError as e:
            if e.code != 400: raise
            print("alert: LINE refused the card, sending text instead")
    return post([{"type": "text", "text": text}])


TG_CHAT = "@chiangraitoday"   # public Telegram channel; the bot posts as an admin. No subscriber list is kept anywhere.
LINE_CAP_RED_ONLY = True       # when this month's LINE messages would run out, only a rise to red still goes to LINE
LINE_RED_ONLY_FROM = "2027-02-01"   # from this day, on the free plan only, LINE gets only rises to red (US AQI 151+, PM2.5 55.5+); Telegram keeps every alert (the owner, 22 Dec 2026)


def line_free():
    """True while the LINE account is on the free plan (300 a month), from ../data/line_stats.json. Unknown counts as free."""
    try:
        q = json.load(open(os.path.join(HERE, "..", "data", "line_stats.json")))
        return not (q.get("type") == "limited" and (q.get("limit") or 0) > 300)
    except Exception:
        return True
RED_RESERVE = 4                # LINE free plan: 300 messages a month, counted per follower reached (22 Dec 2026). Other alerts stop while
                               # fewer than (1 + RED_RESERVE) broadcasts are left, so about four rises to red still reach LINE.


def tg_token(raw):
    """The bot token out of whatever was pasted into the secret (quotes, spaces, a "bot" prefix or a whole URL around it).
    If none is found, print only its shape, never the characters, because the run log is public."""
    import unicodedata
    if not raw: return ""
    raw = "".join(c for c in unicodedata.normalize("NFKC", raw) if unicodedata.category(c)[0] not in "CZ")   # drops spaces, line breaks and invisible characters
    m = re.search(r"\d{6,12}:[A-Za-z0-9_-]{30,}", raw)
    if m: return m.group(0)
    odd = sorted({unicodedata.name(c, hex(ord(c))) for c in raw if not (c.isascii() and (c.isalnum() or c in ":_-"))})
    print(f"alert: Telegram token not recognised: {len(raw)} characters, colon at {raw.find(':')}, other characters: {', '.join(odd) or 'none'}")
    return ""


def send_tg(text, token, kind=None, v=None, at=None):
    """Post to the channel. With the alert details it posts the air card's picture with a short caption and an Open button,
    like the LINE card; if Telegram refuses that (HTTP 400), it posts the plain text instead."""
    def post(method, payload):
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    if kind and v is not None and at is not None:
        p = parts(kind, v, at, strings())
        url = f"https://chiangraitoday.org/s/air/?v={at:%y%m%d%H}"
        cap = (f"<b>{p['dot_en']} {p['he']}</b>\n{p['en']}\n{p['en_adv']}\n\n"
               f"<b>{p['dot_th']} {p['ht']}</b>\n{p['th']}\n{p['th_adv']}")
        try:
            return post("sendPhoto", {"chat_id": TG_CHAT, "photo": f"https://chiangraitoday.org/s/air/og-us.png?v={at:%y%m%d%H}", "caption": cap,
                                      "parse_mode": "HTML", "reply_markup": {"inline_keyboard": [[{"text": "Open · เปิดดู", "url": url}]]}})
        except urllib.error.HTTPError as e:
            if e.code != 400: raise
            print("alert: Telegram refused the picture post, sending text instead")
    return again(lambda: post("sendMessage", {"chat_id": TG_CHAT, "text": text, "link_preview_options": {"is_disabled": True}}))   # no preview (22 Dec 2026)


def line_room(token):
    """(messages left this month, followers) for the LINE account, or (None, None) if LINE does not say."""
    try:
        def get(path):
            q = urllib.request.Request("https://api.line.me" + path, headers={"Authorization": "Bearer " + token})
            with urllib.request.urlopen(q, timeout=20) as r: return json.load(r)
        quota, used = get("/v2/bot/message/quota"), get("/v2/bot/message/quota/consumption")
        if quota.get("type") != "limited": return None, None
        left = quota["value"] - used["totalUsage"]
        try:
            f = json.load(open(os.path.join(HERE, "..", "data", "line_stats.json")))["followers"]["followers"]
        except Exception:
            f = None
        return left, f
    except Exception:
        return None, None


def settled(v, prev, last):
    """Two readings in a row agree that the air left level `last`? Up: both above it. Down: both under it, and 20% under its line."""
    if prev is None: return False
    a, b = abl(v), abl(prev)
    if a > last: return b > last
    return b < last and max(v, prev) <= DOWN * FLOOR[last]


def decide(v, at, now, st, prev=None):
    """Returns (kind or None, new state or None). Pure, so it can be tested. Fires on the alert level (abl), 21 Dec 2026.
    prev = the reading one hour before v; without it nothing changes (24 Dec 2026)."""
    l, a = lvl(v), abl(v)
    if now - at > FRESH or at - now > timedelta(hours=1):
        return None, None
    if not st:
        return "on", {"band": l, "ab": a, "sent": now.isoformat()}
    added = "ab" not in st
    if added:                                            # first run on the new rule: start from Thailand's level, quietly
        st = {**st, "ab": abl_of_band(st)}
    last, sent = st["ab"], datetime.fromisoformat(st["sent"])
    if st.get("silent"):                                 # readings are back: say so, with the level now
        if a < 2 and (now.hour >= QUIET[0] or now.hour < QUIET[1]): return None, None      # red is told at night too
        return "back", {"band": l, "ab": a, "sent": now.isoformat()}
    if a == last:
        return None, ({**st, "band": l} if (l != st["band"] or added) else None)
    if not settled(v, prev, last): return None, None
    urgent = a >= 2 and a > last
    quiet = now.hour >= QUIET[0] or now.hour < QUIET[1]
    if not urgent and (quiet or now - sent < COOL):
        return None, None
    return ("up" if a > last else "down"), {"band": l, "ab": a, "sent": now.isoformat()}


def abl_of_band(st):
    """Alert level to start from when the state only has Thailand's level: 3 and 4 map to orange and over 75, the rest to 0."""
    return {3: 1, 4: 3}.get(st.get("band"), 0)


def gone_silent(at, now, st):
    """True when followers should be told once that alerts are on hold: no new reading for SILENT, in the daytime."""
    return bool(st) and not st.get("silent") and now - at > SILENT and QUIET[1] <= now.hour < QUIET[0]


def held_reason(v, at, now, st, prev=None):
    """Why a change worth a message was not sent this run, or None."""
    if not st: return None
    a, last = abl(v), st.get("ab", abl_of_band(st))
    if a == last: return None
    if now - at > FRESH or at - now > timedelta(hours=1): return "stale"
    if not settled(v, prev, last): return "one reading"
    if now.hour >= QUIET[0] or now.hour < QUIET[1]: return "quiet"
    return "cooldown"


def log(entry):
    try:
        with open(LOG, "a") as f: f.write(json.dumps(entry, separators=(",", ":")) + "\n")
    except Exception as e:
        print("alert: log not written,", type(e).__name__)


def tell_silent(at, now, st, token, tg, dry):
    """Sends the "on hold" message once and marks the state. A failed send is tried again next run."""
    text = silent_message(at)
    if dry: print(text); return
    ch = {}
    if tg:
        try: send_tg(text, tg); ch["tg"] = "sent"
        except Exception as e: print("alert: Telegram send failed:", type(e).__name__, getattr(e, "code", "")); ch["tg"] = "failed"
    if token:
        left, fol = line_room(token)
        if left is not None and left < max(1, fol or 1) * (1 + RED_RESERVE): ch["line"] = "held: quota"
        else:
            try: send(text, token); ch["line"] = "sent"
            except Exception as e: print("alert: LINE send failed:", type(e).__name__, getattr(e, "code", "")); ch["line"] = "failed"
    if "sent" not in ch.values(): return
    try:
        from push_send import send as push
        r = push("air", *silent_parts(at))
        if r != "off": ch["push"] = r
    except Exception as e: print("alert: push skipped,", type(e).__name__)
    log({"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": "hold", "at": at.strftime("%Y-%m-%dT%H:%M"), "to": st["band"], "from": st["band"], "status": "sent", "ch": ch})
    json.dump({**st, "silent": now.isoformat(timespec="minutes")}, open(STATE, "w"))


def main():
    token, tg, dry = os.environ.get("LINE_TOKEN", "").strip(), tg_token(os.environ.get("TELEGRAM_TOKEN", "")), os.environ.get("ALERT_DRY") == "1"   # a pasted secret can carry a space or line break
    if not dry and not token and not tg:
        print("alert: no LINE or Telegram secrets, nothing sent")
        return
    page = os.path.join(HERE, "index.html")
    live = reading_live()
    r = live or (reading(page) if os.path.exists(page) else None)
    now = datetime.fromisoformat(os.environ["ALERT_NOW"]) if os.environ.get("ALERT_NOW") else datetime.now(BKK)
    st = json.load(open(STATE)) if os.path.exists(STATE) else None
    seen = r[1] if r else last_seen()
    # One failed read is not a silent station (25 Dec 2026): the saved hours can be hours behind. "On hold" needs the reads to fail for an hour.
    if st and not dry:
        if not live and not st.get("nofetch"): st = {**st, "nofetch": now.isoformat(timespec="minutes")}; json.dump(st, open(STATE, "w"))
        elif live and st.get("nofetch"): st = {k: x for k, x in st.items() if k != "nofetch"}; json.dump(st, open(STATE, "w"))
    sure = bool(live) or bool(st and st.get("nofetch") and now - datetime.fromisoformat(st["nofetch"]) >= timedelta(hours=1))
    if seen and sure and gone_silent(seen, now, st):
        print(f"alert: no new reading since {seen:%d %b %H:%M}, telling followers"); tell_silent(seen, now, st, token, tg, dry)
        return
    if not r:
        print("alert: no measured reading in the page")
        return
    v, at, prev = r
    kind, new = decide(v, at, now, st, prev)
    print(f"alert: PM2.5 {v} (US AQI {us_aqi(v)}) at {at:%H:%M}, alert level {abl(v)}, last {st.get('ab', abl_of_band(st)) if st else '-'}: {kind or 'no message'}")
    # Telegram joined on 15 Dec 2026 while LINE was already running: post the current level to the channel once, so it is not empty.
    if tg and st and not st.get("tg_on") and not kind and not dry:
        try:
            send_tg(message("on", v, at, strings()), tg)   # text only (22 Dec 2026)
            print("alert: Telegram channel started")
            log({"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": "on", "pm": round(v), "aqi": us_aqi(v), "at": at.strftime("%Y-%m-%dT%H:%M"),
                 "to": lvl(v), "from": None, "status": "sent", "ch": {"tg": "sent"}})
            st = {**st, "tg_on": 1}
            json.dump(st, open(STATE, "w"))
        except Exception as e:
            print("alert: Telegram start failed:", type(e).__name__, getattr(e, "code", ""))
    if kind:
        text = message(kind, v, at, strings())
        if dry:
            print(text)
            return
        base = {"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": kind, "pm": round(v), "aqi": us_aqi(v), "at": at.strftime("%Y-%m-%dT%H:%M"),
                "to": lvl(v), "from": st["band"] if st else None}
        ch = {}
        if tg:
            try:
                print("alert: Telegram answered", send_tg(text, tg)); ch["tg"] = "sent"   # text only (22 Dec 2026): alert.py runs before the rebuild, so the picture could be older than the reading
            except Exception as e:
                print("alert: Telegram send failed:", type(e).__name__, getattr(e, "code", "")); ch["tg"] = "failed"
        if token:
            left, fol = line_room(token)
            red = (LINE_CAP_RED_ONLY and abl(v) >= 2 and kind == "up") or kind == "back"      # whoever was told "on hold" is told "back"
            if not red and now.strftime("%Y-%m-%d") >= LINE_RED_ONLY_FROM and line_free():
                print("alert: LINE held, red alerts only from " + LINE_RED_ONLY_FROM); ch["line"] = "held: red only"
            elif left is not None and left < max(1, fol or 1) * (1 if red else 1 + RED_RESERVE):
                print(f"alert: LINE held, {left} messages left this month for {fol} followers"); ch["line"] = "held: quota"
            else:
                try:
                    print("alert: LINE answered", send(text, token)); ch["line"] = "sent"   # text only, as Telegram
                except Exception as e:
                    print("alert: LINE send failed:", type(e).__name__, getattr(e, "code", "")); ch["line"] = "failed"
        if "sent" not in ch.values():
            key = f"{abl(v)}:failed"
            if st and st.get("held") != key:      # a failing send retries every run; log it once
                log({**base, "status": "failed", "detail": ", ".join(f"{k} {x}" for k, x in ch.items()), "ch": ch})
                json.dump({**st, "held": key}, open(STATE, "w"))
            return
        try:                                          # phone notifications (24 Dec 2026): same alert, same words; after LINE and Telegram, so it can never hold them up
            from push_send import send as push
            p = parts(kind, v, at, strings())
            bth, uband = strings()                                      # short title for a lock screen: the number; band, hour and advice below it
            r = push("air", (f"{p['dot_en']} {p['he']}: US AQI {us_aqi(v)}", f"{uband[uql(v)]} at {at:%H:%M}. {p['en_adv']}"),
                     (f"{p['dot_th']} {p['ht']}: PM2.5 {round(v)}", f"{bth[lvl(v)]} เวลา {at:%H:%M} น.\n{p['th_adv']}"))
            if r != "off": ch["push"] = r
        except Exception as e: print("alert: push skipped,", type(e).__name__)
        log({**base, "status": "sent", "ch": ch})
        if ch.get("tg") == "sent" and new: new["tg_on"] = 1
    elif st and not dry:
        why = held_reason(v, at, now, st, prev)
        key = f"{abl(v)}:{why}" if why else None
        if why and st.get("held") != key:          # log a hold once, not every 10 minutes
            log({"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": "up" if abl(v) > st.get("ab", abl_of_band(st)) else "down",
                 "pm": round(v), "aqi": us_aqi(v), "at": at.strftime("%Y-%m-%dT%H:%M"), "to": lvl(v), "from": st["band"], "status": "held", "detail": why})
            json.dump({**st, "held": key}, open(STATE, "w"))
    if new and not dry:
        if not kind and st and new.get("band") != st.get("band"):   # blue and green swap: no message, but keep it in the history
            log({"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": "silent", "pm": round(v), "aqi": us_aqi(v), "at": at.strftime("%Y-%m-%dT%H:%M"),
                 "to": lvl(v), "from": st["band"], "status": "silent"})
        if st and st.get("tg_on"): new["tg_on"] = 1
        json.dump(new, open(STATE, "w"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("alert: skipped,", type(e).__name__, e)
    sys.exit(0)
