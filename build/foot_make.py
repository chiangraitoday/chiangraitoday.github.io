"""The foot of the new front page: the whole province at night, as a map (2 Jan 2027, the owner: the old crop did not read as Chiang Rai). In the units of the 18-district map:
the clear-day ground (g_am.jpg) in moonlight, the land outside dark, the rivers (OpenStreetMap), the real city lights (NASA Black Marble 2016). Also writes the outline of the province into ground.json.
Run by hand from build/: python3 foot_make.py"""
import json,re,io,math,urllib.request,urllib.parse
import numpy as np
from PIL import Image,ImageFilter,ImageDraw
from shapely.geometry import Polygon
from shapely.ops import unary_union
A='../assets/space/';J=json.load(open(A+'ground.json'));s=open('../_site/index.html',encoding='utf-8').read();m=json.JSONDecoder().raw_decode(s[s.index('"nb":{')+5:])[0]['map']['am']
P=[]
for d in m['d'].values():
    for r in re.split(r'(?=M)',d):
        q=[float(x) for x in re.findall(r'-?[\d.]+',r)]
        if len(q)>=8:P.append(Polygon(list(zip(q[::2],q[1::2]))).buffer(.9))
u=unary_union(P);u=max(u.geoms,key=lambda g:g.area) if hasattr(u,'geoms') else u
u=Polygon(u.exterior).buffer(-.9);u=max(u.geoms,key=lambda g:g.area) if hasattr(u,'geoms') else u;o=Polygon(u.simplify(.35).exterior)
J['out']='M'+'L'.join('%.1f %.1f'%p for p in o.exterior.coords[:-1])+'Z'
x0,y0,w,h=J['box']['am'];pw=1000;k=pw/w;ph=round(h*k)
b=np.asarray(Image.open(A+'g_am.jpg').convert('RGB').resize((pw,ph),Image.LANCZOS)).astype(float)/255
Q=[(99.823467,19.909217,155,161.7),(99.883842,20.427325,171,16.6),(100.4025,20.2575,307.7,64.1)];a=(Q[2][2]-Q[0][2])/(Q[2][0]-Q[0][0]);c=(Q[1][3]-Q[0][3])/(Q[1][1]-Q[0][1])
lon=lambda x:Q[0][0]+(x-Q[0][2])/a;lat=lambda y:Q[0][1]+(y-Q[0][3])/c
q=dict(SERVICE='WMS',REQUEST='GetMap',VERSION='1.1.1',LAYERS='VIIRS_Black_Marble',STYLES='',SRS='EPSG:4326',BBOX=f'{lon(x0)},{lat(y0+h)},{lon(x0+w)},{lat(y0)}',WIDTH=pw,HEIGHT=ph,FORMAT='image/png',TIME='2016-01-01')
l=np.asarray(Image.open(io.BytesIO(urllib.request.urlopen('https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?'+urllib.parse.urlencode(q),timeout=120).read())).convert('RGB').filter(ImageFilter.GaussianBlur(1.8))).astype(float)/255
S=lambda z,r:np.asarray(Image.fromarray((z*255).clip(0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float)/255
g=b@[.3,.59,.11];lo,hi=np.percentile(g,1),np.percentile(g,99.3);g=np.clip((g-lo)/(hi-lo),0,1);d=np.clip(g+(g-S(g,3))*.9,0,1)
M=(d**1.2)[...,None]*np.array([.36,.54,.66])+np.array([.014,.05,.09])+(b**1.15)*np.array([.20,.30,.20])*.75
R=Image.new('L',(pw*2,ph*2));D=ImageDraw.Draw(R)
for n,t in J['riv'].items():
    for z in t.split('M')[1:]:
        pts=[tuple(float(v) for v in e.split()) for e in z.split('L')];D.line([((X-x0)*k*2,(Y-y0)*k*2) for X,Y in pts],fill=255 if n=='mekong' else 210,width=7 if n=='mekong' else 4,joint='curve')
r=np.asarray(R.resize((pw,ph),Image.LANCZOS)).astype(float)/255;M=M+(r*.7+S(r,4)*.35)[...,None]*np.array([.50,.78,.95])
y=l@[.45,.45,.1];s2=np.clip((y-.17)/.70,0,1)
O=M*(1-.75*s2[...,None])+(s2**.95)[...,None]*np.array([1.,.80,.44])+(s2**3)[...,None]*np.array([0,.13,.30])+(S(s2,6)*.55+S(s2,20)*.7)[...,None]*np.array([1.,.55,.18])*.6
# outside the province the night is deep, and it ends in the color of the page
K=Image.new('L',(pw,ph));ImageDraw.Draw(K).polygon([((X-x0)*k,(Y-y0)*k) for X,Y in o.exterior.coords],fill=255);K=np.asarray(K).astype(float)/255;ink=np.array([11,27,38])/255
halo=S(K,26);out=(.10+.26*halo)[...,None];F=np.where(K[...,None]>.5,O,ink*(1-out)+O*out)
yy,xx=np.mgrid[0:ph,0:pw];e=np.minimum.reduce([xx/(pw*.07),(pw-xx)/(pw*.07),yy/(ph*.05),(ph-yy)/(ph*.05)]).clip(0,1)[...,None];F=np.where(K[...,None]>.5,F,ink*(1-e)+F*e)
Image.fromarray((F.clip(0,1)*255).astype('uint8')).save(A+'foot.jpg',quality=68,optimize=True,progressive=True);json.dump(J,open(A+'ground.json','w'));import os;print((pw,ph),os.path.getsize(A+'foot.jpg'),len(J['out']),o.bounds)
