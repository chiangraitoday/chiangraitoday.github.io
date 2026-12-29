"""Pull hourly PM2.5 for the Chiang Rai city station (57t) from Air4Thai's history feed. Writes obs.json.
The feed holds hourly values from about 1 Oct 2026. Ranges over a month come back empty, so ask in chunks.
le-chain.pem holds the two Let's Encrypt certificates Air4Thai's server leaves out. Checking stays on; a4ssl.py holds the one guarded exception."""
import json, urllib.request, os, datetime
import a4ssl   # the one door to Air4Thai (see a4ssl.py)
from readings import num
os.chdir(os.path.dirname(os.path.abspath(__file__)))
URL = "https://air4thai.pcd.go.th/webV2/history/api/data.php?stationID=57t&param=PM25&type=hr&stime=00&etime=23&sdate=%s&edate=%s"
today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)).date()
out = {}
try:
    for back in (36, 18):                                  # two chunks of 18 days
        s = today - datetime.timedelta(days=back - 1); e = s + datetime.timedelta(days=17)
        req = urllib.request.Request(URL % (s, min(e, today)), headers={"User-Agent": "ChiangRaiToday community page"})
        data = json.load(a4ssl.urlopen(req, timeout=60))["stations"][0]["data"]
        for r in data:
            v = num(r.get("PM25"))                          # text or a wrong number skips that hour, not the whole record
            if v is not None:
                out[r["DATETIMEDATA"][:13].replace(" ", "T") + ":00"] = v
    if len(out) < 24: raise ValueError("under 24 hourly readings")
    ks = sorted(out)
    json.dump({"t": ks, "pm": [out[k] for k in ks]}, open("obs.json", "w"))
    print("obs hours", len(ks), ks[0], ks[-1])
except Exception as ex:
    if os.path.exists("obs.json"): os.remove("obs.json")   # no readings: the page falls back to the raw model
    print("obs failed:", str(ex)[:80])
