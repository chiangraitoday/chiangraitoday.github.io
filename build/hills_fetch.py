"""Dawn weather and smoke for five hill spots (Open-Meteo). Writes hills.json.
To spare Open-Meteo, it asks at most every three hours: in between it reuses what the last published page (live.html) carried.
If the call fails it reuses the page's copy when that still covers the right morning, otherwise the card is left out. Just after 06:00, when the card turns to tomorrow, a failed call keeps this morning's card until 09:00."""
import json, os, time, urllib.request, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SPOTS = [("Phu Chi Fa", "ภูชี้ฟ้า", 19.8506, 100.4482), ("Doi Pha Tang", "ดอยผาตั้ง", 19.9309, 100.5196), ("Doi Mae Salong", "ดอยแม่สลอง", 20.1664, 99.6172),
         ("Doi Tung", "ดอยตุง", 20.2883, 99.8098), ("Khun Korn Waterfall", "น้ำตกขุนกรณ์", 19.8825, 99.6164)]
TOWNS = [("Mae Sai", "แม่สาย", 20.43, 99.88), ("Chiang Saen", "เชียงแสน", 20.275, 100.085), ("Chiang Khong", "เชียงของ", 20.26, 100.405)]   # the temperature now, for the map of the new front page (2 Jan 2027)
now = datetime.datetime.now(datetime.timezone.utc); bk = now + datetime.timedelta(hours=7)
day = (bk.date() + datetime.timedelta(days=0 if bk.hour < 6 else 1)).isoformat()          # the next dawn
old = None
try:
    s = open('live.html', encoding='utf-8').read(); old = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0].get('hills')
except Exception: pass
age = (now - datetime.datetime.fromisoformat(old['at'])).total_seconds() / 3600 if old else 99
def keep(why):
    json.dump(old, open('hills.json', 'w'), ensure_ascii=False); print('hills kept from the last page:', why)
def get(u):
    for i in range(3):
        try:
            j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "chiangraitoday.org community page"}), timeout=40))
            if isinstance(j, list): return j
        except Exception: pass
        time.sleep(3)
    raise ValueError('no answer')
if old and old.get('day') == day and age < 3 and old['spots'][0].get('hr') and 'towns' in old: keep(f'{age:.1f} h old')
else:
    try:
        la = ",".join(str(x[2]) for x in SPOTS); lo = ",".join(str(x[3]) for x in SPOTS)
        la2 = ",".join(str(x[2]) for x in SPOTS + TOWNS); lo2 = ",".join(str(x[3]) for x in SPOTS + TOWNS)
        w = get(f"https://api.open-meteo.com/v1/forecast?latitude={la2}&longitude={lo2}&hourly=temperature_2m,precipitation_probability,cloud_cover,wind_speed_10m,visibility&daily=temperature_2m_max,sunrise&forecast_days=4&timezone=Asia%2FBangkok")
        a = get(f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={la}&longitude={lo}&hourly=pm2_5&forecast_days=4&timezone=Asia%2FBangkok")
        out = []
        for (en, th, lat, lon), x, y in zip(SPOTS, w, a):
            h = x['hourly']; pick = lambda key, a0, a1: [v for t, v in zip(h['time'], h[key]) if t[:10] == day and a0 <= int(t[11:13]) <= a1 and v is not None]
            pm = [v for t, v in zip(y['hourly']['time'], y['hourly']['pm2_5']) if t[:10] == day and 5 <= int(t[11:13]) <= 9 and v is not None]
            i = x['daily']['time'].index(day); t = pick('temperature_2m', 5, 7)
            out.append({"en": en, "th": th, "lat": lat, "lon": lon, "elev": round(x['elevation'] / 10) * 10, "t": round(min(t), 1), "hi": round(x['daily']['temperature_2m_max'][i], 1),
                        "pp": max(pick('precipitation_probability', 5, 9)), "cc": round(sum(pick('cloud_cover', 5, 7)) / 3), "ws": round(max(pick('wind_speed_10m', 5, 7))),
                        "rise": x['daily']['sunrise'][i][11:16], "pm": round(sum(pm) / len(pm), 1) if pm else None})
            try:                                          # how far one can see around sunrise, in km: the lowest hour from 05 to 07. Left out when the service does not give it.
                v = pick('visibility', 5, 7)
                if len(v) == 3: out[-1]['vis'] = round(min(v) / 1000, 1)
            except Exception: pass
        towns = []
        try:
            for (en, th, lat, lon), x in zip(TOWNS, w[len(SPOTS):]):
                h = x['hourly']; k = h['time'].index(bk.strftime('%Y-%m-%dT%H:00')); towns.append({"en": en, "th": th, "hr": [h['time'][k], h['temperature_2m'][k:k + 12]]})
        except Exception as e: print('hills: towns skipped,', type(e).__name__)
        try:                                              # the next mornings at Phu Chi Fa, for its own page (guides.py, 24 Dec 2026); same rules as the card
            x, y = w[0], a[0]; h, mor = x['hourly'], []
            for i, d in enumerate(x['daily']['time']):
                if d < day: continue
                p = lambda key, a0, a1: [v for t, v in zip(h['time'], h[key]) if t[:10] == d and a0 <= int(t[11:13]) <= a1 and v is not None]
                pm = [v for t, v in zip(y['hourly']['time'], y['hourly']['pm2_5']) if t[:10] == d and 5 <= int(t[11:13]) <= 9 and v is not None]
                mor.append({"day": d, "rise": x['daily']['sunrise'][i][11:16], "t": round(min(p('temperature_2m', 5, 7)), 1), "pp": max(p('precipitation_probability', 5, 9)),
                            "cc": round(sum(p('cloud_cover', 5, 7)) / 3), "ws": round(max(p('wind_speed_10m', 5, 7))), "pm": round(sum(pm) / len(pm), 1) if len(pm) == 5 else None})
            out[0]['mor'] = mor[:3]
        except Exception as e: print('hills: mornings skipped,', type(e).__name__)
        try:                                              # Phu Chi Fa hour by hour for the next two days, for "temperature now" on its page (27 Dec 2026)
            h = w[0]['hourly']; k = h['time'].index(bk.strftime('%Y-%m-%dT%H:00')); out[0]['hr'] = [h['time'][k], h['temperature_2m'][k:k + 48]]
        except Exception as e: print('hills: hours skipped,', type(e).__name__)
        json.dump({"at": now.isoformat(timespec='seconds'), "day": day, "spots": out, "towns": towns}, open('hills.json', 'w'), ensure_ascii=False); print('hills fetched for', day)
    except Exception as e:
        if old and old.get('day') == day: keep('fetch did not work')
        elif old and old.get('day') == bk.date().isoformat() and bk.hour < 9: keep('fetch did not work, this morning kept until 09:00')
        else:
            if os.path.exists('hills.json'): os.remove('hills.json')
            print('hills skipped:', type(e).__name__)
