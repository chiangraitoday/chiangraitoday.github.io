"""Pull river levels for six Chiang Rai gauges from ThaiWater (Hydro-Informatics Institute). Writes wl.json.
If the feed fails or has no fresh reading, wl.json is removed and the page simply leaves the card out."""
import json, os, urllib.request, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
URL = "https://api-v3.thaiwater.net/api/v1/thaiwater30/public/waterlevel_load"
# station id -> [river, place] in English and Thai. Names are ours; the numbers are ThaiWater's.
WANT = {479230:  (["Kok River", "Chiang Rai city, Mae Fah Luang Bridge"], ["แม่น้ำกก", "ตัวเมืองเชียงราย สะพานแม่ฟ้าหลวง"]),
        1225531: (["Sai River", "Mae Sai, First Friendship Bridge"], ["แม่น้ำสาย", "แม่สาย สะพานมิตรภาพแห่งที่ 1"]),
        537:     (["Lao River", "Mueang Chiang Rai"], ["น้ำแม่ลาว", "อำเภอเมืองเชียงราย"]),
        545:     (["Mae Chan River", "Mae Chan"], ["น้ำแม่จัน", "แม่จัน"]),
        542:     (["Ing River", "Thoeng"], ["แม่น้ำอิง", "เทิง"]),
        547:     (["Kok River", "Chiang Saen, near the Mekong"], ["แม่น้ำกก", "เชียงแสน ใกล้แม่น้ำโขง"])}
# For scale: the highest level ThaiWater recorded at the city gauge in the September 2024 flood (its own history, read 11 Dec 2026).
PEAK = {479230: {"msl": 395.61, "date": "2024-09-12"}}
GRAPH = "https://api-v3.thaiwater.net/api/v1/thaiwater30/public/waterlevel_graph?station_type=tele_waterlevel&station_id={}&start_date={}&end_date={}"
def steady(rows, msl, at):
    """A gauge sometimes reports one wild reading for ten minutes (Ing at Thoeng, 15 Dec 2026 15:30: 2.56 m up, then straight back,
    which raised the page's high-river bar). The latest reading is used if it is within 1 m of the reading before it, or of the
    middle of the three before it (so one bad reading cannot block the good ones after it), or if the reading before it had already
    moved the same way (a rise under way). Otherwise the earlier reading nearest that middle value is used, so a sudden real rise
    shows one reading (10 minutes) late.
    rows: the gauge's [datetime, value] list, oldest first. Returns (msl, at, note)."""
    v = [(t.replace(" ", "T"), x) for t, x in rows if x is not None and t.replace(" ", "T") <= at]
    if len(v) < 4 or v[-1][0] != at or abs(v[-1][1] - msl) > 0.01: return msl, at, None
    x1, prev = v[-1][1], v[-4:-1]
    mid = sorted(x for _, x in prev)[1]
    p1 = prev[-1][1]
    if abs(x1 - p1) <= 1.0 or abs(x1 - mid) <= 1.0 or (x1 - mid) * (p1 - mid) > 0 and abs(p1 - mid) > 0.3: return msl, at, None   # close, or a rise or fall already under way
    t0, x0 = min(reversed(prev), key=lambda p: abs(p[1] - mid))
    return x0, t0, f"ignored a jump of {x1 - mid:+.2f} m at {at[11:16]}"
def graph(sid, now):
    d0, d1 = (now - datetime.timedelta(days=1)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")
    req = urllib.request.Request(GRAPH.format(sid, d0, d1), headers={"User-Agent": "chiangraitoday.org community page"})
    return [(r["datetime"], r["value"]) for r in json.load(urllib.request.urlopen(req, timeout=30))["data"]["graph_data"]]
def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None
try:
    req = urllib.request.Request(URL, headers={"User-Agent": "chiangraitoday.org community page"})
    rows = json.load(urllib.request.urlopen(req, timeout=60))["waterlevel_data"]["data"]
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)
    out = {}; rawbank = {}
    for r in rows:
        sid = r.get("station", {}).get("id")
        if sid not in WANT: continue
        st = r["station"]; msl, bank, ground = num(r.get("waterlevel_msl")), num(st.get("min_bank")), num(st.get("ground_level"))
        at = (r.get("waterlevel_datetime") or "").replace(" ", "T")
        if msl is None or bank is None or ground is None or bank <= ground or not at: continue
        age = (now.replace(tzinfo=None) - datetime.datetime.fromisoformat(at)).total_seconds() / 3600
        if not -1 <= age <= 6: continue                      # a gauge that stopped reporting is left out
        try: msl, at, note = steady(graph(sid, now), msl, at)
        except Exception: note = None              # the history call failing is no reason to drop the gauge
        if note: print(f"wl: {WANT[sid][0][0]} at {WANT[sid][0][1]}: {note}")
        en, th = WANT[sid]
        rawbank[sid] = bank
        out[sid] = {"id": sid, "en": en, "th": th, "at": at, "msl": round(msl, 2), "bank": round(bank, 2),
                    "below": round(bank - msl, 2), "depth": round(bank - ground, 2), "pct": round((msl - ground) / (bank - ground) * 100, 1)}
        if sid in PEAK: out[sid]["peak"] = {"over": round(PEAK[sid]["msl"] - bank, 1), "gap": round(PEAK[sid]["msl"] - msl, 1), "date": PEAK[sid]["date"]}
    st = [out[k] for k in WANT if k in out]
    if not st: raise ValueError("no fresh gauge")
    doc = {"st": st}
    try:    # The picture on the river card: each year's highest level at the city gauge, against the bank. Past years are frozen in wl_years.json.
        Y = json.load(open("wl_years.json")); g = out.get(Y["id"]); cur = str(now.year)
        if g:
            old = {}
            try:
                s0 = open("live.html", encoding="utf-8").read(); old = json.JSONDecoder().raw_decode(s0[s0.index("const D=") + 8:])[0].get("wl") or {}
            except Exception: pass
            hi = Y["y"].get(cur)
            if (old.get("hi") or {}).get("y") == cur and (not hi or old["hi"]["msl"] > hi["msl"]): hi = {"msl": old["hi"]["msl"], "at": old["hi"]["at"]}
            if not hi:                                   # a new year, or the page lost its count: read this year again from ThaiWater's history
                from wl_hist import scan
                r = scan(Y["id"], now.year, now.date()); hi = r and {"msl": r["msl"], "at": r["at"]}
            prev = next((x["msl"] for x in old.get("st") or [] if x["id"] == Y["id"]), None)
            if prev is not None:                         # this year's highest so far. Two readings in a row must agree, so one sensor glitch cannot set it.
                m = min(g["msl"], prev)
                if not hi or m > hi["msl"]: hi = {"msl": m, "at": g["at"][:10]}
            yrs = {k: v for k, v in Y["y"].items() if k != cur}
            if hi: yrs[cur] = hi; doc["hi"] = dict(hi, y=cur)
            rows = {int(k): [int(k), round(v["msl"] - rawbank[Y["id"]], 1), v["at"]] for k, v in yrs.items()}
            for r in (old.get("years") or {}).get("y") or []:          # a finished year not frozen yet stays as the page last showed it
                if r[0] not in rows and r[0] < now.year: rows[r[0]] = r
            doc["years"] = {"id": Y["id"], "from": Y["from"], "y": [rows[k] for k in sorted(rows)]}
    except Exception as e: print("river years left out:", type(e).__name__)
    json.dump(doc, open("wl.json", "w"), ensure_ascii=False)
    print("rivers", len(st), max(s["at"] for s in st))
except Exception as e:
    if os.path.exists("wl.json"): os.remove("wl.json")
    print("rivers failed:", type(e).__name__)
