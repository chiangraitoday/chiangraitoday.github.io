"""PM2.5 estimates by area from GISTDA's Check Foon service. Writes nb.json.
Two calls an hour, no key: the 16 subdistricts of Mueang Chiang Rai, and the 18 districts of the province. Then one call per area for its hourly history.
These are estimates (satellite data blended with ground stations), not sensors. The page shows the 6-hour average, or the 24-hour one if any history call fails.
GISTDA stamps its times with a Z but they are Bangkok time. English names are set here so they match the rest of the page.
If a call fails, the last published page's copy is reused while it is under three hours old. Otherwise the card is left out."""
import json, os, time, urllib.request, datetime, concurrent.futures
os.chdir(os.path.dirname(os.path.abspath(__file__)))
TB = {570101: "Wiang", 570102: "Rop Wiang", 570103: "Ban Du", 570104: "Nang Lae", 570105: "Mae Khao Tom", 570106: "Mae Yao", 570107: "San Sai", 570111: "Mae Kon",
      570112: "Huai Chomphu", 570113: "Huai Sak", 570114: "Rim Kok", 570115: "Doi Lan", 570116: "Pa O Don Chai", 570118: "Tha Sai", 570120: "Doi Hang", 570121: "Tha Sut"}
AM = {5701: "Mueang Chiang Rai", 5702: "Wiang Chai", 5703: "Chiang Khong", 5704: "Thoeng", 5705: "Phan", 5706: "Pa Daet", 5707: "Mae Chan", 5708: "Chiang Saen", 5709: "Mae Sai",
      5710: "Mae Suai", 5711: "Wiang Pa Pao", 5712: "Phaya Mengrai", 5713: "Wiang Kaen", 5714: "Khun Tan", 5715: "Mae Fa Luang", 5716: "Mae Lao", 5717: "Wiang Chiang Rung", 5718: "Doi Luang"}
def get(u):
    for i in range(3):
        try:
            j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "chiangraitoday.org community page"}), timeout=40))
            if j.get('status') == 200 and j.get('data'): return j['data']
        except Exception: pass
        time.sleep(3)
    raise ValueError('no answer')
def get6(u):
    for i in range(2):
        try:
            j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "chiangraitoday.org community page"}), timeout=30))
            if j.get('status') == 200 and j.get('graphHistory24hrs'): return j['graphHistory24hrs']
        except Exception: pass
        time.sleep(2)
    raise ValueError('no history')
def rows(data, key, names):
    out = []
    for r in data:
        i, a, v = r[key + '_idn'], r.get('pm25Avg24hr'), r.get('pm25')
        if i in names and a is not None and 0 <= a < 1000:
            out.append({"id": i, "en": names[i], "th": r[key + '_tn'], "avg": round(a, 1), "now": round(v, 1) if v is not None and 0 <= v < 1000 else None})
    if len(out) != len(names): raise ValueError('areas missing')
    return out
try:
    t = get("https://pm25.gistda.or.th/rest/getPm25byTambon?ap_idn=5701"); a = get("https://pm25.gistda.or.th/rest/getPm25byAmphoe?pv_idn=57")
    at = t[0]['dt'][:16]
    # An answer that stands still is no answer (1 Jan 2027: after an outage GISTDA came back with the numbers of 23:00 the night before, so the page hid the card and
    # the stand-in, nb_alt.py, stayed away because there was an nb.json). Four hours, as the health file's limit.
    if datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=7) - datetime.datetime.fromisoformat(at) > datetime.timedelta(hours=4): raise ValueError('old: ' + at)
    tb, am = rows(t, 'tb', TB), rows(a, 'ap', AM)
    # The 6-hour average, from each area's own hourly history: 34 more small calls. If any one fails, every area keeps the 24-hour average, so the card never mixes the two.
    def six(r, path):
        try:
            h = get6("https://pm25.gistda.or.th/rest/" + path + str(r['id']))
            v = [x[0] for x in h if x and x[0] is not None and 0 <= x[0] < 1000 and x[1][:16] <= at][-6:]
            return round(sum(v) / len(v), 1) if len(v) >= 4 else None
        except Exception: return None
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        s6 = list(ex.map(lambda r: six(r, 'getPM25byTambon24hrs?tb_idn='), tb)) + list(ex.map(lambda r: six(r, 'getPM25byAmphoe24hrs?ap_idn='), am))
    if all(v is not None for v in s6):
        for r, v in zip(tb + am, s6): r['a6'] = v
    json.dump({"at": at, "tb": tb, "am": am}, open('nb.json', 'w'), ensure_ascii=False); print('nb fetched for', at, '| 6-hour averages:', 'yes' if all(v is not None for v in s6) else 'no, kept 24-hour')
except Exception as e:
    old = None
    try:
        s = open('live.html', encoding='utf-8').read(); old = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0].get('nb')
        if old and old.get('alt'): old = None      # our own stand-in (nb_alt.py) is never passed on as GISTDA's
    except Exception: pass
    bk = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=7)
    if old and (bk - datetime.datetime.fromisoformat(old['at'])).total_seconds() < 3 * 3600:
        old.pop('map', None); json.dump(old, open('nb.json', 'w'), ensure_ascii=False); print('nb kept from the last page:', type(e).__name__)
    else:
        if os.path.exists('nb.json'): os.remove('nb.json')
        print('nb skipped:', type(e).__name__, str(e)[:40])
