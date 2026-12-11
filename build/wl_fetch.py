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
def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None
try:
    req = urllib.request.Request(URL, headers={"User-Agent": "chiangraitoday.org community page"})
    rows = json.load(urllib.request.urlopen(req, timeout=60))["waterlevel_data"]["data"]
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)
    out = {}
    for r in rows:
        sid = r.get("station", {}).get("id")
        if sid not in WANT: continue
        st = r["station"]; msl, bank, ground = num(r.get("waterlevel_msl")), num(st.get("min_bank")), num(st.get("ground_level"))
        at = (r.get("waterlevel_datetime") or "").replace(" ", "T")
        if msl is None or bank is None or ground is None or bank <= ground or not at: continue
        age = (now.replace(tzinfo=None) - datetime.datetime.fromisoformat(at)).total_seconds() / 3600
        if not -1 <= age <= 6: continue                      # a gauge that stopped reporting is left out
        en, th = WANT[sid]
        out[sid] = {"id": sid, "en": en, "th": th, "at": at, "msl": round(msl, 2), "bank": round(bank, 2),
                    "below": round(bank - msl, 2), "pct": round((msl - ground) / (bank - ground) * 100, 1)}
        if sid in PEAK: out[sid]["peak"] = {"over": round(PEAK[sid]["msl"] - bank, 1), "gap": round(PEAK[sid]["msl"] - msl, 1), "date": PEAK[sid]["date"]}
    st = [out[k] for k in WANT if k in out]
    if not st: raise ValueError("no fresh gauge")
    json.dump({"st": st}, open("wl.json", "w"), ensure_ascii=False)
    print("rivers", len(st), max(s["at"] for s in st))
except Exception as e:
    if os.path.exists("wl.json"): os.remove("wl.json")
    print("rivers failed:", type(e).__name__)
