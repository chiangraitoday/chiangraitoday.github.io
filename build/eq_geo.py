"""Shared by the earthquake scripts: the map box, and distance and compass direction from Chiang Rai city."""
import math
BOX = (94.6, 103.6, 16.2, 24.4)          # west, east, south, north: Mandalay to Luang Prabang
CITY = (19.91, 99.83)
def km(la, lo, a=CITY[0], b=CITY[1]):
    p = math.radians; x = math.sin(p(la - a) / 2) ** 2 + math.cos(p(a)) * math.cos(p(la)) * math.sin(p(lo - b) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(x))
def compass(la, lo):
    """0 north, 1 north-east ... 7 north-west: where the quake lies, seen from the city."""
    y = math.sin(math.radians(lo - CITY[1])) * math.cos(math.radians(la))
    x = math.cos(math.radians(CITY[0])) * math.sin(math.radians(la)) - math.sin(math.radians(CITY[0])) * math.cos(math.radians(la)) * math.cos(math.radians(lo - CITY[1]))
    return round(((math.degrees(math.atan2(y, x)) + 360) % 360) / 45) % 8
inbox = lambda la, lo: BOX[0] <= lo <= BOX[1] and BOX[2] <= la <= BOX[3]
