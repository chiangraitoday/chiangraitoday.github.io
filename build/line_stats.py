"""LINE account numbers for the desk: this month's message limit and use, and followers. Writes ../data/line_stats.json.
Runs in the workflow's gate job after alert.py. Calls LINE only when the file is over 6 hours old or an alert was logged
since the last check, so the data folder is not committed every 10 minutes. Counts only, no user data. Needs LINE_TOKEN.
LINE's own numbers:
  limit, used   GET /v2/bot/message/quota and /quota/consumption: this month's limit and messages sent so far
                (a broadcast to 5 followers uses 5).
  followers     GET /v2/bot/insight/followers for yesterday, Japan time (LINE's dates are UTC+9). "followers" never goes
                down; "blocks" is who blocked the account; followers - blocks is roughly who a broadcast reaches.
A problem here never stops the build."""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "line_stats.json")
LOG = os.path.join(HERE, "..", "data", "alerts_log.jsonl")
EVERY = timedelta(hours=6)
BKK, JST = timezone(timedelta(hours=7)), timezone(timedelta(hours=9))


def get(path, token):
    req = urllib.request.Request("https://api.line.me" + path, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def main():
    token = os.environ.get("LINE_TOKEN", "")
    if not token:
        print("line: no token, nothing checked"); return
    now = datetime.now(BKK)
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    last = datetime.fromisoformat(old["checked"]) if old.get("checked") else None
    newest = None
    if os.path.exists(LOG):
        lines = [l for l in open(LOG) if l.strip()]
        if lines: newest = datetime.fromisoformat(json.loads(lines[-1])["t"])
    if last and now - last < EVERY and not (newest and newest > last):
        print("line: checked", last.strftime("%H:%M"), "- not due"); return
    q = get("/v2/bot/message/quota", token)
    c = get("/v2/bot/message/quota/consumption", token)
    day = (datetime.now(JST) - timedelta(days=1)).strftime("%Y%m%d")
    try:
        f = get(f"/v2/bot/insight/followers?date={day}", token)
    except Exception as e:
        f = {"status": "error", "detail": type(e).__name__}
    month = now.strftime("%Y-%m")
    hist = [h for h in old.get("history", []) if h.get("t", "")[:7] == month][-200:]
    hist.append({"t": now.isoformat(timespec="minutes"), "used": c.get("totalUsage")})
    out = {"checked": now.isoformat(timespec="minutes"), "month": month, "type": q.get("type"), "limit": q.get("value"),
           "used": c.get("totalUsage"),
           "followers": {"date": day, "status": f.get("status"), "followers": f.get("followers"), "blocks": f.get("blocks"),
                         "targeted": f.get("targetedReaches")},
           "history": hist}
    json.dump(out, open(OUT, "w"), separators=(",", ":"))
    print(f"line: {out['used']} of {out['limit']} messages used in {month}; followers {f.get('followers')}, blocks {f.get('blocks')} ({f.get('status')})")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("line: skipped,", type(e).__name__, getattr(e, "code", ""))
    sys.exit(0)
