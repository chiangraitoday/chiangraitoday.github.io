"""Should the timer build now? Run by the workflow's gate job, about every 10 minutes. Prints go=yes or go=no.
Builds when:
  1. the live page is 45 minutes old or more (the old rule, kept as the fallback), or
  2. Air4Thai already has a newer hour for the city station (57t) than the live page shows, and the page is at least
     15 minutes old (so a build that is still being published is not started twice).
Rule 2 puts the new reading on the page within about 10 to 20 minutes of Air4Thai posting it, instead of whenever the
45-minute clock happens to run out. The station posts once an hour, so this does not call the sources more often.
If the live page cannot be read, it builds. If Air4Thai cannot be reached, only rule 1 applies. Never fails the job.
Added 16 Dec 2026."""
import json, os, ssl, sys, urllib.request
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
BKK = timezone(timedelta(hours=7))
UA = {"User-Agent": "ChiangRaiToday community page"}
OLD, MIN_NEW = 45, 15            # minutes


def live_page():
    url = json.load(open(os.path.join(HERE, '..', 'site.json')))['url']
    s = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode('utf-8')
    D = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0]
    gen = datetime.fromisoformat(D['gen'])
    until = (D.get('aq') or {}).get('obsUntil')                     # newest measured hour on the page, Bangkok time
    return gen, (datetime.fromisoformat(until).replace(tzinfo=BKK) if until else None)


def station_newest():
    ctx = ssl.create_default_context()                              # verification stays on; le-chain.pem supplies the
    ctx.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN              # helper certificates Air4Thai's server leaves out
    ctx.load_verify_locations(os.path.join(HERE, 'le-chain.pem'))
    today = datetime.now(BKK).date()
    u = ("https://air4thai.pcd.go.th/webV2/history/api/data.php?stationID=57t&param=PM25&type=hr"
         f"&stime=00&etime=23&sdate={today - timedelta(days=1)}&edate={today}")
    rows = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30, context=ctx))["stations"][0]["data"]
    good = [r["DATETIMEDATA"] for r in rows if r.get("PM25") is not None and 0 <= r["PM25"] < 1000]
    return datetime.fromisoformat(max(good)[:16].replace(" ", "T")).replace(tzinfo=BKK) if good else None


def decide():
    try:
        gen, shown = live_page()
    except Exception as e:
        return 'yes', f"could not read the live page ({type(e).__name__}); building"
    age = (datetime.now(timezone.utc) - gen).total_seconds() / 60
    if age >= OLD:
        return 'yes', f"live page is {age:.0f} min old"
    try:
        newest = station_newest()
    except Exception as e:
        return 'no', f"live page is {age:.0f} min old; Air4Thai not reachable ({type(e).__name__}), waiting for the {OLD}-min rule"
    if newest and shown and newest > shown and age >= MIN_NEW:
        return 'yes', f"Air4Thai has {newest:%H:%M}, the page shows {shown:%H:%M}; page {age:.0f} min old"
    return 'no', f"live page is {age:.0f} min old and shows {shown:%H:%M} (Air4Thai newest {newest:%H:%M})" if newest and shown else f"live page is {age:.0f} min old"


if __name__ == '__main__':
    try:
        go, why = decide()
    except Exception as e:
        go, why = 'yes', f"gate error ({type(e).__name__}); building"
    print(why)
    print(f"go={go}")
