"""Run once by the owner in Terminal:  python3 tools/push_setup.py
Makes the key pair for phone notifications. The private key goes to the clipboard only: never to the screen, a file or the repo.
Writes the public key into site.json and the pass's fingerprint into tools/push_store.gs (both are safe to publish).
Running it again makes a new key: every phone would have to turn notifications on again. It asks first."""
import base64, hashlib, json, os, re, subprocess, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
c = json.load(open('site.json'))
if (c.get('push') or {}).get('key') and input('A key exists already. A new one turns notifications off on every phone. Type NEW to go on: ') != 'NEW': sys.exit('Nothing changed.')
pem = subprocess.run(['openssl', 'ecparam', '-name', 'prime256v1', '-genkey', '-noout'], capture_output=True, check=True).stdout
txt = subprocess.run(['openssl', 'ec', '-text', '-noout'], input=pem, capture_output=True, check=True).stdout.decode()
h = lambda name, end: bytes.fromhex(re.sub(r'[^0-9a-f]', '', re.search(name + r':\s*([0-9a-f:\s]+?)\n' + end, txt).group(1)))
priv, pub = h('priv', 'pub').lstrip(b'\0').rjust(32, b'\0'), h('pub', '(?:ASN1|NIST)')
assert len(priv) == 32 and len(pub) == 65 and pub[0] == 4
b = lambda x: base64.urlsafe_b64encode(x).decode().rstrip('=')
key = b(priv)
subprocess.run([os.environ.get('CLIP', 'pbcopy')], input=key.encode(), check=True)
c['push'] = {'on': False, 'key': b(pub), 'store': (c.get('push') or {}).get('store', '')}
json.dump(c, open('site.json', 'w'), ensure_ascii=False); open('site.json', 'a').write('\n')
f = hashlib.sha256(hashlib.sha256((key + ':list').encode()).hexdigest().encode()).hexdigest()
g = open('tools/push_store.gs', encoding='utf-8').read()
open('tools/push_store.gs', 'w', encoding='utf-8').write(re.sub(r"PASS_FINGERPRINT = '[^']*'", f"PASS_FINGERPRINT = '{f}'", g))
print('Done. The private key is on your clipboard. Paste it now into the GitHub secret named PUSH_KEY, then copy something else to clear it.')
