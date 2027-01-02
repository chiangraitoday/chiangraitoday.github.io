"""The ground from space under each map card: a cloud-free composite of NASA HLS pictures (S30 and L30), in plain lon/lat so it lies exactly under the card's own map.
Run by hand, a few times a year: python3 make.py OUTDIR. Writes one jpg per map and ground.json (where each picture sits in the map's own units)."""
import sys,json,math,urllib.request,urllib.parse,datetime as dt,concurrent.futures as F,io
import numpy as np
from PIL import Image
W0=99.31;K8=math.cos(math.radians(19.8))
NB=json.load(open('nbmap.json'))
LL={'57t':(99.823467,19.909217),'73t':(99.883842,20.427325),'o68':(100.4025,20.2575)}
def fit(pairs):      # x=a*lon+b, y=c*lat+d from known points
    L=np.array([[p[0],1] for p,_ in pairs]);X=np.array([q[0] for _,q in pairs]);a=np.linalg.lstsq(L,X,rcond=None)[0];L=np.array([[p[1],1] for p,_ in pairs]);Y=np.array([q[1] for _,q in pairs]);c=np.linalg.lstsq(L,Y,rcond=None)[0]
    e=max(max(abs(a[0]*p[0]+a[1]-q[0]),abs(c[0]*p[1]+c[1]-q[1])) for p,q in pairs);print('fit error',round(float(e),2));return a,c
am=fit([(LL[k],NB['am']['st'][k]) for k in LL]+[((99.8309632,19.9071489),(157.0,162.3)),((99.6172222,20.1663889),(100.6,89.7))])
tb=fit([((99.8309632,19.9071489),(235.9,154.2)),((99.8418735,19.9233952),(242.5,143.6)),((99.8791495,19.9542835),(265.2,123.7)),((99.8943462,20.0449472),(274.5,65.1)),((99.7627085,19.8232669),(194.4,208.4)),((99.7430214,19.8530809),(182.4,189.1))])
lin=lambda l0,l1,a0,a1,w,h:((w/(l1-l0),-l0*w/(l1-l0)),(-h/(a1-a0),a1*h/(a1-a0)))
# name: (units, view w, view h, bleed left/right, bleed up, bleed down, picture width, quality)
MAPS={'fire':(lin(97.5,102,18.5,21.5,705,500),705,500,40,150,150,1300,58),
 'kok':(lin(99.31,100.18,19.845,20.305,705,395),705,395,40,150,170,1300,62),
 'am':(am,360,NB['am']['h'],40,50,60,1200,60),'tb':(tb,360,NB['tb']['h'],40,60,60,1400,62)}
def get(layer,d,bb,w,h):
    q=dict(SERVICE='WMS',REQUEST='GetMap',VERSION='1.1.1',LAYERS=layer,STYLES='',SRS='EPSG:4326',BBOX=','.join(f'{v:.6f}' for v in bb),WIDTH=w,HEIGHT=h,FORMAT='image/png',TIME=d)
    for _ in range(3):
        try: return urllib.request.urlopen('https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?'+urllib.parse.urlencode(q),timeout=90).read()
        except Exception: pass
    return b''
out=sys.argv[1];J={}
for n,((a,c),w,h,bx,bu,bd,pw,q) in MAPS.items():
    x0,x1,y0,y1=-bx,w+bx,-bu,h+bd;bb=((x0-a[1])/a[0],(y1-c[1])/c[0],(x1-a[1])/a[0],(y0-c[1])/c[0]);ph=round(pw*(y1-y0)/(x1-x0))
    jobs=[(L,(dt.date(2026,11,10)+dt.timedelta(i)).isoformat()) for L in('HLS_S30_Nadir_BRDF_Adjusted_Reflectance','HLS_L30_Nadir_BRDF_Adjusted_Reflectance') for i in range(54)]
    with F.ThreadPoolExecutor(8) as e: R=list(e.map(lambda j:get(j[0],j[1],bb,pw,ph),jobs))
    S=[]
    for r in R:
        try: im=np.array(Image.open(io.BytesIO(r)).convert('RGBA'))
        except Exception: continue
        k=im[...,3]>0
        if k.mean()>.01: v=im[...,:3].astype(np.float32);v[~k]=np.nan;S.append(v)
    # the darkest third per pixel is free of cloud and haze; done in strips to save memory
    P=np.zeros((ph,pw,3),np.float32);nn=np.zeros((ph,pw),int)
    for y in range(0,ph,200):
        A=np.stack([s[y:y+200] for s in S]);L=A.sum(-1);L[np.isnan(L)]=1e9;o=np.argsort(L,0);m=(L<1e8).sum(0);i=np.minimum((m*(.1 if n=='fire' else .25)).astype(int),np.maximum(m-1,0));P[y:y+200]=np.nan_to_num(np.take_along_axis(A,np.take_along_axis(o,i[None],0)[...,None],0)[0]);nn[y:y+200]=m
    print(n,[round(v,3) for v in bb],(pw,ph),len(S),'pictures; holes %.4f'%(nn==0).mean());Image.fromarray((P*1.15).clip(0,255).astype(np.uint8)).save(f'{out}/g_{n}.jpg',quality=q,optimize=True,progressive=True);J[n]=[x0,y0,x1-x0,y1-y0]
json.dump(J,open(f'{out}/ground.json','w'))
