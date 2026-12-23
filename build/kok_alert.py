# Posts "New arsenic test results" to the Telegram channel and LINE when the Kok River card gets a new official round.
# Runs in the gate job after alert.py, about every 10 minutes. It reads the LIVE page, not the repo, so the message only goes out
# once the new round is actually on chiangraitoday.org (with its fresh share picture), not the moment river.json is pushed.
# State: ../data/kok_alert.json, the date of the last round announced. The first run only records the current round.
# Same rules as alert.py: never fails the build, never prints a secret, no messages 23:00 to 06:00 Bangkok time,
# LINE held when this month's messages would run out. KOK_DRY=1 prints the message and saves nothing.
import json, os, sys, urllib.request, urllib.error
from datetime import datetime
from zoneinfo import ZoneInfo
from alert import BKK, LOG, QUIET, TG_CHAT, tg_token, line_room, log

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "..", "data", "kok_alert.json")


def live_round():
    """(round, number of test points) from the live page's data, or None."""
    req = urllib.request.Request("https://chiangraitoday.org/", headers={"User-Agent": "ChiangRaiToday kok alert"})
    s = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    D, _ = json.JSONDecoder().raw_decode(s[s.index("const D=") + 8:])
    r = (D.get("river") or {}).get("round")
    if not r or not r.get("date") or not r.get("official"):
        return None
    return r, len(((D.get("riverPts") or {}).get("pts")) or []) or None


def texts(r, npts):
    # The count line only; the round's own approved text (river.json) carries dates, places and the city points.
    # npts is not used for "x of y": the page lists more points than the official round tests.
    n = int(r.get("n") or 0)
    en = (f"{n} point{'s' if n > 1 else ''} over the limit" if n else "All test points within the limit")
    th = (f"เกินค่ามาตรฐาน {n} จุด" if n else "ทุกจุดตรวจอยู่ในเกณฑ์มาตรฐาน")
    dot = "🟠" if n else "🟢"
    return {"head_en": "New arsenic test results · Kok River", "head_th": "ผลตรวจสารหนูรอบใหม่ · แม่น้ำกก",
            "line_en": f"{dot} {en}", "line_th": f"{dot} {th}",
            "body_en": r.get("text_en", ""), "body_th": r.get("text_th", "")}


def urls(r):
    v = r["date"].replace("-", "")[2:]
    return f"https://chiangraitoday.org/s/kok-water/?v={v}", f"https://chiangraitoday.org/s/kok-water/og-en.png?v={v}"


def plain(T, url):
    return f"🧪 {T['head_en']}\n{T['line_en']}\n\n🧪 {T['head_th']}\n{T['line_th']}\n\n{url}"


def post_tg(T, url, pic, token):
    def post(method, payload):
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    esc = lambda x: x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    cap = (f"<b>🧪 {esc(T['head_en'])}</b>\n{esc(T['line_en'])}\n{esc(T['body_en'])}\n\n"
           f"<b>🧪 {esc(T['head_th'])}</b>\n{esc(T['line_th'])}\n{esc(T['body_th'])}")[:1024]
    try:
        return post("sendPhoto", {"chat_id": TG_CHAT, "photo": pic, "caption": cap, "parse_mode": "HTML",
                                  "reply_markup": {"inline_keyboard": [[{"text": "Open · เปิดดู", "url": url}]]}})
    except urllib.error.HTTPError as e:
        if e.code != 400: raise
        print("kok: Telegram refused the picture post, sending text instead")
    return post("sendMessage", {"chat_id": TG_CHAT, "text": plain(T, url)})


def post_line(T, url, pic, token):
    t = lambda x, **k: {"type": "text", "text": x, "wrap": True, **k}
    body = [t(f"🧪 {T['head_en']}", weight="bold", size="lg", color="#10202F"), t(T["line_en"], size="sm", color="#5A6978"),
            t(T["body_en"], size="sm", margin="sm", color="#10202F"), {"type": "separator", "margin": "lg"},
            t(f"🧪 {T['head_th']}", weight="bold", size="md", margin="lg", color="#10202F"), t(T["line_th"], size="sm", color="#5A6978"),
            t(T["body_th"], size="sm", margin="sm", color="#10202F")]
    flex = {"type": "flex", "altText": f"{T['head_en']}: {T['line_en']}", "contents": {"type": "bubble",
            "hero": {"type": "image", "url": pic, "size": "full", "aspectRatio": "1200:630", "aspectMode": "cover", "action": {"type": "uri", "uri": url}},
            "body": {"type": "box", "layout": "vertical", "spacing": "xs", "contents": body},
            "footer": {"type": "box", "layout": "vertical", "contents": [{"type": "button", "style": "primary", "color": "#234E7D", "height": "sm",
                       "action": {"type": "uri", "label": "Open · เปิดดู", "uri": url}}]}}}
    def post(msgs):
        req = urllib.request.Request("https://api.line.me/v2/bot/message/broadcast", data=json.dumps({"messages": msgs}).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    try:
        return post([flex])
    except urllib.error.HTTPError as e:
        if e.code != 400: raise
        print("kok: LINE refused the card, sending text instead")
    return post([{"type": "text", "text": plain(T, url)}])


def main():
    line, tg, dry = os.environ.get("LINE_TOKEN", "").strip(), tg_token(os.environ.get("TELEGRAM_TOKEN", "")), os.environ.get("KOK_DRY") == "1"
    got = live_round()
    if not got:
        print("kok: no official round on the live page"); return
    r, npts = got
    st = json.load(open(STATE)) if os.path.exists(STATE) else None
    now = datetime.fromisoformat(os.environ["ALERT_NOW"]) if os.environ.get("ALERT_NOW") else datetime.now(BKK)
    if not st:
        if not dry: json.dump({"date": r["date"], "sent": None}, open(STATE, "w"))
        print("kok: first run, recorded the round of", r["date"]); return
    if r["date"] <= st["date"]:
        print("kok: no new round (", r["date"], ")"); return
    url, pic = urls(r); T = texts(r, npts)
    if dry:
        print(plain(T, url)); return
    if not line and not tg:
        print("kok: no LINE or Telegram secrets, nothing sent"); return
    if now.hour >= QUIET[0] or now.hour < QUIET[1]:
        print("kok: new round", r["date"], "held for the morning"); return
    ch = {}
    if tg:
        try: print("kok: Telegram answered", post_tg(T, url, pic, tg)); ch["tg"] = "sent"
        except Exception as e: print("kok: Telegram send failed:", type(e).__name__, getattr(e, "code", "")); ch["tg"] = "failed"
    if line:
        left, fol = line_room(line)
        if left is not None and left < max(1, fol or 1):
            print(f"kok: LINE held, {left} messages left this month for {fol} followers"); ch["line"] = "held: quota"
        else:
            try: print("kok: LINE answered", post_line(T, url, pic, line)); ch["line"] = "sent"
            except Exception as e: print("kok: LINE send failed:", type(e).__name__, getattr(e, "code", "")); ch["line"] = "failed"
    entry = {"t": now.isoformat(timespec="minutes"), "rule": "kok-arsenic", "kind": "new-round", "round": r["date"], "over": int(r.get("n") or 0), "ch": ch}
    if "sent" not in ch.values():
        if st.get("failed") != r["date"]:          # retried every run; logged once
            log({**entry, "status": "failed"}); json.dump({**st, "failed": r["date"]}, open(STATE, "w"))
        return
    try:
        from push_send import send as push
        r2 = push("kok", (T["head_en"], T["line_en"]), (T["head_th"], T["line_th"]), url, 24)
        if r2 != "off": ch["push"] = r2
    except Exception as e: print("kok: push skipped,", type(e).__name__)
    log({**entry, "status": "sent"})
    json.dump({"date": r["date"], "sent": now.isoformat(timespec="minutes")}, open(STATE, "w"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("kok: skipped,", type(e).__name__, e)
    sys.exit(0)
