# Records the warning bars at the top of the page (15 Dec 2026), so the desk can show when each appeared and cleared.
# Runs in the refresh job after the page is built. It applies the page's own rules to the data in the page it just built
# (build/index.html), at the build time:
#   river  orange: a gauge over 70% full; red: over its bank (over 100%)
#   air    orange: measured PM2.5 over 55.4; red: over 75 (24 Dec 2026) (city station, reading under 3 hours old; never the forecast)
#   quake  orange: may have been felt; red: likely felt (within the last 24 hours, same rule as the page)
# The page itself is not changed. State: ../data/bars.json (what is showing now). History: ../data/bars_log.jsonl,
# one line when a bar appears, changes level or clears. Both written only by this job. Never fails the build.
import json, os, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BKK = ZoneInfo("Asia/Bangkok")
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "..", "data", "bars.json")
LOG = os.path.join(HERE, "..", "data", "bars_log.jsonl")
DIRS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]


def felt(m, k):
    return 2 if k <= 10 ** (.4 * m - .05) else 1 if m >= 2.5 and k <= min(350, 10 ** (.4 * m + .3)) else 0


def bars(D, now):
    """{key: {rule, lv, what, value}} for every bar the page shows at this time. Pure, so it can be tested."""
    out = {}
    for s in ((D.get("wl") or {}).get("st") or []):
        p = s.get("pct")
        if p is not None and p > 70:
            n = s.get("en") or ["river", ""]
            out[f"river:{s.get('id')}"] = {"rule": "bar-river", "lv": 2 if p > 100 else 1, "value": round(p),
                                           "what": f"{n[0]} at {n[1].split(',')[0]}, {round(p)}% full" + (" (over its bank)" if p > 100 else "")}
    aq = D.get("aq") or {}
    t = aq.get("obsUntil")
    if t and t in aq.get("time", []):
        v = aq["pm"][aq["time"].index(t)]
        age = now - datetime.fromisoformat(t).replace(tzinfo=BKK)
        if v is not None and v > 55.4 and timedelta(hours=-1) < age < timedelta(hours=3):
            out["air"] = {"rule": "bar-air", "lv": 2 if v > 75 else 1, "value": round(v), "what": f"measured PM2.5 {round(v)} at {t[11:16]}"}
    for e in ((D.get("eq") or {}).get("ev") or []):
        a = now - datetime.fromisoformat(e[0]).replace(tzinfo=BKK)
        l = felt(e[1], e[5])
        if l and timedelta(hours=-1) <= a <= timedelta(hours=24):
            out[f"quake:{e[0]}|{e[1]}"] = {"rule": "bar-quake", "lv": l, "value": e[1],
                                          "what": f"magnitude {e[1]:.1f}, {e[5]} km {DIRS[e[6]]} of the city, {e[0][11:16]}"}
    return out


def main():
    page = os.environ.get("BARS_PAGE") or os.path.join(HERE, "index.html")
    s = open(page, encoding="utf-8").read()
    D, _ = json.JSONDecoder().raw_decode(s[s.index("const D=") + 8:])
    now = datetime.fromisoformat(D["gen"]).astimezone(BKK) if D.get("gen") else datetime.now(BKK)
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    cur, lines = bars(D, now), []
    for k, b in cur.items():
        old = st.get(k)
        if not old:
            lines.append({**b, "kind": "bar-on", "key": k})
        elif old["lv"] != b["lv"]:
            lines.append({**b, "kind": "bar-up" if b["lv"] > old["lv"] else "bar-down", "key": k})
    for k, old in st.items():
        if k not in cur:
            lines.append({**old, "kind": "bar-off", "key": k, "since": old.get("since")})
    t = now.isoformat(timespec="minutes")
    if lines:
        with open(LOG, "a") as f:
            for x in lines: f.write(json.dumps({"t": t, **x}, separators=(",", ":"), ensure_ascii=False) + "\n")
    new = {k: {**b, "since": (st.get(k) or {}).get("since", t)} for k, b in cur.items()}
    if new != st:
        json.dump(new, open(STATE, "w"), ensure_ascii=False)
    print("bars:", ", ".join(f"{k} level {b['lv']}" for k, b in cur.items()) or "none showing", "|", len(lines), "change(s) logged")


if __name__ == "__main__":
    try:
        main()
    except Exception as x:
        print("bars: skipped,", type(x).__name__, x)
    sys.exit(0)
