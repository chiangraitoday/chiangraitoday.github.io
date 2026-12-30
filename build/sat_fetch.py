"""The day's photo of the region from space (NASA Worldview snapshot, NOAA-20 satellite, or NOAA-21 when NOAA-20 has no picture that day, true colour, no key). Writes sat.jpg and sat.json.
The satellite passes in the early afternoon and the photo is ready a few hours later, so before 14:00 this uses yesterday's.
From 14:00 it asks NASA for a thumbnail of today each run and switches once the thumbnail is filled in. In between it reuses the photo the site already shows.
If nothing works the switch is left off the page and the build carries on."""
import json, os, struct, zlib, urllib.request, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
U = "https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={d}&BBOX=18.5,97.5,21.5,102&CRS=EPSG:4326&LAYERS={L}&FORMAT=image/{f}&WIDTH={w}&HEIGHT={h}"   # the same box as the fire map
now = datetime.datetime.now(datetime.timezone.utc); bk = now + datetime.timedelta(hours=7)

# A cap on the whole script (30 Dec 2026): if NASA's picture service hangs instead of refusing, the tries below could add up to about 18 minutes
# of the job's 30. After CAP seconds nothing more is asked; the photo is then kept or left off, as when nothing works.
import time
T0, CAP = time.time(), 150

def get(u):
    for i in range(2):
        left = CAP - (time.time() - T0)
        if left < 5: break
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "chiangraitoday.org community page"}), timeout=min(45, left)).read()
        except Exception: pass
    return b''

def cover(png):
    """Share of the thumbnail that holds a picture (not empty, not black). None if it cannot be read."""
    try:
        if png[:8] != b'\x89PNG\r\n\x1a\n': return None
        i, idat, w = 8, b'', 0
        while i < len(png):
            n, t = struct.unpack('>I4s', png[i:i + 8]); d = png[i + 8:i + 8 + n]; i += 12 + n
            if t == b'IHDR': w, h, bd, ct = struct.unpack('>IIBB', d[:10])
            elif t == b'IDAT': idat += d
        if bd != 8 or ct not in (2, 6): return None
        bpp = 4 if ct == 6 else 3; raw = zlib.decompress(idat); prev = bytearray(w * bpp); full = 0
        for y in range(h):
            f = raw[y * (w * bpp + 1)]; row = bytearray(raw[y * (w * bpp + 1) + 1:(y + 1) * (w * bpp + 1)])
            for x in range(len(row)):
                a = row[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
                if f == 1: row[x] = (row[x] + a) & 255
                elif f == 2: row[x] = (row[x] + b) & 255
                elif f == 3: row[x] = (row[x] + (a + b) // 2) & 255
                elif f == 4:
                    p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    row[x] = (row[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            for x in range(0, len(row), bpp):
                if (bpp == 3 or row[x + 3] > 0) and row[x] + row[x + 1] + row[x + 2] > 24: full += 1
            prev = row
        return full / (w * h)
    except Exception: return None

SATS = ('VIIRS_NOAA20_CorrectedReflectance_TrueColor', 'VIIRS_NOAA21_CorrectedReflectance_TrueColor')
ok_jpg = lambda b: b[:2] == b'\xff\xd8' and len(b) > 20000
old = None
try:
    s = open('live.html', encoding='utf-8').read(); old = json.JSONDecoder().raw_decode(s[s.index('const D=') + 8:])[0].get('sat')
    site = json.load(open('../site.json'))['url']
except Exception: site = None
days = [(bk.date() - datetime.timedelta(days=k)).isoformat() for k in ((0, 1, 2) if bk.hour >= 14 else (1, 2))]
done = None
for d in days:
    if old and old.get('day') == d and site:
        j = get(site + 'sat.jpg')
        if ok_jpg(j): open('sat.jpg', 'wb').write(j); done = d; print('satellite photo kept from the site:', d); break
    for L in SATS:   # NOAA-20 first; NOAA-21 flies the same camera 50 minutes apart, used when NOAA-20 has no picture that day
        c = cover(get(U.format(d=d, L=L, f='png', w=47, h=33)))
        if c is not None and c >= 0.97:
            j = get(U.format(d=d, L=L, f='jpeg', w=1058, h=750))
            if ok_jpg(j): open('sat.jpg', 'wb').write(j); done = d; print('satellite photo fetched for', d, 'from', L.split('_')[1]); break
        else: print('satellite photo for', d, 'from', L.split('_')[1], 'not ready' if c is not None else 'could not be checked')
    if done: break
if done: json.dump({"day": done, "at": done + "T06:30+00:00"}, open('sat.json', 'w'))   # the pass is at about 13:30 Thai time
else:
    for f in ('sat.jpg', 'sat.json'):
        if os.path.exists(f): os.remove(f)
    print('satellite photo not available')
