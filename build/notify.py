"""Private Telegram notes to the owner when something breaks quietly (19 Dec 2026). Same chat as the evening trial (secret TG_ME).
Each note has the same shape as a row on the desk's "What runs by itself" list: what it is, what happened, what to do, where to look.
Each problem is sent once (a key per problem, kept in ../data/notify.json). Never prints the token or the chat id. Never stops the run."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, '..', 'data', 'notify.json')
BKK = timezone(timedelta(hours=7))


def _load():
    try: return json.load(open(STATE))
    except Exception: return {'sent': {}}


def notify(key, name, happened, todo, where=''):
    """Send once per key. name = the row name on the desk list (e.g. 'Daily Facebook post')."""
    st = _load(); sent = st.setdefault('sent', {})
    if key in sent: return False
    lines = [f'⚠️ Chiang Rai Today · {name}', f'What happened: {happened}', f'What to do: {todo}']
    if where: lines.append(f'Where to look: {where}')
    text = '\n'.join(lines)
    try:
        from alert import tg_token
        tok, me = tg_token(os.environ.get('TELEGRAM_TOKEN', '')), os.environ.get('TG_ME', '').strip()
    except Exception: tok, me = '', ''
    if os.environ.get('ALERT_DRY') == '1': print('notify (dry):', text.replace('\n', ' / ')); ok = True
    elif not tok or not me: print('notify: no token or chat, nothing sent:', name); return False
    else:
        try:
            req = urllib.request.Request(f'https://api.telegram.org/bot{tok}/sendMessage', data=json.dumps({'chat_id': me, 'text': text}).encode(),
                                         method='POST', headers={'Content-Type': 'application/json'})
            ok = bool(json.load(urllib.request.urlopen(req, timeout=20)).get('ok'))
        except Exception as e: print('notify: failed,', type(e).__name__); ok = False
    if ok:
        now = datetime.now(BKK)
        sent[key] = now.isoformat(timespec='minutes')
        cut = (now - timedelta(days=40)).isoformat()
        st['sent'] = {k: v for k, v in sent.items() if v >= cut}
        json.dump(st, open(STATE, 'w'), ensure_ascii=False)
        print('notify: sent:', name)
    return ok
