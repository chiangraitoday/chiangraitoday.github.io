"""Pictures from space for the next version of the first screen (2 Jan 2027). Writes build/space/: today's mist and cloud every 20 to 40
minutes from Himawari-9 (JMA) through NASA GIBS, as small white layers the page lays over our own clear picture of the ground, and the
newest whole-province photo (NOAA-20 or NOAA-21, early afternoon) for the smoke season. No key. Pictures already on the site are kept,
not fetched again. Nothing here may stop the build: on any trouble the page shows the clear ground, and says so."""
import os, io, json, math, time, datetime as dt, urllib.request, urllib.parse
os.chdir(os.path.dirname(os.path.abspath(__file__)))
T0, CAP = time.time(), 100                       # seconds for everything here
UA = {"User-Agent": "chiangraitoday.org community page"}
# the crop of the page's picture, Web Mercator; the same box as assets/space/base.jpg, night.jpg and prov.json
X0, X1, W, H = 99.35 * 111319.4908, 100.75 * 111319.4908, 864, 1032
merc = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2)) * 6378137
_lo, _hi = merc(18.991839736004355), merc(21.328039415477452)
Y1, Y0 = _hi - (_hi - _lo) * 1080 / 3840, _hi - (_hi - _lo) * 3660 / 3840
SLOTS = ['0720', '0740', '0800', '0820', '0900', '0940', '1020', '1100', '1200', '1300', '1400', '1500', '1600', '1700']   # Chiang Rai time


def ask(u, t=25):
    left = CAP - (time.time() - T0)
    if left < 4: return b''
    try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=min(t, left)).read()
    except Exception: return b''


def gibs(layer, when, w, h, fmt):
    q = dict(SERVICE='WMS', REQUEST='GetMap', VERSION='1.3.0', LAYERS=layer, CRS='EPSG:3857', BBOX=f'{X0},{Y0},{X1},{Y1}', WIDTH=w, HEIGHT=h, FORMAT=fmt, TIME=when)
    return ask('https://gibs.earthdata.nasa.gov/wms/epsg3857/best/wms.cgi?' + urllib.parse.urlencode(q))


def cosz(t, lat=20.1, lon=100.05):               # how high the sun stands (t in UTC)
    d = (t - dt.datetime(2000, 1, 1, 12)).total_seconds() / 86400; g = math.radians((357.529 + .98560028 * d) % 360); q = (280.459 + .98564736 * d) % 360
    L = math.radians(q + 1.915 * math.sin(g) + .02 * math.sin(2 * g)); e = math.radians(23.439); ra = math.atan2(math.cos(e) * math.sin(L), math.cos(L)); de = math.asin(math.sin(e) * math.sin(L))
    ha = math.radians(((18.697374558 + 24.06570982441908 * d) % 24) * 15 + lon) - ra; la = math.radians(lat)
    return math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(ha)


def layer(png, t):
    """The white part of one Himawari picture as a see-through layer, or None when the picture is empty or the sun is too low."""
    import numpy as np
    from PIL import Image, ImageFilter
    a = np.asarray(Image.open(io.BytesIO(png)).convert('L')).astype('float32')
    c = cosz(t)
    if c < .1 or a.max() < 12 or (a < 1).mean() > .2: return None
    r = a / 255 / c; g = min(float(np.percentile(r, 12)), .16)        # the ground; capped, or a fully clouded day would count as ground
    v = np.clip((r - g - .07) / .25, 0, 1); v = np.where(v > 0, .25 + .75 * v, 0) * np.clip(v / .06, 0, 1)
    al = Image.fromarray((v * 245).astype('uint8')).filter(ImageFilter.GaussianBlur(.8)).resize((W // 2, H // 2), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.6)).point(lambda x: x // 6 * 6)
    o = Image.new('RGBA', al.size, (255, 251, 246, 0)); o.putalpha(al); b = io.BytesIO(); o.save(b, 'WEBP', quality=60, alpha_quality=40); return b.getvalue()


def main():
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None); bk = now + dt.timedelta(hours=7); day = bk.strftime('%Y-%m-%d')
    os.makedirs('space', exist_ok=True)
    for f in os.listdir('space'): os.remove('space/' + f)
    site = json.load(open('../site.json'))['url']
    try: old = json.loads(ask(site + 'space/space.json', 15) or b'{}')
    except Exception: old = {}
    S = {'day': None, 'm': [], 'photo': None}
    for s in SLOTS:
        t = dt.datetime.strptime(day + s, '%Y-%m-%d%H%M') - dt.timedelta(hours=7)
        if (now - t).total_seconds() < 35 * 60: break                 # a picture is ready about half an hour later
        f = f'm{day[8:]}{s}.webp'; b = b''
        if old.get('day') == day and f in old.get('m', []): b = ask(site + 'space/' + f, 15)
        if b[8:12] != b'WEBP':
            p = gibs('Himawari_AHI_Band3_Red_Visible_1km', t.strftime('%Y-%m-%dT%H:%M:00Z'), 270, 322, 'image/png')
            b = (layer(p, t) if p[:4] == b'\x89PNG' else None) or b''
        if b: open('space/' + f, 'wb').write(b); S['m'].append(f); S['day'] = day
    # the day photo: today's from 15:00, else one of the two days before
    for k in ((0, 1, 2) if bk.hour >= 15 else (1, 2)):
        d = (bk.date() - dt.timedelta(days=k)).isoformat(); b = b''; f = f'photo{d[5:7]}{d[8:]}.jpg'
        if (old.get('photo') or {}).get('f') == f: b = ask(site + 'space/' + f, 15)
        if b[:2] != b'\xff\xd8':
            b = b''
            for L in ('VIIRS_NOAA20_CorrectedReflectance_TrueColor', 'VIIRS_NOAA21_CorrectedReflectance_TrueColor'):
                p = gibs(L, d, W, H, 'image/jpeg')
                if p[:2] != b'\xff\xd8': continue
                import numpy as np; from PIL import Image
                if (np.asarray(Image.open(io.BytesIO(p)).convert('L')) < 6).mean() < .02: b = p; break      # no gap between two passes
        if b: open('space/' + f, 'wb').write(b); S['photo'] = {'f': f, 'day': d}; break
    json.dump(S, open('space/space.json', 'w')); print('space pictures:', len(S['m']), 'for', S['day'], '| day photo', S['photo'] and S['photo']['day'], '| seconds', round(time.time() - T0))


if __name__ == '__main__':
    try: main()
    except Exception as e: print('space pictures skipped:', type(e).__name__, e)
