"""Tests a4ssl.py against a small local server with home-made certificates. Run: python3 a4ssl_test.py (needs: pip install cryptography).
Not part of the hourly build."""
import http.server, json, os, ssl, sys, tempfile, threading, urllib.request
from datetime import datetime, timedelta, timezone
import a4ssl
os.environ['NO_PROXY'] = os.environ['no_proxy'] = 'localhost,127.0.0.1'
T = tempfile.mkdtemp(); now = datetime.now(timezone.utc); KEYS = {}
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
def make(n, cn, signer, a, b, is_ca):
    k = ec.generate_private_key(ec.SECP256R1()); nm = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)]); sk, sn = KEYS.get(signer, (k, nm))
    c = x509.CertificateBuilder().subject_name(nm).issuer_name(sn).public_key(k.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now + timedelta(days=a)).not_valid_after(now + timedelta(days=b))
    c = c.add_extension(x509.BasicConstraints(ca=is_ca, path_length=None), critical=True)
    c = c.add_extension(x509.SubjectKeyIdentifier.from_public_key(k.public_key()), critical=False).add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(sk.public_key()), critical=False)
    if is_ca: c = c.add_extension(x509.KeyUsage(True, False, False, False, False, True, True, False, False), critical=True)
    if not is_ca: c = c.add_extension(x509.SubjectAlternativeName([x509.DNSName(cn)]), critical=False)
    KEYS[n] = (k, nm); open(os.path.join(T, n + '.pem'), 'wb').write(c.sign(sk, hashes.SHA256()).public_bytes(serialization.Encoding.PEM))
    open(os.path.join(T, n + '.key'), 'wb').write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
def ca(n): make(n, n, n, -60, 60, True)
def leaf(n, signer, name, a, b): make(n, name, signer, a, b, False)
ca('good'); ca('stranger')
CASES = {'valid': ('good', 'localhost', -5, 5), 'ran out 2 days ago': ('good', 'localhost', -30, -2), 'ran out 12 days ago': ('good', 'localhost', -40, -12),
         'ran out, wrong name': ('good', 'elsewhere.test', -30, -2), 'ran out, unknown signer': ('stranger', 'localhost', -30, -2), 'not valid yet': ('good', 'localhost', 2, 9)}
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        if s.path == '/away': s.send_response(302); s.send_header('Location', 'https://localhost:%d/x' % AWAY[0]); s.end_headers(); return
        s.send_response(200); s.end_headers(); s.wfile.write(b'{"ok":1}')
    def log_message(s, *a): pass
def base():
    c = ssl.create_default_context(); c.load_verify_locations(os.path.join(T, 'good.pem')); return c
a4ssl.MARK = os.path.join(T, 'mark.json'); bad = 0; AWAY = [0]
def check(what, ok):
    global bad; bad += not ok; print(('ok   ' if ok else 'WRONG'), what)
for i, (k, (signer, name, a, b)) in enumerate(CASES.items()):
    n = f'c{i}'; leaf(n, signer, name, a, b)
    srv = http.server.HTTPServer(('127.0.0.1', 0), H); sc = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); sc.load_cert_chain(os.path.join(T, n + '.pem'), os.path.join(T, n + '.key'))
    srv.handle_error = lambda *a: None   # a refused visitor hanging up is the point of the test, not news
    srv.socket = sc.wrap_socket(srv.socket, server_side=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'https://localhost:{srv.server_address[1]}/x'
    if os.path.exists(a4ssl.MARK): os.remove(a4ssl.MARK)
    try: plain = json.load(urllib.request.urlopen(url, timeout=10, context=base())).get('ok') == 1
    except Exception: plain = False
    try: got = json.load(a4ssl.urlopen(urllib.request.Request(url), timeout=10, host='localhost', base=base)).get('ok') == 1; why = ''
    except Exception as e: got = False; why = str(getattr(e, 'reason', e))[:70]
    mark = os.path.exists(a4ssl.MARK)
    want = {'valid': (True, True, False), 'ran out 2 days ago': (False, True, True)}.get(k, (False, False, False))
    check(f'{k}: full checking {"reads" if plain else "refuses"}, the door {"reads" if got else "refuses"}{", grace noted" if mark else ""}{" (" + why + ")" if why else ""}', (plain, got, mark) == want)
    if k == 'ran out 2 days ago':
        try: a4ssl.urlopen(urllib.request.Request(url), timeout=10, host='air4thai.pcd.go.th', base=base); other = True
        except Exception: other = False
        check('ran out 2 days ago, but not the Air4Thai address: refused', not other)
        AWAY[0] = srv.server_address[1]
        try: a4ssl.urlopen(urllib.request.Request(url.replace('/x', '/away')), timeout=10, host='localhost', base=base); red = True
        except Exception: red = False
        check('ran out 2 days ago and it redirects: refused', not red)
        m = json.load(open(a4ssl.MARK)); check(f'grace note says day {m["day"]} of {m["of"]}', m['day'] == 3 and m['of'] == 10)
    srv.shutdown()
print('a4ssl test:', 'all right' if not bad else f'{bad} WRONG'); sys.exit(1 if bad else 0)
