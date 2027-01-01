"""When Open-Meteo refuses a call, rebuild wx.json or aq.json from the forecast inside the last published page (live.html).
Usage: python3 reuse.py wx|aq. Prints "<name> reused" on success, "<name> failed" if there is nothing fresh enough to reuse."""
import json, sys, datetime, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
MAX_H = 30                                   # older than this and the forecast is not worth showing
name = sys.argv[1]
try:
    s = open('live.html').read(); D, _ = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])
    at = D.get('fcAt') or D['gen']           # when the forecast in the page was really fetched
    now = datetime.datetime.now(datetime.timezone.utc)
    age = (now - datetime.datetime.fromisoformat(at)).total_seconds() / 3600
    if age > MAX_H: raise ValueError(f'forecast is {age:.0f} h old')
    today = (now + datetime.timedelta(hours=7)).date().isoformat()
    if name == 'wx':
        w, d = D['wx'], D['day']
        i = next(k for k, t in enumerate(w['time']) if t[:10] >= today); j = next(k for k, t in enumerate(d['time']) if t >= today)
        if len(d['time']) - j < 3: raise ValueError('too few days left')
        cut = lambda a, k: a[k:] if a else a
        out = {"reused": at,
               "hourly": {"time": w['time'][i:], "temperature_2m": w['temp'][i:], "precipitation_probability": w['pp'][i:], "weather_code": w['code'][i:],
                          "wind_speed_10m": w['ws'][i:], "wind_direction_10m": w['wd'][i:], "uv_index": cut(w.get('uv'), i),
                          "boundary_layer_height": cut(w.get('blh'), i), "cloud_cover": cut(w.get('cc'), i), "temperature_850hPa": cut(w.get('t850'), i), "heat_index": cut(w.get('hi'), i)},
               "daily": {"time": d['time'][j:], "temperature_2m_max": d['tmax'][j:], "temperature_2m_min": d['tmin'][j:], "precipitation_probability_max": d['pp'][j:],
                         "precipitation_sum": cut(d.get('rs'), j), "weather_code": d['code'][j:], "uv_index_max": d['uv'][j:], "sunrise": d['rise'][j:], "sunset": d['set'][j:]}}
    else:
        m = D['mdl']                         # raw model values kept by build.py for this purpose
        out = {"reused": at, "hourly": {"time": m['t'], "pm2_5": m['v']}, "md_cache": m['md']}
    json.dump(out, open(name + '.json', 'w')); print(name, 'reused, forecast from', at)
except Exception as e:
    print(name, 'failed'); print('  nothing to reuse:', type(e).__name__, e, file=sys.stderr)
