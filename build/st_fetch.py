"""Pull Chiang Rai station readings from Air4Thai and write st.json.
Air4Thai sends the wrong certificate chain. le-chain.pem holds the two Let's Encrypt certificates it leaves out.
They are helpers only: the chain must still end at a root this machine already trusts."""
import json, ssl, urllib.request, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
WANT = {"57t": (["Chiang Rai city", "Natural Resources and Environment Office"], ["ตัวเมืองเชียงราย", "สำนักงานทรัพยากรธรรมชาติและสิ่งแวดล้อมจังหวัด"]),
        "73t": (["Mae Sai", "Mae Sai Health Office"], ["แม่สาย", "สำนักงานสาธารณสุขอำเภอแม่สาย"]),
        "o68": (["Chiang Khong", "Mobile monitoring unit"], ["เชียงของ", "หน่วยตรวจวัดเคลื่อนที่"]),
        "70t": (["Phayao city", "Provincial station"], ["ตัวเมืองพะเยา", "สถานีประจำจังหวัด"])}
req = urllib.request.Request("https://air4thai.pcd.go.th/forappV2/getAQI_JSON.php", headers={"User-Agent": "ChiangRaiToday community page"})
ctx = ssl.create_default_context()
ctx.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN
ctx.load_verify_locations("le-chain.pem")
st = {s["stationID"]: s for s in json.load(urllib.request.urlopen(req, timeout=40, context=ctx))["stations"]}
out, when = [], None
for sid, (en, th) in WANT.items():           # city station first: the page's top circle uses list[0]
    s = st.get(sid)
    if not s: continue
    last = s["AQILast"]; v = float(last["PM25"]["value"])
    if v < 0: continue                        # -1 means no reading this hour
    when = when or f'{last["date"]}T{last["time"]}'
    out.append({"id": sid, "pm": v, "en": en, "th": th})
if out and out[0]["id"] == "57t":
    json.dump({"time": when, "list": out}, open("st.json", "w"), ensure_ascii=False)
    print("stations", len(out), when)
else:
    if os.path.exists("st.json"): os.remove("st.json")   # no city reading: page falls back to the model
    print("no city reading; st.json removed")
