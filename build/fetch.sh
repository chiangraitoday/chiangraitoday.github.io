#!/bin/bash
# Pulls weather, air and fire data for Chiang Rai. Keys are read from files, never printed.
cd "$(dirname "$0")"; K=${FIRMS_KEY:-$(cat firms.key 2>/dev/null)}; [ -z "$K" ] && { echo "no NASA key: set FIRMS_KEY or put it in firms.key (git ignores *.key)"; exit 1; }
get(){ for i in 1 2 3 4; do curl -sS -m 40 -o "$1" "$2" && ! grep -q '"error":true' "$1" && return 0; sleep ${SLP:-3}; done; return 1; }
get wx.json "https://api.open-meteo.com/v1/forecast?latitude=19.91&longitude=99.83&hourly=temperature_2m,precipitation_probability,weather_code,wind_speed_10m,wind_direction_10m,uv_index,boundary_layer_height,cloud_cover,temperature_850hPa&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,weather_code,uv_index_max,sunrise,sunset&forecast_days=7&timezone=Asia%2FBangkok" || python3 reuse.py wx
get aq.json "https://air-quality-api.open-meteo.com/v1/air-quality?latitude=19.91&longitude=99.83&hourly=pm2_5&past_days=40&forecast_days=5&timezone=Asia%2FBangkok" || python3 reuse.py aq
for S in VIIRS_NOAA20_NRT VIIRS_NOAA21_NRT; do get f_$S.csv "https://firms.modaps.eosdis.nasa.gov/api/area/csv/$K/$S/97.5,18.5,102,21.5/2" && head -1 f_$S.csv | grep -q '^latitude' || echo "$S failed"; done   # NASA answers a bad key or an outage with a short text, not an error code
python3 hills_fetch.py
python3 metar_fetch.py
python3 sat_fetch.py
python3 eq_fetch.py
python3 nb_fetch.py
python3 db_fetch.py
