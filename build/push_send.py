"""Phone notifications from the site itself (step 74, 24 Dec 2026). Same alerts and same words as Telegram; no monthly limit and no outside company.
Off until site.json has "push": {"on": true, "key": <public key>, "store": <address of the subscriber list>}. With "on": false only test phones (opened with ?push=1) see it.
Who gets them: phones that turned it on. tools/push_store.gs (the owner's Google Apps Script) keeps one delivery code per phone and its language, nothing else.
Secret PUSH_KEY: the private key made by tools/push_setup.py. The pass to read the list is worked out from it, so there is one secret only.
Called by alert.py, kok_alert.py and eq_alert.py after their own sends. PUSH_TEST=1 sends one test notification. PUSH_DRY=1 prints instead.
Codes a phone maker reports as gone (404 or 410) are deleted from the list. Never prints a code or the key. Never stops the run."""
import hashlib, json, os, subprocess, sys, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
HOSTS = ('fcm.googleapis.com', 'updates.push.services.mozilla.com', 'web.push.apple.com')      # exact, or a subdomain of the endings below
ENDS = ('.push.services.mozilla.com', '.push.apple.com', '.notify.windows.com')
MAIL = 'mailto:chiangraitoday.org@gmail.com'


def cfg(): return json.load(open(os.path.join(HERE, '..', 'site.json'))).get('push') or {}


def token(key): return hashlib.sha256((key + ':list').encode()).hexdigest()


def good(s):
    try:
        u = urllib.parse.urlsplit(s['endpoint'])
        return u.scheme == 'https' and u.port in (None, 443) and (u.hostname in HOSTS or u.hostname.endswith(ENDS)) and bool(s['keys']['p256dh']) and bool(s['keys']['auth'])
    except Exception: return False


def store(url, body):
    q = urllib.request.Request(url, data=json.dumps(body).encode(), method='POST', headers={'Content-Type': 'text/plain'})
    return json.load(urllib.request.urlopen(q, timeout=40))


def sender():
    """pywebpush, installed only when there is something to send."""
    try: import pywebpush
    except ImportError:
        d = '/tmp/pushlib'
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--target', d, 'pywebpush==2.0.3'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        sys.path.insert(0, d)
        import pywebpush
    return pywebpush


def send(kind, en, th, url='https://chiangraitoday.org/?from=push', hours=3, post=None):
    """en and th: (title, text). Returns 'sent N', 'none' or 'off'. hours: a phone that is off this long misses it, since old air news is no use."""
    try:
        c, key = cfg(), os.environ.get('PUSH_KEY', '').strip()
        if os.environ.get('PUSH_DRY') == '1': print('push (dry):', kind, en, th); return 'dry'
        if not c.get('store') or not c.get('key') or not key: return 'off'
        subs = [s for s in store(c['store'], {'op': 'list', 'token': token(key)}).get('subs', []) if good(s)]
        if not subs: print('push: nobody has it on'); return 'none'
        lib = sender(); post = post or lib.webpush
        from concurrent.futures import ThreadPoolExecutor
        def one(s):
            t, b = th if s.get('lang') == 'th' else en
            try:
                post({'endpoint': s['endpoint'], 'keys': s['keys']}, data=json.dumps({'k': kind, 't': t, 'b': b, 'u': url}, ensure_ascii=False).encode(),
                     vapid_private_key=key, vapid_claims={'sub': MAIL}, ttl=int(hours * 3600), headers={'urgency': 'high'}, timeout=15)
                return 'sent'
            except lib.WebPushException as x:
                return 'gone' if getattr(x.response, 'status_code', 0) in (404, 410) else f"failed {getattr(x.response, 'status_code', '?')}"
            except Exception as x: return 'failed ' + type(x).__name__
        with ThreadPoolExecutor(12) as ex: res = list(ex.map(one, subs))
        gone = [s['endpoint'] for s, r in zip(subs, res) if r == 'gone']
        if gone: store(c['store'], {'op': 'drop', 'token': token(key), 'endpoints': gone})
        print('push:', kind, {r: res.count(r) for r in sorted(set(res))})
        if 'sent' not in res and len(gone) < len(subs):
            from notify import notify
            from datetime import datetime
            notify(f"push-{datetime.now():%Y-%m-%d}", 'Phone notifications', 'No phone notification went out today. LINE and Telegram are separate and not affected.', 'Say "Check the phone notifications." in the Chiang Rai Today chat.', "GitHub Actions log, line 'push'")
        return f"sent {res.count('sent')}"
    except Exception as x:
        print('push: skipped,', type(x).__name__); return 'failed'


def count(now=None):
    """Once a day: how many devices have it on, English and Thai, kept in ../data/push_stats.json for the desk. No codes are kept or printed."""
    from datetime import datetime, timedelta, timezone
    try:
        c, key = cfg(), os.environ.get('PUSH_KEY', '').strip()
        if not c.get('store') or not key: return
        p = os.path.join(HERE, '..', 'data', 'push_stats.json'); day = (now or datetime.now(timezone(timedelta(hours=7)))).strftime('%Y-%m-%d')
        try: st = json.load(open(p))
        except FileNotFoundError: st = {}
        if day in st: return
        r = store(c['store'], {'op': 'list', 'token': token(key)})
        if not r.get('ok'): print('push: count refused'); return
        s = [x for x in r['subs'] if good(x)]; th = sum(x.get('lang') == 'th' for x in s)
        st[day] = {'en': len(s) - th, 'th': th}; json.dump(st, open(p, 'w')); print('push: devices with it on', len(s))
    except Exception as x: print('push: count skipped,', type(x).__name__)


if __name__ == '__main__':
    if os.environ.get('PUSH_TEST') == '1':
        print('push test:', send('test', ('Test: notifications work', 'This is a test from Chiang Rai Today. Nothing has changed in the air.'), ('ทดสอบ: การแจ้งเตือนใช้งานได้', 'ข้อความทดสอบจากเชียงรายวันนี้ คุณภาพอากาศไม่ได้เปลี่ยนแปลง')))
