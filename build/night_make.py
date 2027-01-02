"""The night picture of the first screen (2 Jan 2027, the owner: the first one looked more like a night sky than a map): the clear-day ground of base.jpg in moonlight,
the rivers in their real course (OpenStreetMap) and the real city lights (NASA Black Marble 2016, lights.png in the same crop) on top. Run by hand: python3 night_make.py DIR osm.json"""
import numpy as np,sys,json,math
from PIL import Image,ImageFilter,ImageDraw
A=sys.argv[1];W,H=864,1032
b=np.asarray(Image.open(A+'base.jpg').convert('RGB')).astype(float)/255
l=np.asarray(Image.open(A+'lights.png').convert('RGB').filter(ImageFilter.GaussianBlur(1.3))).astype(float)/255
S=lambda a,r:np.asarray(Image.fromarray((a*255).clip(0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float)/255
g=b@[.3,.59,.11];lo,hi=np.percentile(g,1),np.percentile(g,99.3);g=np.clip((g-lo)/(hi-lo),0,1)
d=np.clip(g+(g-S(g,3))*.9,0,1)                    # the ridges a little crisper
m=(d**1.25)[...,None]*np.array([.33,.50,.62])+np.array([.012,.045,.085])+(b**1.15)*np.array([.20,.30,.20])*.75
mer=lambda a:math.log(math.tan(math.pi/4+a*math.pi/360));y1,y0=mer(21.328039415477452),mer(18.991839736004355)
px=lambda p:((p['lon']-99.35)/1.4*W*3,((y1-mer(p['lat']))/(y1-y0)*3840-1080)/2580*H*3)
r=Image.new('L',(W*3,H*3));D=ImageDraw.Draw(r)
big={'Mekong River','Mekong'}
for w in json.load(open(sys.argv[2]))['elements']:
    n=w['tags'].get('name:en') or w['tags'].get('name');P=[px(p) for p in w['geometry']]
    if (n in('Nam Mae Lao','Mae Lao','แม่ลาว')) and min(p['lon'] for p in w['geometry'])>=100: continue
    if n not in big|{'Kok River','Nam Mae Lao','Mae Lao','แม่ลาว','Ing River','Nam Mae Chan','Kham River','Mae Nam Kham','Mae Sai River','Ruak River'}: continue
    D.line(P,fill=255 if n in big else 190,width=10 if n in big else 5,joint='curve')
r=np.asarray(r.resize((W,H),Image.LANCZOS)).astype(float)/255
m=m+(r*.62+S(r,4)*.35)[...,None]*np.array([.50,.78,.95])
y=l@[.45,.45,.1];s=np.clip((y-.17)/.70,0,1)
o=m*(1-.75*s[...,None])+(s**.95)[...,None]*np.array([1.,.80,.44])+(s**3)[...,None]*np.array([.0,.13,.30])+(S(s,6)*.55+S(s,20)*.75)[...,None]*np.array([1.,.55,.18])*.62
Image.fromarray((o.clip(0,1)*255).astype('uint8')).save(A+'night.jpg',quality=70,optimize=True,progressive=True)
