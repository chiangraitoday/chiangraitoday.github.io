# Sends a LINE message when the air measured at the city station changes level in a way that matters.
# Runs in the workflow's gate job, about every 10 minutes, apart from the hourly build. It fetches the station's
# hourly readings itself (Air4Thai history feed, like obs_fetch.py) and falls back to the built page (index.html).
# The last alert state is ../data/alert.json.
# Needs the repo secret LINE_TOKEN (channel access token). Without it, it does nothing.
# Sends by broadcast: everyone who has added the account as a LINE friend gets it. Each follower counts
# against the monthly quota (free plan: 300), so check the follower count before sharing the QR code widely.
# Never fails the build: every problem is printed and the script exits 0.
#
# Rule:
#   - Only a fresh measured reading counts (under 3 hours old). Never the forecast.
#   - Levels: 0 very good, 1 good, 2 moderate, 3 starting to affect health, 4 affects health (the page's own scale).
#   - A change of level is worth a message when either side is moderate or worse (0 <-> 1 stays silent).
#   - At most one message every 3 hours, and none from 23:00 to 06:00 Bangkok time,
#     except a rise to level 4, which always goes out. A change held back is looked at again next run.
#   - The first run with secrets sends one "alerts are on" message with the current reading.
# ALERT_DRY=1 prints the message instead of sending it, and does not save the state.
import json, os, re, sys, urllib.request, urllib.error
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

BKK = ZoneInfo("Asia/Bangkok")
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "..", "data", "alert.json")
LOG = os.path.join(HERE, "..", "data", "alerts_log.jsonl")   # running history for the desk: one line per send, failure or first hold
COOL = timedelta(hours=3)
QUIET = (23, 6)


def lvl(v):
    return 0 if v <= 15 else 1 if v <= 25 else 2 if v <= 37.5 else 3 if v <= 75 else 4


# US AQI from PM2.5 (EPA breakpoints, 2024 revision), shown beside the PM2.5 figure (20 Dec 2026). The alert still fires on Thailand's scale (lvl above).
AQB = [(0, 9, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150), (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500)]


def us_aqi(v):
    c = int(v * 10) / 10
    if c > 325.4:
        return 500
    lo, hi, a, b = next(r for r in AQB if c <= r[1])
    return int((b - a) / (hi - lo) * (c - lo) + a + 0.5)   # half up, as the page does


def strings():
    # The page's own words, so the message never drifts from the page. First match English, second Thai.
    t = open(os.path.join(HERE, "tpl.html"), encoding="utf-8").read()
    band = [json.loads(m) for m in re.findall(r'\bband:(\[[^\]]*\])', t)]
    verd = [json.loads(m) for m in re.findall(r'\bverdict:(\[[^\]]*\])', t)]
    assert len(band) >= 2 and len(verd) >= 2 and all(len(x) == 5 for x in band[:2] + verd[:2])
    adv_en = [v.split(". ", 1)[1] if ". " in v else "" for v in verd[0]]
    adv_th = [v.split(" ", 1)[1] if " " in v else "" for v in verd[1]]
    return band[0], band[1], adv_en, adv_th


def reading_live():
    """Latest hourly PM2.5 for the city station (57t), straight from Air4Thai. None if it fails."""
    import ssl
    try:
        ctx = ssl.create_default_context()
        ctx.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN
        ctx.load_verify_locations(os.path.join(HERE, "le-chain.pem"))
        today = datetime.now(BKK).date()
        u = ("https://air4thai.pcd.go.th/webV2/history/api/data.php?stationID=57t&param=PM25&type=hr"
             f"&stime=00&etime=23&sdate={today - timedelta(days=1)}&edate={today}")
        req = urllib.request.Request(u, headers={"User-Agent": "ChiangRaiToday community page"})
        rows = json.load(urllib.request.urlopen(req, timeout=30, context=ctx))["stations"][0]["data"]
        good = [r for r in rows if r.get("PM25") is not None and 0 <= r["PM25"] < 1000]
        if not good:
            return None
        r = max(good, key=lambda r: r["DATETIMEDATA"])
        at = datetime.fromisoformat(r["DATETIMEDATA"][:16].replace(" ", "T")).replace(tzinfo=BKK)
        return float(r["PM25"]), at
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
    v = aq["pm"][aq["time"].index(t)]
    if v is None:
        return None
    at = datetime.fromisoformat(t).replace(tzinfo=BKK)
    return v, at


def message(kind, v, at, B):
    # Short on purpose (15 Dec): one headline and one line of advice per language, then a link to the air card.
    ben, bth, aen, ath = B
    l, hm = lvl(v), at.strftime("%H:%M")
    n = f"{round(v)} (US AQI {us_aqi(v)})"
    dot = "🔵🟢🟡🟠🔴"[l]   # the page's colours: blue, green, yellow, orange, red
    if kind == "on":
        en, th = "Air alerts are on", "เปิดการแจ้งเตือนฝุ่นแล้ว"
    elif kind == "up":
        en, th = "Air got worse", "ฝุ่นแย่ลง"
    else:
        en, th = "Air got better", "ฝุ่นดีขึ้น"
    en = f"{dot} {en} · PM2.5 {n} at {hm}\n{aen[l]}"
    th = f"{th} · PM2.5 {n} เวลา {hm} น.\n{ath[l]}"
    return f"{en}\n\n{th}\n\nhttps://chiangraitoday.org/s/air/?v={at:%y%m%d%H}"   # a new link each hour, so LINE and Telegram fetch a fresh preview picture


def card(kind, v, at, B):
    """LINE Flex card (15 Dec 2026): the air card's share picture on top, the alert in both languages, and an Open button.
    LINE counts messages per follower reached, not per message object, so this costs the same as plain text."""
    ben, bth, aen, ath = B
    l, hm, n = lvl(v), at.strftime("%H:%M"), f"{round(v)} (US AQI {us_aqi(v)})"
    head = {"on": ("Air alerts are on", "เปิดการแจ้งเตือนฝุ่นแล้ว"), "up": ("Air got worse", "ฝุ่นแย่ลง")}.get(kind, ("Air got better", "ฝุ่นดีขึ้น"))
    col = ["#3BA7E0", "#45A862", "#F0C030", "#EE8A2B", "#E5574B"][l]
    url = f"https://chiangraitoday.org/s/air/?v={at:%y%m%d%H}"
    t = lambda x, **k: {"type": "text", "text": x, "wrap": True, **k}
    body = [{"type": "box", "layout": "vertical", "height": "6px", "backgroundColor": col, "cornerRadius": "3px", "contents": [{"type": "filler"}]},
            t(f"{'🔵🟢🟡🟠🔴'[l]} {head[0]}", weight="bold", size="lg", margin="md", color="#10202F"),
            t(f"PM2.5 {n} at {hm} · {ben[l]}", size="sm", color="#5A6978"),
            t(aen[l], size="md", margin="sm", color="#10202F"),
            {"type": "separator", "margin": "lg"},
            t(f"{head[1]} · PM2.5 {n} เวลา {hm} น.", weight="bold", size="md", margin="lg", color="#10202F"),
            t(ath[l], size="md", margin="sm", color="#10202F")]
    bubble = {"type": "bubble",
              "hero": {"type": "image", "url": f"https://chiangraitoday.org/s/air/og-en.png?v={at:%y%m%d%H}", "size": "full", "aspectRatio": "1200:630",
                       "aspectMode": "cover", "action": {"type": "uri", "uri": url}},
              "body": {"type": "box", "layout": "vertical", "spacing": "xs", "contents": body},
              "footer": {"type": "box", "layout": "vertical", "contents": [{"type": "button", "style": "primary", "color": "#234E7D", "height": "sm",
                         "action": {"type": "uri", "label": "Open · เปิดดู", "uri": url}}]}}
    return {"type": "flex", "altText": f"{head[0]} · PM2.5 {n} at {hm}", "contents": bubble}


def send(text, token, flex=None):
    """Broadcast to LINE. Sends the card when given; if LINE rejects the card (HTTP 400), sends the plain text instead."""
    def post(msgs):
        body = json.dumps({"messages": msgs}).encode()
        req = urllib.request.Request("https://api.line.me/v2/bot/message/broadcast", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    if flex:
        try:
            return post([flex])
        except urllib.error.HTTPError as e:
            if e.code != 400: raise
            print("alert: LINE refused the card, sending text instead")
    return post([{"type": "text", "text": text}])


TG_CHAT = "@chiangraitoday"   # public Telegram channel; the bot posts as an admin. No subscriber list is kept anywhere.
LINE_CAP_RED_ONLY = True       # when this month's LINE messages would run out, only a rise to red still goes to LINE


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
        ben, bth, aen, ath = strings()
        l, hm, n = lvl(v), at.strftime("%H:%M"), f"{round(v)} (US AQI {us_aqi(v)})"
        head = {"on": ("Air alerts are on", "เปิดการแจ้งเตือนฝุ่นแล้ว"), "up": ("Air got worse", "ฝุ่นแย่ลง")}.get(kind, ("Air got better", "ฝุ่นดีขึ้น"))
        url = f"https://chiangraitoday.org/s/air/?v={at:%y%m%d%H}"
        cap = (f"<b>{'🔵🟢🟡🟠🔴'[l]} {head[0]}</b>\nPM2.5 {n} at {hm} · {ben[l]}\n{aen[l]}\n\n"
               f"<b>{head[1]} · PM2.5 {n} เวลา {hm} น.</b>\n{ath[l]}")
        try:
            return post("sendPhoto", {"chat_id": TG_CHAT, "photo": f"https://chiangraitoday.org/s/air/og-en.png?v={at:%y%m%d%H}", "caption": cap,
                                      "parse_mode": "HTML", "reply_markup": {"inline_keyboard": [[{"text": "Open · เปิดดู", "url": url}]]}})
        except urllib.error.HTTPError as e:
            if e.code != 400: raise
            print("alert: Telegram refused the picture post, sending text instead")
    return post("sendMessage", {"chat_id": TG_CHAT, "text": text})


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


def decide(v, at, now, st):
    """Returns (kind or None, new state or None). Pure, so it can be tested."""
    l = lvl(v)
    if now - at > timedelta(hours=3) or at - now > timedelta(hours=1):
        return None, None
    if not st:
        return "on", {"band": l, "sent": now.isoformat()}
    last, sent = st["band"], datetime.fromisoformat(st["sent"])
    if l == last:
        return None, None
    if l <= 1 and last <= 1:
        return None, {"band": l, "sent": st["sent"]}
    urgent = l == 4 and l > last
    quiet = now.hour >= QUIET[0] or now.hour < QUIET[1]
    if not urgent and (quiet or now - sent < COOL):
        return None, None
    return ("up" if l > last else "down"), {"band": l, "sent": now.isoformat()}


def held_reason(v, at, now, st):
    """Why a change worth a message was not sent this run, or None."""
    if not st: return None
    l, last = lvl(v), st["band"]
    if l == last or (l <= 1 and last <= 1): return None
    if now - at > timedelta(hours=3) or at - now > timedelta(hours=1): return "stale"
    if now.hour >= QUIET[0] or now.hour < QUIET[1]: return "quiet"
    return "cooldown"


def log(entry):
    try:
        with open(LOG, "a") as f: f.write(json.dumps(entry, separators=(",", ":")) + "\n")
    except Exception as e:
        print("alert: log not written,", type(e).__name__)


def main():
    token, tg, dry = os.environ.get("LINE_TOKEN", "").strip(), tg_token(os.environ.get("TELEGRAM_TOKEN", "")), os.environ.get("ALERT_DRY") == "1"   # a pasted secret can carry a space or line break
    if not dry and not token and not tg:
        print("alert: no LINE or Telegram secrets, nothing sent")
        return
    page = os.path.join(HERE, "index.html")
    r = reading_live() or (reading(page) if os.path.exists(page) else None)
    if not r:
        print("alert: no measured reading in the page")
        return
    v, at = r
    now = datetime.fromisoformat(os.environ["ALERT_NOW"]) if os.environ.get("ALERT_NOW") else datetime.now(BKK)
    st = json.load(open(STATE)) if os.path.exists(STATE) else None
    kind, new = decide(v, at, now, st)
    print(f"alert: PM2.5 {v} at {at:%H:%M}, level {lvl(v)}, last level {st['band'] if st else '-'}: {kind or 'no message'}")
    # Telegram joined on 15 Dec 2026 while LINE was already running: post the current level to the channel once, so it is not empty.
    if tg and st and not st.get("tg_on") and not kind and not dry:
        try:
            send_tg(message("on", v, at, strings()), tg, "on", v, at)
            print("alert: Telegram channel started")
            log({"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": "on", "pm": round(v), "at": at.strftime("%Y-%m-%dT%H:%M"),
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
        base = {"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": kind, "pm": round(v), "at": at.strftime("%Y-%m-%dT%H:%M"),
                "to": lvl(v), "from": st["band"] if st else None}
        ch = {}
        if tg:
            try:
                print("alert: Telegram answered", send_tg(text, tg, kind, v, at)); ch["tg"] = "sent"
            except Exception as e:
                print("alert: Telegram send failed:", type(e).__name__, getattr(e, "code", "")); ch["tg"] = "failed"
        if token:
            left, fol = line_room(token)
            if left is not None and left < max(1, fol or 1) and not (LINE_CAP_RED_ONLY and lvl(v) == 4 and kind == "up"):
                print(f"alert: LINE held, {left} messages left this month for {fol} followers"); ch["line"] = "held: quota"
            else:
                try:
                    print("alert: LINE answered", send(text, token, card(kind, v, at, strings()))); ch["line"] = "sent"
                except Exception as e:
                    print("alert: LINE send failed:", type(e).__name__, getattr(e, "code", "")); ch["line"] = "failed"
        if "sent" not in ch.values():
            key = f"{lvl(v)}:failed"
            if st and st.get("held") != key:      # a failing send retries every run; log it once
                log({**base, "status": "failed", "detail": ", ".join(f"{k} {x}" for k, x in ch.items()), "ch": ch})
                json.dump({**st, "held": key}, open(STATE, "w"))
            return
        log({**base, "status": "sent", "ch": ch})
        if ch.get("tg") == "sent" and new: new["tg_on"] = 1
    elif st and not dry:
        why = held_reason(v, at, now, st)
        key = f"{lvl(v)}:{why}" if why else None
        if why and st.get("held") != key:          # log a hold once, not every 10 minutes
            log({"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": "up" if lvl(v) > st["band"] else "down",
                 "pm": round(v), "at": at.strftime("%Y-%m-%dT%H:%M"), "to": lvl(v), "from": st["band"], "status": "held", "detail": why})
            json.dump({**st, "held": key}, open(STATE, "w"))
    if new and not dry:
        if not kind and st and new.get("band") != st.get("band"):   # blue and green swap: no message, but keep it in the history
            log({"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": "silent", "pm": round(v), "at": at.strftime("%Y-%m-%dT%H:%M"),
                 "to": lvl(v), "from": st["band"], "status": "silent"})
        if st and st.get("tg_on"): new["tg_on"] = 1
        json.dump(new, open(STATE, "w"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("alert: skipped,", type(e).__name__, e)
    sys.exit(0)
