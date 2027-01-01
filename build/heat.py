"""Heat index by the hour, for the Heat lane of "Best time outside" (1 Jan 2027).
Temperature and humidity together, in the shade with a light wind: in full sun it feels hotter. This is the US National Weather Service's
equation (wpc.ncep.noaa.gov, heat index equation) with its two corrections, not Open-Meteo's "apparent temperature", because Thailand's warning
levels are set for the heat index: 42.0 to 51.9 C is "danger" (Department of Health, anamai.moph.go.th). The lane's lower steps, 27 and 33, are
from news reports of the same scale; an older table on tmd.go.th has 27, 32 and 41.
Also here: the window rule of that card for the pictures (card_post.py, dawn_post.py). The page has the same rule in tpl.html, cleanWin: change both.
Test: python3 heat.py"""
import math
UV_RED, HI_RED, AIR_GIVE = 8, 42, 5


def hard(uv, hi):
    """1: sun to stay out of (UV 8 and up, rounded as the sun card shows it). 2: heat at "danger". 0: neither, or not known."""
    return 1 if uv is not None and math.floor(uv + .5) >= UV_RED else 2 if hi is not None and hi >= HI_RED else 0


def window(pm, hrd, a, b, step):
    """(start hour, mean PM2.5, why it moved) or None. The cleanest three hours starting a to b; when a red sun or heat hour is in them, the cleanest
    three without one, if that gives up less than 5 ug/m3 (the card's own "about the same") and does not turn the advice into "short and easy only" or worse. pm, hrd: 24 values a day."""
    def pick(ok):
        r = None
        for s in range(a, b + 1):
            v = pm[s:s + 3]
            if len(v) < 3 or any(x is None for x in v) or not ok(s): continue
            m = sum(v) / 3
            if r is None or m < r[1] - 0.05: r = (s, m)
        return r
    p = pick(lambda s: True)
    if p is None: return None
    why = [h for h in hrd[p[0]:p[0] + 3] if h]
    q = pick(lambda s: not any(hrd[s:s + 3])) if why else None
    return (q[0], q[1], min(why)) if q and step(q[1]) <= max(2, step(p[1])) and q[1] - p[1] < AIR_GIVE else (p[0], p[1], 0)


def index(t, r):
    if t is None or r is None: return None
    f = t * 9 / 5 + 32; s = .5 * (f + 61 + (f - 68) * 1.2 + r * .094)
    if (s + f) / 2 >= 80:
        s = (-42.379 + 2.04901523 * f + 10.14333127 * r - .22475541 * f * r - .00683783 * f * f - .05481717 * r * r
             + .00122874 * f * f * r + .00085282 * f * r * r - .00000199 * f * f * r * r)
        if r < 13 and 80 <= f <= 112: s -= (13 - r) / 4 * ((17 - abs(f - 95)) / 17) ** .5
        elif r > 85 and 80 <= f <= 87: s += (r - 85) / 10 * (87 - f) / 5
    else: s = (s + f) / 2
    return round((s - 32) * 5 / 9, 1)


def row(ts, rs):
    return [index(t, r) for t, r in zip(ts, rs)] if rs else None


if __name__ == '__main__':      # the weather service's own chart, in F: temperature, humidity, heat index
    for f, r, want in ((80, 40, 80), (90, 50, 95), (90, 70, 105), (96, 50, 108), (100, 40, 109), (104, 40, 119), (86, 90, 105)):
        got = index((f - 32) * 5 / 9, r) * 9 / 5 + 32; print('ok ' if abs(got - want) <= 1.3 else 'BAD', f, r, 'chart', want, 'here', round(got, 1))
