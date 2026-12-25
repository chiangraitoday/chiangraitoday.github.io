# Chiang Rai Today · เชียงรายวันนี้

A free community page for Chiang Rai: air quality, weather, fires and river water in one place, in Thai and English.

- Site: https://chiangraitoday.org
- Not an official forecast. Official sources are linked at the bottom of the page.
- No ads, no tracking, no donations.

## How it works

- A scheduled job runs every hour (`.github/workflows/refresh.yml`).
- It fetches the data, builds one static page and publishes it with GitHub Pages.
- `build/` holds the scripts and the page template. `data/log.json` is the daily forecast record used for the accuracy score.

## Data sources

- Station readings: Air4Thai, Pollution Control Department of Thailand.
- Weather and air forecast: Open-Meteo, using the Copernicus Atmosphere Monitoring Service (CAMS).
- Fires: NASA FIRMS (VIIRS).
- River levels: ThaiWater, Hydro-Informatics Institute.
- Kok River arsenic by place and date: `build/river_pts.json` (figures and test point positions). `build/kokmap.json` holds the river shape, made by `build/kok_make.py` from an OpenStreetMap export. Typed in by hand. All 25 rounds since March 2025 come from the Pollution Control Department's own report (round 25, tables 5 and 6; reports are listed at https://epo01.pcd.go.th/th/information/more/358). A point with no value in a round marked `"rest": "ns"` was not sampled. The department moved KK01 from Tha Ton bridge to the border in May 2026. Rounds are picked from a small calendar: one square per round, in its month and year, coloured by the worst point and numbered with how many points were over. The card opens on the newest round, which is the last entry in `rounds`. On a phone the whole river is drawn to fit the screen width, with no sideways slide: dot and name sizes are worked out from the real width, and a landmark may carry a short name for very narrow phones (the last two items of a `lab` entry in `kokmap.json`). Each round carries its source link. Never updated by a script.
- Air by neighbourhood: `build/nb_fetch.py` asks GISTDA Check Foon twice an hour, no key. It gives estimates for 16 subdistricts and 18 districts, then asks for each area's hourly history (34 small calls). The page shows the 6-hour average, and falls back to the 24-hour one if any history call fails. `build/nbmap.json` holds the outlines for both maps. `build/nb_make.py` rebuilds them from two open boundary files (Royal Thai Survey Department, CC BY 3.0 IGO). Its first lines say where they come from. The official station list now folds into this card.
- Keeping it fresh: GitHub's own timer skips most of its slots. `tools/outside_timer.gs` is the backup. It runs in Google Apps Script every 10 minutes, reads the live page's age, and asks GitHub to rebuild when the page is 50 minutes old. It emails the owner if the page stays old. Its GitHub token lives in the script's properties, never in this repo.
- Watching each source: every build writes `health.json` beside the page. It lists each data source, the time of its newest data and how old that may get (city station 3 hours, station hourly record 5, forecast 12, river levels 6, air by neighbourhood 4, hill spots 8, airport report 3, satellite photo 36, earthquake list 72, counted from the newest quake in it). The outside timer reads it and emails the owner when a source has been missing or past its limit for an hour. The fires download is checked at fetch time: a reply that is not a fire list stops the build. The page shows the same times to readers, in a fold near the bottom called "How fresh each part is".
- Airport line in "Right now": `build/metar_fetch.py` reads the hourly weather report from Chiang Rai airport (aviationweather.gov, station VTCT, no key). The page shows measured visibility as "Mountains clear" (10 km or more), "hazy" (5 to 10 km) or "hidden" (under 5 km), with the reported cause (mist, fog, haze, smoke, rain), temperature and wind. If the report is missing or over 3 hours old the line falls back to the forecast model and the build carries on.
- Satellite view on the fire map: `build/sat_fetch.py` gets the day's true-colour photo of the same area from NASA Worldview (NOAA-20, no key) and publishes it as `sat.jpg`. The fire map has a Map / Satellite switch; Map is the default and the photo loads only when Satellite is tapped. The satellite passes in the early afternoon, so until about 16:00 the photo is yesterday's; the caption gives its date. From 14:00 the build checks a thumbnail of today each hour and switches when it is filled in. The tap is counted as `fire-satellite`.
- River picture on the River levels card: a sketch of the channel at the city gauge with today's water, the top of the bank and the September 2024 flood line, beside one dot per year for the highest level the gauge recorded (2020 on), all on one height scale. Past years are frozen in `build/wl_years.json` (made by `build/wl_years_make.py <year>` from ThaiWater's own history; worth running each January). This year's highest is kept by `build/wl_fetch.py` inside the published page, needs two readings in a row to agree, and is read again from ThaiWater if the page loses it. A tap on a year is counted as `river-year`. If the year list is missing, the older "For scale" line shows instead.
- Earthquakes card: `build/eq_fetch.py` reads the Thai Meteorological Department's daily seismic feed (public demo key) and keeps the last 30 days inside a wider map box, Mandalay to Luang Prabang. If that feed does not answer it uses the US Geological Survey list, which only shows larger quakes here. The card says whether anything was "likely felt" in the city: a rough rule from magnitude and distance, stated on the card as an estimate. "Likely felt" reaches about 35 km at magnitude 4, 90 km at 5, 225 km at 6 and 560 km at 7; "some people may have felt it" reaches about 2.2 times as far, never beyond 350 km. Both were set on 13 Dec 2026 against the US Geological Survey's public "did you feel it" reports for 63 past quakes. A quake likely felt in the last 24 hours also shows as a banner at the top of the page. The "Since 1976" view draws the strong quakes (5.5 or more) from `build/eq_hist.json`; that file and the map outlines `build/eqmap.json` are made once by `build/eq_make.py`, to be run again after a strong quake. Neither is put inside the page: `site.py` publishes them together as `eq_static.json`, which the page fetches, to keep the page small. The workflow refuses to publish a page over 700,000 bytes (raised from 300,000 on 13 Dec 2026, to leave room for fire dots on heavy smoke days). Taps are counted as `quake-tap` and `quake-history`. The card has a shortcut button; the Past year card kept its place on the page but lost its button to make room.
- Quake news without waiting for the hour: the outside timer (`tools/outside_timer.gs`) asks the US Geological Survey every 10 minutes, and the Thai Meteorological Department every 20, for quakes in the last three hours. A new one that could have been felt in the city, or a nearby aftershock of magnitude 3 or more, makes it ask GitHub for a rebuild at once. For a "likely felt" one it also emails the owner, with how long the quake took to appear in the list. The build adds the US list's larger quakes of the last two days to the Thai list, so a quake seen there first is on the page. The felt rule is written twice, in `build/tpl.html` and in the timer: change both together.
- Messages at the top of the page: coloured bars above the shortcut buttons, shown only when something on the page crosses a line, and gone again when it no longer does. Red: an earthquake likely felt in the city in the last 24 hours, a river gauge over its bank, measured PM2.5 over 150. Orange: a quake some people may have felt, a gauge over 70% full, measured PM2.5 over 75. They are built in the page from data it already holds (never the forecast). Two bars at most, the most serious first, with an "Also" line for a third. A reader can close a bar with its ×; that is kept on their own device and only for that event, so a new quake, a worse level or a new day shows a bar again. Taps are counted as `alert-quake`, `alert-river`, `alert-air` and `alert-close`.
- Detail boxes on the maps and dot charts (fires, city bridges, Kok water points, earthquakes, river years) behave one way. With a mouse the box follows the pointer and goes when it leaves. On a touch screen a tap on a dot opens the box, and a tap on the box itself or anywhere else on the chart closes it. One listener closes any box (`SHUT` in `build/tpl.html` holds each chart's own closer).
- Community sensors, logged quietly: `build/db_fetch.py` asks Chiang Mai University's Climate Change Data Center (CCDC) once an hour for every DustBoy sensor online in the province (37 on 22 Dec 2026; the first ten are tagged `db`, the others `db2`) and adds their PM2.5 to `data/dustboy.csv`, with GISTDA's estimate for the same district beside each of the first ten. Nothing from it is on the page yet. It is a test of how these low-cost sensors compare with the official stations before any are shown as measurements. Only sensor ids and numbers are kept. The key is the secret `DUSTBOY_KEY` (or `build/dustboy.key`, ignored by git). If the service does not answer, the build carries on. Data from the DustBoy air quality monitoring device, supported by the Climate Change Data Center, Chiang Mai University (CCDC CMU).
- Hill spots at dawn: `build/hills_fetch.py` (Open-Meteo, asked at most every three hours). The flood peak on the river card is set in `build/wl_fetch.py`, read from ThaiWater's own history.
- One-year view: `build/year.json` is the starting record (PM2.5 from Air4Thai and Pollution Control Department reports, fires from NASA FIRMS). After that the record travels inside the page and grows by one day per build.
- Season card: counts days over today's Thai standard (37.5) from 1 January to 15 May, shown as stripes: one row per season from 2019, one sliver per day, in the page's air colours. A "Typical" row is the median of the past seasons over the week around each day. Season totals, and last season's average PM2.5, fires and rain, sit behind taps. It shows all year: from 1 January the newest row is the season in progress, and after 30 June the card reads as last season against the ones before. Past seasons are kept in `build/seasons.json`, because the one-year record rolls past them. 2019 to 2025 were read from the Pollution Control Department's yearly northern haze reports on Air4Thai (the city row, a 24-hour average each morning), with rain from Open-Meteo's archive and no fire counts. Each June, after the season ends, run `cd build && python3 season_make.py <year>` to freeze the season just finished. Rain is Open-Meteo's model estimate for the city: each build notes today's rain, and the next day's first build files it in the one-year record.
- City river map: © OpenStreetMap contributors (ODbL). `build/city.json` holds the shapes. `build/city_make.py` rebuilds it from an OpenStreetMap export.
- Kok River: Pollution Control Department test rounds. Updated by hand.

## Forecast method

- Start from what the city station measured over the last 24 hours.
- Add half of the change the global model expects.
- Tested on 355 burning-season days (2023 to 2026): right on the level of the first 24 hours 67% of the time, and of the 24 hours after that 55%. The raw global model: 30%. (US scale: 70%, 58%, 42%.)
- Weakest on days when the level changes.
- Hour by hour (since 16 Dec 2026), the forecast follows the city station's own typical day over the last 35 days, such as the rise in the evening after sunset. Tested on 20 Oct to 15 Dec 2026: hourly error 6.0 to 4.6, and 23 of 78 orange hours forecast as orange, against none before.

## Using this work

- Code: MIT License (see `LICENSE`). Use it, change it, run it for your own town. Keep the copyright line.
- Our own records in `data/` (forecast logs, hour-by-hour scores, frozen forecasts, alert and warning-bar history): Creative Commons Attribution 4.0 (CC BY 4.0).
- Please credit "Chiang Rai Today (chiangraitoday.org)" wherever you show or build on it.
- Other people's data keeps its own terms and is not ours to license: Air4Thai, Open-Meteo and CAMS, NASA FIRMS and Worldview, ThaiWater, GISTDA, the Thai Meteorological Department, the US Geological Survey, OpenStreetMap, the Royal Thai Survey Department, and the DustBoy readings in `data/dustboy.csv` (credit CCDC, Chiang Mai University).

## Running it yourself

- You need a free NASA FIRMS map key. Put it in `build/firms.key` (ignored by git) or set `FIRMS_KEY`.
- `cd build && python3 st_fetch.py && python3 obs_fetch.py && python3 wl_fetch.py && bash fetch.sh && python3 build.py && python3 site.py`
- The page is written to `_site/index.html`.

## Share picture and feedback link

`assets/share.png` is the picture shown when the link is shared. Put a feedback form address in `site.json` under `feedback` to show a feedback link. Leave it empty to hide the link.

## Home screen

`assets/icon-180.png`, `icon-192.png` and `icon-512.png` are the home-screen icons. With all three present, `build/site.py` adds them and a web manifest, so the page can be added to a phone's home screen and open like an app. There is no offline copy. The page reloads itself when reopened after 30 minutes.

## Visit counter

The page can count visits with GoatCounter. No cookies, no personal data. Put the GoatCounter site code in `site.json` under `goatcounter`. Leave it empty to turn counting off. To stop counting your own visits, open the site once with `#toggle-goatcounter` at the end of the address.

Events it records, each at most once per page load: `seen-…` (a card stayed on screen for 1.5 seconds; tall cards score higher because they take longer to pass), `depth-half`, `depth-three-quarters` and `depth-end` (how far down the page), `jump-…` (a shortcut button), `tap-…` (a finished tap or drag on a chart or map), `open-…` (a fold opened, or the feedback form), `open-from-home-screen`, and the language events. Two more are kept to once per home-screen copy, not once per page load: `home-copy-new` (the first time that copy is opened) and `home-copy-week` (its first open in a week, Monday to Sunday, Bangkok). The phone keeps only the date of the last counted week; no id is sent.
