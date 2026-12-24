"""One set of rules for the city station's hourly readings (24 Dec 2026, after the second Fable check). Used by the page, the gate and the alerts,
so all three always see the same readings. clean() drops what cannot be a reading:
  - text that is not a number, below 0, 1000 or more, or stamped more than an hour ahead of now
  - a zero when the last good reading was 5 or more, however many follow (no zero in 1,843 real hours, Oct to Dec 2026)
  - a fall of more than 80% to under 5 within 6 hours of real dust (25 or more), until three low readings in a row say so (rain can clear the air)
  - one wild hour (over 250 and over 3 times the last good one) until the next hour agrees
  - a value repeated for 12 hours (24 when it is under 10): everything after its first hour. The longest real run, Oct to Dec 2026: 7 hours."""
from datetime import datetime, timedelta


def num(v):
    try: x = float(v)
    except (TypeError, ValueError): return None
    return x if 0 <= x < 1000 else None


def clean(h, now=None):
    """h: {'YYYY-MM-DDTHH:00': value}. now: Bangkok clock without a zone. Returns the same shape, only believable readings."""
    P = lambda k: datetime.fromisoformat(k[:16])
    r = {}
    for k, v in h.items():
        x = num(v)
        try: t = P(k)
        except ValueError: continue
        if x is not None and not (now and t > now + timedelta(hours=1)): r[k] = x
    ks = sorted(r); out = {}; good = None
    for i, k in enumerate(ks):
        v = r[k]; t = P(k)
        if v == 0 and good and good[1] >= 5: continue
        if good and t - good[0] <= timedelta(hours=6) and good[1] >= 25 and v < 5 and v < .2 * good[1]:
            run = [r[x] for x in ks[max(0, i - 2):i + 1]]
            if not (len(run) == 3 and all(0 < x < 5 for x in run)): continue
        if v > 250 and good and t - good[0] <= timedelta(hours=6) and v > 3 * good[1]:
            nx = r[ks[i + 1]] if i + 1 < len(ks) and P(ks[i + 1]) - t <= timedelta(hours=2) else None
            if nx is None or nx < 100: continue
        out[k] = v; good = (t, v)
    ks = sorted(out)
    if ks:
        n = 1
        while n < len(ks) and out[ks[-1 - n]] == out[ks[-1]]: n += 1
        if n >= (12 if out[ks[-1]] >= 10 else 24):
            for k in ks[len(ks) - n + 1:]: del out[k]
    return out
