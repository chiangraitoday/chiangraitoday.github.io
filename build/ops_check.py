"""Quiet-failure checks, run after publishing (called at the end of fb_post.py, so the workflow needs no change). 19 Dec 2026.
1. LINE nearing its free monthly limit (80%).  2. A public alert that failed to send, on every channel or on one.  4. The city station not readable.  3. The data logs not saved for 3 hours.
Each sends one private Telegram note through notify.py. Never stops the run."""
import json, os, subprocess
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
D = lambda p: os.path.join(HERE, '..', 'data', p)
BKK = timezone(timedelta(hours=7))
DESK = 'desk Now tab, What runs by itself'


def line_quota(notify):
    s = json.load(open(D('line_stats.json')))
    used, lim, month = s.get('used'), s.get('limit'), s.get('month')
    if s.get('type') == 'limited' and used is not None and lim and used >= 0.8 * lim:
        notify(f'line80-{month}', 'LINE free limit', f'{used} of {lim} LINE messages used this month ({round(100 * used / lim)}%).',
               'Decide whether to buy LINE Basic, or let alerts stop on LINE when it runs out (Telegram keeps going).', 'desk Alerts tab')


def failed_alerts(notify):
    for ln in open(D('alerts_log.jsonl'), encoding='utf-8'):
        try: e = json.loads(ln)
        except Exception: continue
        ch = [k for k, v in (e.get('ch') or {}).items() if str(v).startswith('failed')]
        if e.get('status') != 'failed' and not ch: continue
        t = e.get('t', '')
        if t < (datetime.now(BKK) - timedelta(days=2)).isoformat()[:16]: continue      # only fresh failures
        notify(f"alertfail-{e.get('rule', '')}-{t}", 'Gate and air alerts', f"A {e.get('rule', 'public')} alert failed at {t[11:16]} {t[:10]} on {', '.join({'tg': 'Telegram', 'line': 'LINE', 'push': 'phone notifications'}.get(c, c) for c in ch) or 'every channel'}{'' if e.get('status') == 'failed' else '; the other channels got it'}.",
               'Tell Claude in the Chiang Rai Today chat; it reads the run log and fixes it.', 'GitHub Actions, the run at that time; ' + DESK)


def logs_saved(notify):
    o = json.load(open(os.path.join(HERE, 'obs.json')))
    newest = max(o['t'])                                    # newest measured hour in this build, like 2026-12-19T09:00
    try: saved = subprocess.run(['git', 'show', 'HEAD:data/hours.csv'], cwd=HERE, capture_output=True, text=True, timeout=20).stdout
    except Exception: return
    rows = [r.split(',')[0] for r in saved.strip().splitlines()[1:] if r]
    if not rows: return
    lag = (datetime.fromisoformat(newest) - datetime.fromisoformat(max(rows))).total_seconds() / 3600
    if lag >= 3:
        notify(f'logs-{newest[:10]}', 'Site build: data logs', f'The saved hour-by-hour log stops at {max(rows)[11:16]} {max(rows)[:10]}, {int(lag)} hours behind the station.',
               'Tell Claude in the Chiang Rai Today chat; the logs feed the forecast scores and cannot be rebuilt later.', "GitHub Actions, step 'Keep the forecast log'")


def station_grace(notify):
    """Air4Thai's certificate has run out and this build read it under the guarded grace (a4ssl.py, 29 Dec 2026): the owner hears once a day."""
    try: m = json.load(open(os.path.join(HERE, 'a4_grace.json')))
    except Exception: return
    notify(f'a4grace-{datetime.now(BKK):%Y-%m-%d}', 'City air station', f"Air4Thai's certificate ran out on {m['expired'][:10]}. The build is reading it anyway: day {m['day']} of {m['of']}. Its name and its signer are still checked; only the date is forgiven.",
           (f"Decide now: measured air stops again on {m['until'][:10]} unless Air4Thai renews. Say \"Check Air4Thai.\" in the Chiang Rai Today chat." if m['day'] >= m['of'] - 2 else
            f"Nothing today. It ends by itself the day Air4Thai renews. If they have not by {m['until'][:10]}, measured air stops again: then say \"Check Air4Thai.\" in the Chiang Rai Today chat."), "GitHub Actions log, step 'Fetch'; build/a4ssl.py")


def fires_gone(notify):
    """No fire list from NASA for over 12 hours (29 Dec 2026): the build no longer stops for it, so the owner hears here, once a day."""
    at = []
    for S in ('VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT'):
        try: at.append(datetime.fromisoformat(open(os.path.join(HERE, f'fat_{S}.txt')).read().strip().replace('Z', '+00:00')))
        except Exception: pass
    if not at or (datetime.now(timezone.utc) - min(at)).total_seconds() <= 12 * 3600: return
    notify(f'fires-{datetime.now(BKK):%Y-%m-%d}', 'Fire map', f"No fire list from NASA since {min(at).astimezone(BKK):%d %b %H:%M}. The page says there is no fire data; air and weather are not affected. It can also mean our NASA key has stopped working.",
           'Nothing if it comes back by itself. If it lasts a day, say "Check NASA fires." in the Chiang Rai Today chat.', "GitHub Actions log, step 'Fetch'; " + DESK)


def station_gone(notify):
    """Air4Thai not readable by this build (25 Dec 2026): the owner hears within the hour, before the followers do."""
    if os.path.exists(os.path.join(HERE, 'st.json')) or os.path.exists(os.path.join(HERE, 'obs.json')): return
    notify(f'station-{datetime.now(BKK):%Y-%m-%d}', 'City air station', 'This build could not read Air4Thai, so there is no measured air. If it goes on, air alerts stop, and followers are told after about 5 hours.',
           'Say "Check Air4Thai." in the Chiang Rai Today chat. On or after 29 Dec, look first at its certificate.', "GitHub Actions log, step 'Fetch'; " + DESK)


def run():
    from notify import notify
    for f in (line_quota, failed_alerts, logs_saved, station_gone, station_grace, fires_gone):
        try: f(notify)
        except Exception as e: print('ops check:', f.__name__, 'skipped,', type(e).__name__)


if __name__ == '__main__':
    run()
