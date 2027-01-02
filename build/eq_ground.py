"""The ground under the earthquake map: NASA Blue Marble (500 m), in the map's own units. Run by hand from build/: python3 eq_ground.py"""
import json,urllib.request,urllib.parse,io
from PIL import Image,ImageFilter
m=json.load(open('eqmap.json'));W,H,B=m['W'],m['H'],m['box'];print(W,H,B)
a,b,c,d=B;x0,x1,y0,y1=-40,W+40,-150,H+150
lon=lambda x:a+x/W*(b-a);lat=lambda y:d-y/H*(d-c)
pw=1050;ph=round(pw*(y1-y0)/(x1-x0))
q=dict(SERVICE='WMS',REQUEST='GetMap',VERSION='1.1.1',LAYERS='BlueMarble_ShadedRelief_Bathymetry',STYLES='',SRS='EPSG:4326',BBOX=f'{lon(x0)},{lat(y1)},{lon(x1)},{lat(y0)}',WIDTH=pw,HEIGHT=ph,FORMAT='image/png')
im=Image.open(io.BytesIO(urllib.request.urlopen('https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?'+urllib.parse.urlencode(q),timeout=120).read())).convert('RGB')
M=im.filter(ImageFilter.MedianFilter(9));im=Image.composite(M,im,im.convert('L').point(lambda v:255 if v>165 else 0).filter(ImageFilter.MaxFilter(5))).point(lambda v:min(255,int(v*1.35)))   # no white specks that read as quakes, and a little lighter
im.save('../assets/space/g_eq.jpg',quality=58,optimize=True,progressive=True)
J=json.load(open('../assets/space/ground.json'));J['box']['eq']=[x0,y0,x1-x0,y1-y0];json.dump(J,open('../assets/space/ground.json','w'))
import os;print(im.size,os.path.getsize('../assets/space/g_eq.jpg'))
