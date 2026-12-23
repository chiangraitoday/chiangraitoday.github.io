# Posts to the Telegram channel and LINE when a quake was likely felt in Chiang Rai (15 Dec 2026).
# Runs in the refresh job right after the page is published, so the link and the quakes card picture are already current.
# The outside timer starts that build within minutes of a quake that could be felt, so this is the fast path.
# It reads the page it just built (build/index.html) and uses the page's own "felt" rule and words, so the message
# always matches the warning bar at the top of the page:
#   level 2 "Earthquake likely felt in Chiang Rai"   km <= 10^(0.4 M - 0.05)
#   level 1 "Some people in Chiang Rai may have felt an earthquake"   M >= 2.5 and km <= min(350, 10^(0.4 M + 0.3))
# Rules: only quakes under 3 hours old; any time of day (people woken by a quake want to know);
# after a message, aftershocks within 6 hours are sent only if bigger or more strongly felt.
# LINE: level 2 always goes; level 1 is held when this month's messages would run out.
# State and history: ../data/eq_alert.json, written only by this job (no clash with the gate job's files).
# The first run records quakes already on the page without sending. EQ_DRY=1 prints instead of sending.
import json, os, re, sys, urllib.request, urllib.error
from datetime import datetime, timedelta
from alert import BKK, TG_CHAT, tg_token, line_room

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "..", "data", "eq_alert.json")
DOT = {1: "🟠", 2: "🔴"}


def felt(m, k):
    return 2 if k <= 10 ** (.4 * m - .05) else 1 if m >= 2.5 and k <= min(350, 10 ** (.4 * m + .3)) else 0


def words():
    """The page's own quake headlines and directions: [English, Thai]."""
    t = open(os.path.join(HERE, "tpl.html"), encoding="utf-8").read()
    q = [json.loads(x) for x in re.findall(r'\balQ:(\[[^\]]*\])', t)]
    d = [json.loads(x) for x in re.findall(r'\bdirs:(\[[^\]]*\])', t)]
    assert len(q) >= 2 and len(d) >= 2 and len(q[0]) == 2 and len(d[0]) == 8
    return q[:2], d[:2]


def quakes(page):
    s = open(page, encoding="utf-8").read()
    D, _ = json.JSONDecoder().raw_decode(s[s.index("const D=") + 8:])
    return ((D.get("eq") or {}).get("ev")) or []


def key(e):
    return f"{e[0]}|{e[1]}|{e[2]}|{e[3]}"


def texts(e, l, Q, DIRS):
    m, k, hm = f"{e[1]:.1f}", e[5], e[0][11:16]
    return {"en": f"{DOT[l]} {Q[0][l - 1]}", "th": f"{DOT[l]} {Q[1][l - 1]}",
            "den": f"Magnitude {m} · {k} km {DIRS[0][e[6]]} of the city · {hm}",
            "dth": f"ขนาด {m} · ห่างจากตัวเมือง {k} กม. ทางทิศ{DIRS[1][e[6]]} · {hm} น."}


def plain(T, url):
    return f"{T['en']}\n{T['den']}\n\n{T['th']}\n{T['dth']}\n\n{url}"


def post_tg(T, url, pic, token):
    def post(method, payload):
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    cap = f"<b>{T['en']}</b>\n{T['den']}\n\n<b>{T['th']}</b>\n{T['dth']}"
    try:
        return post("sendPhoto", {"chat_id": TG_CHAT, "photo": pic, "caption": cap, "parse_mode": "HTML",
                                  "reply_markup": {"inline_keyboard": [[{"text": "Open · เปิดดู", "url": url}]]}})
    except urllib.error.HTTPError as e:
        if e.code != 400: raise
        print("eq: Telegram refused the picture post, sending text instead")
    return post("sendMessage", {"chat_id": TG_CHAT, "text": plain(T, url)})


def post_line(T, url, pic, token, l):
    t = lambda x, **k: {"type": "text", "text": x, "wrap": True, **k}
    col = {1: "#EE8A2B", 2: "#E5574B"}[l]
    body = [{"type": "box", "layout": "vertical", "height": "6px", "backgroundColor": col, "cornerRadius": "3px", "contents": [{"type": "filler"}]},
            t(T["en"], weight="bold", size="lg", margin="md", color="#10202F"), t(T["den"], size="sm", color="#5A6978"),
            {"type": "separator", "margin": "lg"},
            t(T["th"], weight="bold", size="md", margin="lg", color="#10202F"), t(T["dth"], size="sm", color="#5A6978")]
    flex = {"type": "flex", "altText": f"{T['en']} · {T['den']}", "contents": {"type": "bubble",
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
        print("eq: LINE refused the card, sending text instead")
    return post([{"type": "text", "text": plain(T, url)}])


def pick(evs, now, st):
    """The one quake worth a message now, as (event, level), or None. Pure, so it can be tested."""
    seen = set(st.get("seen", []))
    cand = []
    for e in evs:
        at = datetime.fromisoformat(e[0]).replace(tzinfo=BKK)
        if not (timedelta(hours=-1) <= now - at <= timedelta(hours=3)) or key(e) in seen: continue
        l = felt(e[1], e[5])
        if l: cand.append((l, e[1], e))
    if not cand: return None
    l, m, e = max(cand, key=lambda c: (c[0], c[1]))
    last = st.get("last")
    if last and now - datetime.fromisoformat(last["t"]) < timedelta(hours=6) and (l, m) <= (last["l"], last["m"]):
        return None                                   # an aftershock no bigger than what people were already told about
    return e, l


def main():
    line, tg, dry = os.environ.get("LINE_TOKEN", "").strip(), tg_token(os.environ.get("TELEGRAM_TOKEN", "")), os.environ.get("EQ_DRY") == "1"
    page = os.environ.get("EQ_PAGE") or os.path.join(HERE, "index.html")
    evs = quakes(page)
    now = datetime.fromisoformat(os.environ["ALERT_NOW"]) if os.environ.get("ALERT_NOW") else datetime.now(BKK)
    st = json.load(open(STATE)) if os.path.exists(STATE) else None
    recent = [key(e) for e in evs if felt(e[1], e[5]) and now - datetime.fromisoformat(e[0]).replace(tzinfo=BKK) <= timedelta(hours=48)]
    if st is None:
        if not dry: json.dump({"seen": recent, "last": None, "log": []}, open(STATE, "w"))
        print("eq: first run, recorded", len(recent), "recent felt quakes without sending"); return
    got = pick(evs, now, st)
    if not got:
        print("eq: nothing to send"); return
    e, l = got
    Q, DIRS = words(); T = texts(e, l, Q, DIRS)
    v = e[0].replace("-", "").replace("T", "").replace(":", "")[2:]
    url, pic = f"https://chiangraitoday.org/s/quakes/?v={v}", f"https://chiangraitoday.org/s/quakes/og-en.png?v={v}"
    if dry:
        print(plain(T, url)); return
    if not line and not tg:
        print("eq: no LINE or Telegram secrets, nothing sent"); return
    ch = {}
    if tg:
        try: print("eq: Telegram answered", post_tg(T, url, pic, tg)); ch["tg"] = "sent"
        except Exception as x: print("eq: Telegram send failed:", type(x).__name__, getattr(x, "code", "")); ch["tg"] = "failed"
    if line:
        left, fol = line_room(line)
        if l < 2 and left is not None and left < max(1, fol or 1):
            print(f"eq: LINE held, {left} messages left this month for {fol} followers"); ch["line"] = "held: quota"
        else:
            try: print("eq: LINE answered", post_line(T, url, pic, line, l)); ch["line"] = "sent"
            except Exception as x: print("eq: LINE send failed:", type(x).__name__, getattr(x, "code", "")); ch["line"] = "failed"
    ok = "sent" in ch.values()
    if ok:
        try:
            from push_send import send as push
            r = push("quake", (T["en"], T["den"]), (T["th"], T["dth"]), url, 1)
            if r != "off": ch["push"] = r
        except Exception as x: print("eq: push skipped,", type(x).__name__)
    entry = {"t": now.isoformat(timespec="minutes"), "rule": "eq-felt", "kind": f"level{l}", "quake": e[0], "m": e[1], "km": e[5],
             "status": "sent" if ok else "failed", "ch": ch}
    log = (st.get("log") or [])[-49:] + [entry]
    if ok:
        st = {"seen": sorted(set(st.get("seen", []) + [key(e)]) & set(recent) | {key(e)}), "last": {"t": now.isoformat(), "l": l, "m": e[1]}, "log": log}
    else:
        st = {**st, "log": log}                       # not marked seen: the next build tries again while the quake is under 3 hours old
    json.dump(st, open(STATE, "w"), ensure_ascii=False)


if __name__ == "__main__":
    try:
        main()
    except Exception as x:
        print("eq: skipped,", type(x).__name__, x)
    sys.exit(0)
