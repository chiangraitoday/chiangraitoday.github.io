"""Should this run build? Run by the workflow's gate job. Prints go=yes or go=no.
Judges two kinds of run: the Google outside timer's runs marked source=timer (tools/outside_timer.gs, every 10 minutes,
the real driver) and GitHub's own schedule runs (rarely fire). Pushes, manual runs and the timer's quake runs always build.
Builds when:
  1. the live page is 45 minutes old or more (the old rule, kept as the fallback), or
  2. Air4Thai already has a newer reading for the city station (57t) than the live page shows, in either feed, and the
     page is at least 15 minutes old (so a build that is still being published is not started twice):
       - the 24-hour feed (getAQI_JSON, the page's headline number; posts about 20 minutes after the hour), or
       - the hourly record (history API; at night often posts 50 to 60 minutes after the hour), or
  3. the live page was made from other code than the code here (code_id.py), and the page is at least 15 minutes old. GitHub keeps
     only one waiting run, so a timer run can take the place of a push that is still waiting; the push's code then goes out with
     the next slot instead of with the 45-minute rule (added 1 Jan 2027, after it happened that morning).
Rule 2 puts a new reading on the page soon after Air4Thai posts it, instead of whenever the 45-minute clock runs out.
If the live page cannot be read, it builds. If Air4Thai cannot be reached, only rule 1 applies. Never fails the job.
Added 16 Dec 2026; the 24-hour feed added 17 Dec, after the first night showed the hourly feed alone posts too late."""
import json, os, ssl, sys, urllib.request
import code_id
import a4ssl   # the one door to Air4Thai (see a4ssl.py)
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
    st = (D.get('st') or {}).get('time')                            # time of the 24-hour reading on the page
    f = lambda t: datetime.fromisoformat(t[:16]).replace(tzinfo=BKK) if t else None
    return gen, f(until), f(st), D.get('code')


def ctx():
    c = ssl.create_default_context()                                # verification stays on; le-chain.pem supplies the
    c.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN                # helper certificates Air4Thai's server leaves out
    c.load_verify_locations(os.path.join(HERE, 'le-chain.pem'))
    return c


def day_newest():
    """Time of the newest 24-hour reading for 57t in Air4Thai's app feed."""
    u = "https://air4thai.pcd.go.th/forappV2/getAQI_JSON.php"
    st = {s["stationID"]: s for s in json.load(a4ssl.urlopen(urllib.request.Request(u, headers=UA), timeout=40))["stations"]}
    last = st["57t"]["AQILast"]
    return datetime.fromisoformat(f'{last["date"]}T{last["time"][:5]}').replace(tzinfo=BKK)


def station_newest():
    today = datetime.now(BKK).date()
    u = ("https://air4thai.pcd.go.th/webV2/history/api/data.php?stationID=57t&param=PM25&type=hr"
         f"&stime=00&etime=23&sdate={today - timedelta(days=1)}&edate={today}")
    rows = json.load(a4ssl.urlopen(urllib.request.Request(u, headers=UA), timeout=30))["stations"][0]["data"]
    from readings import clean                                      # the same readings the page will show
    good = clean({r["DATETIMEDATA"][:16].replace(" ", "T"): r.get("PM25") for r in rows if r.get("DATETIMEDATA")}, datetime.now(BKK).replace(tzinfo=None))
    return datetime.fromisoformat(max(good)).replace(tzinfo=BKK) if good else None


def decide():
    try:
        gen, shown, shown_day, code = live_page()
    except Exception as e:
        return 'yes', f"could not read the live page ({type(e).__name__}); building"
    age = (datetime.now(timezone.utc) - gen).total_seconds() / 60
    if age >= OLD:
        return 'yes', f"live page is {age:.0f} min old"
    notes = [f"live page is {age:.0f} min old"]
    here = code_id.code_id()
    if code and here and code != here:                              # a page without the mark, or no git: the other rules decide
        if age >= MIN_NEW:
            return 'yes', f"the page was made from other code ({code}, here {here}); page {age:.0f} min old"
        notes.append(f"newer code here, waiting until the page is {MIN_NEW} min old")
    for name, fetch, have in (("24-hour", day_newest, shown_day), ("hourly", station_newest, shown)):
        try:
            newest = fetch()
        except Exception as e:
            notes.append(f"{name} feed not reachable ({type(e).__name__})"); continue
        if newest and have and newest > have:
            if age >= MIN_NEW:
                return 'yes', f"Air4Thai {name} feed has {newest:%H:%M}, the page shows {have:%H:%M}; page {age:.0f} min old"
            notes.append(f"{name} feed has {newest:%H:%M}, waiting until the page is {MIN_NEW} min old")
        elif newest and have:
            notes.append(f"{name}: page {have:%H:%M}, Air4Thai {newest:%H:%M}")
    return 'no', "; ".join(notes)


if __name__ == '__main__':
    try:
        go, why = decide()
    except Exception as e:
        go, why = 'yes', f"gate error ({type(e).__name__}); building"
    print(why)
    print(f"go={go}")
