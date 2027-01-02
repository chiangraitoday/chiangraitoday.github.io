"""The foot of the new front page on large screens: the same night map, with the land around the province to the left and the right (2 Jan 2027, the owner: it should run from edge to edge, as on the phone).
The province itself is foot.jpg (foot_make.py, run that first); the land around it is NASA Blue Marble (500 m) in moonlight with the real city lights (NASA Black Marble 2016).
Run by hand from build/: python3 foot_wide.py"""
import json,re,io,os,urllib.request,urllib.parse
import numpy as np
from PIL import Image,ImageFilter,ImageDraw
A='../assets/space/';J=json.load(open(A+'ground.json'));bx,by,bw,bh=J['box']['am']
x0,w=-560,1480;y0,h=by,bh;pw=2600;k=pw/w;ph=round(h*k)
Q=[(99.823467,19.909217,155,161.7),(99.883842,20.427325,171,16.6),(100.4025,20.2575,307.7,64.1)];a=(Q[2][2]-Q[0][2])/(Q[2][0]-Q[0][0]);c=(Q[1][3]-Q[0][3])/(Q[1][1]-Q[0][1])
lon=lambda x:Q[0][0]+(x-Q[0][2])/a;lat=lambda y:Q[0][1]+(y-Q[0][3])/c
def get(layer,t,f):
    q=dict(SERVICE='WMS',REQUEST='GetMap',VERSION='1.1.1',LAYERS=layer,STYLES='',SRS='EPSG:4326',BBOX=f'{lon(x0)},{lat(y0+h)},{lon(x0+w)},{lat(y0)}',WIDTH=pw,HEIGHT=ph,FORMAT=f)
    if t:q['TIME']=t
    return Image.open(io.BytesIO(urllib.request.urlopen('https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?'+urllib.parse.urlencode(q),timeout=180).read())).convert('RGB')
im=get('BlueMarble_ShadedRelief_Bathymetry',None,'image/png');M=im.filter(ImageFilter.MedianFilter(9));im=Image.composite(M,im,im.convert('L').point(lambda v:255 if v>165 else 0).filter(ImageFilter.MaxFilter(5)))
b=np.asarray(im).astype(float)/255;l=np.asarray(get('VIIRS_Black_Marble','2016-01-01','image/png').filter(ImageFilter.GaussianBlur(1.8))).astype(float)/255
S=lambda z,r:np.asarray(Image.fromarray((z*255).clip(0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float)/255
g=b@[.3,.59,.11];lo,hi=np.percentile(g,1),np.percentile(g,99.3);g=np.clip((g-lo)/(hi-lo),0,1);d=np.clip(g+(g-S(g,3))*1.2,0,1)
G=(d**1.1)[...,None]*np.array([.30,.46,.57])+np.array([.014,.05,.09])
y=l@[.45,.45,.1];s2=np.clip((y-.17)/.70,0,1)
O=G*(1-.75*s2[...,None])+(s2**.95)[...,None]*np.array([1.,.80,.44])+(s2**3)[...,None]*np.array([0,.13,.30])+(S(s2,6)*.55+S(s2,20)*.7)[...,None]*np.array([1.,.55,.18])*.6
ink=np.array([11,27,38])/255;out=.34;F=ink*(1-out)+O*out
# the province from foot.jpg, over the wide land
f=np.asarray(Image.open(A+'foot.jpg').convert('RGB').resize((round(bw*k),ph),Image.LANCZOS)).astype(float)/255;L=round((bx-x0)*k)
K=Image.new('L',(pw,ph));ImageDraw.Draw(K).polygon([((float(X)-x0)*k,(float(Y)-y0)*k) for X,Y in (p.split() for p in J['out'].strip('MZ').split('L'))],fill=255);K=np.asarray(K).astype(float)/255
halo=(S(K,40)*1.0).clip(0,1);P=F.copy();P[:,L:L+f.shape[1]]=f;F=F*(1+.25*halo[...,None]);F=np.where(K[...,None]>.5,P,F)
yy,xx=np.mgrid[0:ph,0:pw];e=np.minimum.reduce([yy/(ph*.09),(ph-yy)/(ph*.10)]).clip(0,1);e=(e*e*(3-2*e))[...,None];F=np.where(K[...,None]>.5,F,ink*(1-e)+F*e)
Image.fromarray((F.clip(0,1)*255).astype('uint8')).save(A+'foot_wide.jpg',quality=62,optimize=True,progressive=True);print((pw,ph),os.path.getsize(A+'foot_wide.jpg'))
