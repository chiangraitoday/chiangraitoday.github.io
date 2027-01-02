#!/bin/bash
# Pulls weather, air and fire data for Chiang Rai. Keys are read from files, never printed.
cd "$(dirname "$0")"; K=${FIRMS_KEY:-$(cat firms.key 2>/dev/null)}; [ -z "$K" ] && { echo "no NASA key: set FIRMS_KEY or put it in firms.key (git ignores *.key)"; exit 1; }
# -f (29 Dec 2026, review): a "502 Bad Gateway" page from a source used to be saved as if it were data, the build then failed on it and the
# reuse of the last page was never tried. Now an error status counts as a failed try, like no answer at all.
get(){ for i in 1 2 3 4; do curl -fsS -m 40 -o "$1" "$2" && ! grep -q '"error":true' "$1" && return 0; sleep ${SLP:-3}; done; return 1; }
has(){ grep -q "\"$2\"" "$1" 2>/dev/null; }   # the answer really holds the part we need
# NASA's fire lists get 3 tries of 25 seconds, not 4 of 40 (30 Dec 2026): a list normally arrives in a few seconds, and when NASA hangs instead of
# refusing, the two lists could hold the job for about 6 minutes on the way to its 30-minute limit. The copy from the last page is the fallback, as before.
getf(){ for i in 1 2 3; do curl -fsS -m 25 -o "$1" "$2" && return 0; sleep ${SLP:-3}; done; return 1; }
get wx.json "https://api.open-meteo.com/v1/forecast?latitude=19.91&longitude=99.83&hourly=temperature_2m,precipitation_probability,weather_code,wind_speed_10m,wind_direction_10m,uv_index,boundary_layer_height,cloud_cover,temperature_850hPa,relative_humidity_2m&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,weather_code,uv_index_max,sunrise,sunset&forecast_days=7&timezone=Asia%2FBangkok" && has wx.json hourly || python3 reuse.py wx
get aq.json "https://air-quality-api.open-meteo.com/v1/air-quality?latitude=19.91&longitude=99.83&hourly=pm2_5&past_days=40&forecast_days=5&timezone=Asia%2FBangkok" && has aq.json hourly || python3 reuse.py aq
SITE=$(python3 -c "import json;print(json.load(open('../site.json'))['url'])")   # when NASA does not answer, reuse the copy the last build published, so one outage does not freeze the whole page (19 Dec 2026).
# 12 h is how long a reused list still counts: build.py counts only fires seen in the last 24 hours, so an older list would shrink to "0 fires, low risk".
# Since 29 Dec 2026 (evening) a longer NASA outage no longer stops the build: the old list is kept for the next try, build.py counts nothing from it and marks
# the fire data as missing (D.fire.stale), and the page says "no fire data since ..." in place of counts. Only when there is no list at all does the build still stop.
young(){ python3 -c "import sys,datetime as d;t=d.datetime.fromisoformat(open('$1').read().strip().replace('Z','+00:00'));sys.exit(0 if (d.datetime.now(d.timezone.utc)-t).total_seconds()<12*3600 else 1)" 2>/dev/null; }
for S in VIIRS_NOAA20_NRT VIIRS_NOAA21_NRT; do
  if getf f_$S.csv "https://firms.modaps.eosdis.nasa.gov/api/area/csv/$K/$S/97.5,18.5,102,21.5/2" && head -1 f_$S.csv | grep -q '^latitude'; then date -u +%FT%H:%M:%SZ > fat_$S.txt   # NASA answers a bad key or an outage with a short text, not an error code
  elif curl -fsS -m 30 -o f_$S.csv "${SITE}firms/f_$S.csv" && curl -fsS -m 30 -o fat_$S.txt "${SITE}firms/at_$S.txt" && head -1 f_$S.csv | grep -q '^latitude' && python3 -c "import sys,datetime as d;d.datetime.fromisoformat(open('fat_$S.txt').read().strip().replace('Z','+00:00'))" 2>/dev/null; then
    if young fat_$S.txt; then echo "$S reused from the last page, fetched $(cat fat_$S.txt)"
    else echo "$S too old to count: NASA last answered $(cat fat_$S.txt). The build goes on and the page says there is no fire data"; fi   # this line must not hold the word the workflow stops on
  else echo "$S failed"; fi
done
python3 hills_fetch.py
python3 metar_fetch.py
python3 sat_fetch.py
P=../.venv/bin/python; [ -x $P ] || P=python3; $P -c "import numpy, PIL" 2>/dev/null || $P -m pip install -q pillow numpy >/dev/null 2>&1; $P space_fetch.py || true   # pictures from space for /next/ (2 Jan 2027); never stops the build
python3 eq_fetch.py
python3 nb_fetch.py
python3 nb_alt.py   # only when GISTDA gave nothing: estimates from the official stations
python3 db_fetch.py
