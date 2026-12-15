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
import json, os, re, sys, urllib.request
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
    ben, bth, aen, ath = B
    l, hm = lvl(v), at.strftime("%H:%M")
    n = round(v)
    if kind == "on":
        en = f"Chiang Rai Today air alerts are on. Now: {ben[l].lower()} (PM2.5 {n}, city station, {hm})."
        th = f"เปิดการแจ้งเตือนคุณภาพอากาศแล้ว ตอนนี้: {bth[l]} (PM2.5 {n} สถานีในเมือง {hm} น.)"
    elif kind == "up":
        en = f"Air quality got worse: {ben[l].lower()} (PM2.5 {n}, city station, {hm}). {aen[l]}"
        th = f"คุณภาพอากาศแย่ลง: {bth[l]} (PM2.5 {n} สถานีในเมือง {hm} น.) {ath[l]}"
    else:
        en = f"Air quality got better: {ben[l].lower()} (PM2.5 {n}, city station, {hm}). {aen[l]}"
        th = f"คุณภาพอากาศดีขึ้น: {bth[l]} (PM2.5 {n} สถานีในเมือง {hm} น.) {ath[l]}"
    dot = "🔵🟢🟡🟠🔴"[l]   # the page's colours: blue, green, yellow, orange, red
    return f"{dot} {en}\n\n{th}\n\nchiangraitoday.org"


def send(text, token):
    body = json.dumps({"messages": [{"type": "text", "text": text}]}).encode()
    req = urllib.request.Request("https://api.line.me/v2/bot/message/broadcast", data=body, method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status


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
    token, dry = os.environ.get("LINE_TOKEN", ""), os.environ.get("ALERT_DRY") == "1"
    if not dry and not token:
        print("alert: no LINE secrets, nothing sent")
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
    if kind:
        text = message(kind, v, at, strings())
        if dry:
            print(text)
            return
        base = {"t": now.isoformat(timespec="minutes"), "rule": "line-air", "kind": kind, "pm": round(v), "at": at.strftime("%Y-%m-%dT%H:%M"),
                "to": lvl(v), "from": st["band"] if st else None}
        try:
            code = send(text, token)
            print("alert: LINE answered", code)
            log({**base, "status": "sent"})
        except Exception as e:
            print("alert: LINE send failed:", type(e).__name__, getattr(e, "code", ""))
            key = f"{lvl(v)}:failed"
            if st and st.get("held") != key:      # a failing send retries every run; log it once
                log({**base, "status": "failed", "detail": f"{type(e).__name__} {getattr(e, 'code', '')}".strip()})
                json.dump({**st, "held": key}, open(STATE, "w"))
            return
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
        json.dump(new, open(STATE, "w"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("alert: skipped,", type(e).__name__, e)
    sys.exit(0)
