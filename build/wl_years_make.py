"""Freeze a finished year's highest river level at the city gauge into wl_years.json. Worth running each January (cd build && python3 wl_years_make.py <year>): until then the finished year lives only inside the published page.
The river card draws one dot per year from this file. This year's dot is kept up by wl_fetch.py."""
import json, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from wl_hist import scan
SID = 479230
y = int(sys.argv[1]); r = scan(SID, y)
if not r or r["n"] < 20000: sys.exit(f"{y}: not enough readings to trust ({r and r['n']}), nothing written")   # a full year is about 52,000
d = json.load(open("wl_years.json")) if os.path.exists("wl_years.json") else {"id": SID, "from": "2019-09-24", "y": {}}
d["y"][str(y)] = {"msl": r["msl"], "at": r["at"]}; d["y"] = dict(sorted(d["y"].items()))
json.dump(d, open("wl_years.json", "w"), indent=1); print(y, r)
