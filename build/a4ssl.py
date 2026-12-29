"""One door to Air4Thai for every script (29 Dec 2026, the owner's decision after Air4Thai let its certificate run out that afternoon).

Normal days: exactly as before. Checking is on; le-chain.pem supplies the two Let's Encrypt certificates Air4Thai's server leaves out.

When Air4Thai's certificate has run out, and only then, the readings are still accepted for a short time, inside these guard rails:
  1. Only this one site (HOST). Every other address keeps full checking.
  2. Only one fault is forgiven: the date. The certificate must still carry Air4Thai's name and still be signed, through the chain,
     by a root this machine trusts. A wrong name, an unknown signer, a self-signed or a not-yet-valid certificate is refused as before.
     (The date is forgiven for the whole chain, so a helper certificate that had also run out would pass too; ours run to 2028 and 2032.)
     A redirect to anywhere is refused while the grace is in use.
  3. Only for GRACE_DAYS after the day it ran out. After that the read fails again, as it did before this file existed.
  4. Full checking is tried first on every call, so the day Air4Thai renews, the grace is no longer used. Nothing to switch back.
  5. Each use is printed in the build log and written to a4_grace.json, and ops_check.py tells the owner once a day while it lasts.
  6. The numbers are still checked as numbers where the page reads them (readings.py; st_fetch.py drops values under 0 or over 1000).
What this does not protect against: someone who holds the private key of Air4Thai's expired certificate and sits on the network path.
That is Air4Thai itself, or a thief of its key, who could have done the same before the certificate ran out.

Test: python3 a4ssl_test.py (makes its own certificates; needs: pip install cryptography)."""
import json, os, ssl, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
HOST = 'air4thai.pcd.go.th'
GRACE_DAYS = 10
MARK = os.path.join(HERE, 'a4_grace.json')
NO_CHECK_TIME = 0x200000      # OpenSSL's X509_V_FLAG_NO_CHECK_TIME: skip the date test, keep every other test
EXPIRED = 10                  # OpenSSL's X509_V_ERR_CERT_HAS_EXPIRED


def strict():
    c = ssl.create_default_context()
    c.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN    # the helpers in le-chain.pem are not trusted by themselves: the chain must end at a root
    c.load_verify_locations(os.path.join(HERE, 'le-chain.pem'))
    return c


class _Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None      # a redirect then ends as an error, which every caller treats as a failed read


def judge(cert, now=None, days=GRACE_DAYS):
    """Looks at the certificate the server really showed on this connection. Raises when a guard rail says no."""
    if not cert or 'notAfter' not in cert: raise ssl.SSLError('air4thai: could not read its certificate; not accepted')
    ts = lambda k: datetime.fromtimestamp(ssl.cert_time_to_seconds(cert[k]), timezone.utc)
    now = now or datetime.now(timezone.utc); end = ts('notAfter'); late = now - end
    if ts('notBefore') > now: raise ssl.SSLError('air4thai: certificate is not valid yet; not accepted')
    if late <= timedelta(0): raise ssl.SSLError('air4thai: its own certificate is in date, so something else in the chain ran out; not accepted')
    if late > timedelta(days=days): raise ssl.SSLError(f'air4thai: certificate ran out {end:%Y-%m-%d}, more than {days} days ago; not accepted')
    day = late.days + 1
    try: json.dump({'expired': end.isoformat(timespec='minutes'), 'day': day, 'of': days, 'until': (end + timedelta(days=days)).isoformat(timespec='minutes')}, open(MARK, 'w'))
    except Exception: pass
    print(f'air4thai: certificate ran out {end:%Y-%m-%d %H:%M} UTC; read anyway, day {day} of {days} (name and signer still checked)')


def urlopen(req, timeout=40, host=HOST, base=strict, now=None, days=GRACE_DAYS):
    """urllib.request.urlopen for Air4Thai. host, base, now and days are for the test only."""
    u = urllib.parse.urlsplit(req.full_url if hasattr(req, 'full_url') else req)
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=base())
    except urllib.error.URLError as e:
        r = getattr(e, 'reason', None)
        if not (u.scheme == 'https' and u.hostname == host and isinstance(r, ssl.SSLCertVerificationError) and r.verify_code == EXPIRED): raise
    c = base(); c.verify_flags |= NO_CHECK_TIME           # the date test is skipped; the name and the signer are still checked in the handshake
    if not (c.check_hostname and c.verify_mode == ssl.CERT_REQUIRED): raise ssl.SSLError('air4thai: checking was not on; not accepted')
    resp = urllib.request.build_opener(urllib.request.HTTPSHandler(context=c), _Stay).open(req, timeout=timeout)   # no redirects here: the grace is for this address and this certificate only
    try:
        if urllib.parse.urlsplit(resp.geturl()).hostname != host: raise ssl.SSLError('air4thai: the answer came from another address; not accepted')
        judge(resp.fp.raw._sock.getpeercert(), now, days)   # the very connection the answer comes over, before a byte of the answer is used
    except Exception as e:
        resp.close(); raise e if isinstance(e, ssl.SSLError) else ssl.SSLError(f'air4thai: could not inspect its certificate ({type(e).__name__}); not accepted')
    return resp
