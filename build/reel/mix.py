# Builds the soundtrack of a reel from the sound kit (kit/*.ogg) and the recipe (recipe.json). Every sound was generated from noise and tones
# on 28-29 Dec 2026 (nothing recorded or downloaded, so there is no licence to check); the owner approved them by ear.
# mix(states, seconds, out): states = [(video_second, {"sun":deg, "rising":bool, "wind":km/h, "rain":0|1|2, "storm":bool, "pm":ug})...]
import json, numpy as np, os
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
SR=44100; HERE=os.path.dirname(os.path.abspath(__file__)); R=json.load(open(os.path.join(HERE,'recipe.json')))
FFMPEG=None; _C={}
def ffmpeg():
    global FFMPEG
    if not FFMPEG:
        import shutil
        FFMPEG=shutil.which('ffmpeg')
        if not FFMPEG: import imageio_ffmpeg; FFMPEG=imageio_ffmpeg.get_ffmpeg_exe()
    return FFMPEG
def load(name):                                             # the kit is kept as .ogg (small enough for the repo); decoded once a run
    if name not in _C:
        import subprocess,tempfile
        tmp=os.path.join(tempfile.gettempdir(),'crkit_'+name+'.wav'); subprocess.run([ffmpeg(),'-y','-loglevel','error','-i',os.path.join(HERE,'kit',name+'.ogg'),'-ar',str(SR),'-ac','2',tmp],check=True)
        sr,x=wavfile.read(tmp); assert sr==SR; _C[name]=x.astype(np.float32)/32768
    return _C[name]
def ramp(v,a,b): return float(np.clip((v-a)/(b-a),0,1)) if b!=a else float(v>=b)
def tri(v,lo,peak,hi): return max(0.0,min((v-lo)/(peak-lo),(hi-v)/(hi-peak)))
def gains(s):
    t=R['time_of_day']; g={}
    g['night']=(1-ramp(s['sun'],t['night']['full_below'],t['night']['gone_above']))*t['night']['gain']
    g['day']=ramp(s['sun'],t['day']['gone_below'],t['day']['full_above'])*t['day']['gain']
    g['dawn']=(tri(s['sun'],t['dawn'].get('from',-8),t['dawn']['peak_at'],t['dawn'].get('to',14)) if s['rising'] else 0)*t['dawn']['gain']
    g['dusk']=(tri(s['sun'],-8,t['dusk']['peak_at'],10) if not s['rising'] else 0)*t['dusk']['gain']
    w=R['wind']; g['wind_light']=ramp(s['wind'],w['light']['from'],w['light']['full'])*(1-0.6*ramp(s['wind'],w['strong']['from'],w['strong']['full']))*w['light']['gain']
    g['wind_strong']=ramp(s['wind'],w['strong']['from'],w['strong']['full'])*w['strong']['gain']
    r=R['rain']; g['rain_light']=(r['light']['gain'] if s['rain']==1 else 0.3*r['light']['gain'] if s['rain']==2 else 0); g['rain_heavy']=r['heavy']['gain'] if s['rain']==2 else 0
    if s['rain']:
        for k,q in r['quietens'].items(): g[k]*=q
    return g
def mix(states,seconds,out,music=True):
    n=int(seconds*SR); tv=np.arange(n)/SR; ts=np.array([s[0] for s in states]); G=[gains(s[1]) for s in states]
    k=int(R['master']['smooth_s']*SR); win=np.hanning(k); win/=win.sum()
    y=np.zeros((n,2),np.float32); used={}
    for name in G[0]:
        g=np.interp(tv,ts,[x[name] for x in G]); g=np.convolve(np.pad(g,(k//2,k-k//2-1),mode='edge'),win,'valid')
        lg=next((v.get('lingers_s') for v in R['time_of_day'].values() if isinstance(v,dict) and v.get('file')==name),None)
        if lg:                                               # a sound that lingers: it fades out slowly after its moment has passed (a short dawn in a time-lapse)
            d=np.exp(-1/(lg*SR)); o=np.empty_like(g); c=0.0
            for i in range(0,len(g),64): c=max(float(g[i:i+64].max()),c*d**64); o[i:i+64]=c
            g=np.convolve(np.pad(o,(k//2,k-k//2-1),mode='edge'),win,'valid')
        if g.max()<0.01: continue
        x=load(name); x=np.tile(x,(n//len(x)+2,1)); off=(sum(name.encode())%7)*SR//3   # the same starting point in each loop every time, so a reel can be made again exactly
        y+=x[off:off+n]*g[:,None].astype(np.float32); used[name]=round(float(g.max()),2)
    th=R['thunder']; x=load(th['file']); last=-9
    for i,(t,s) in enumerate(states):                      # one clap soon after each storm hour begins
        if s['storm'] and s['rain'] and t-last>=th['one_each_seconds']:
            a=int((t+0.15)*SR); L=min(len(x),n-a)
            if L>0: y[a:a+L]+=x[:L]*th['gain']; last=t; used['thunder']=used.get('thunder',0)+1
    mu=R.get('music')
    if mu and music:                                        # the background music: one loop under everything, from its first beat; added before the smoke muffling, so thick air dulls it too
        x=load(mu['file']); x=np.tile(x,(n//len(x)+2,1)); y+=x[:n]*mu['gain']; used['music']=mu['gain']
    ro=R.get('rooster')
    if ro and ro.get('on'):                                 # one crow at first light
        for i in range(1,len(states)):
            p,c=states[i-1][1],states[i][1]
            if c['rising'] and c['sun']>-8 and (p['sun']<=-8 or not p['rising']) and not c['rain']:
                x2=load(ro['file']); a0=int(states[i][0]*SR); L=min(len(x2),n-a0)
                if L>0: y[a0:a0+L]+=x2[:L]*ro['gain']; used['rooster']=round(states[i][0],2)
                break
    sm=R['smoke']; m=np.interp(tv,ts,[ramp(s[1]['pm'],sm['starts'],sm['full']) for s in states]); m=np.convolve(np.pad(m,(k//2,k-k//2-1),mode='edge'),win,'valid')*sm.get('most',1)
    if m.max()>0.02:                                        # muffle: fade from the clear mix to a low-passed copy
        dull=sosfilt(butter(4,sm['cutoff_full_hz']/(SR/2),output='sos'),y,axis=0); y=y*(1-m[:,None])+dull*m[:,None]; y*=(1-sm['quieter_by']*m)[:,None]; used['muffle']=round(float(m.max()),2)
    st=R.get('smoke_tone')
    if st:                                                  # unhealthy air has a sound of its own: a low held tone, added after the muffling so it stays clear
        g=np.interp(tv,ts,[ramp(s[1]['pm'],st['from'],st['full']) for s in states]); g=np.convolve(np.pad(g,(k//2,k-k//2-1),mode='edge'),win,'valid')*st['gain']
        if g.max()>0.01: x=load(st['file']); x=np.tile(x,(n//len(x)+2,1)); y+=x[:n]*g[:,None].astype(np.float32); used['smoke_tone']=round(float(g.max()),2)
    sn=R.get('smoke_note')
    if sn:
        for i in range(1,len(states)):
            for j,lim in enumerate(sn['at_pm']):
                if states[i-1][1]['pm']<lim<=states[i][1]['pm']:
                    x=load(sn['files'][j]); a0=int(states[i][0]*SR); L=min(len(x),n-a0)
                    if L>0: y[a0:a0+L]+=x[:L]*sn['gain']; used.setdefault('smoke_notes',[]).append(round(states[i][0],1))
    fi,fo=int(R['master']['fade_in_s']*SR),int(R['master']['fade_out_s']*SR); y[:fi]*=np.linspace(0,1,fi)[:,None]; y[-fo:]*=np.linspace(1,0,fo)[:,None]
    pk=np.abs(y).max(); y=np.tanh(y/max(pk,1e-6)*1.4)/np.tanh(1.4)*R['master']['peak']        # gentle limiter, then to the set peak
    wavfile.write(out,SR,(y*32767).astype(np.int16)); return used
def sun(t_ms,lat=19.91,lon=99.83):                         # height of the sun in degrees, and whether it is rising
    def el(t):
        d=t/86400000.0-10957.5; g=np.radians((357.529+0.98560028*d)%360); q=(280.459+0.98564736*d)%360; L=np.radians(q+1.915*np.sin(g)+0.020*np.sin(2*g))
        e=np.radians(23.439-0.00000036*d); ra=np.arctan2(np.cos(e)*np.sin(L),np.cos(L)); dec=np.arcsin(np.sin(e)*np.sin(L))
        gmst=(18.697374558+24.06570982441908*d)%24; ha=np.radians(gmst*15+lon)-ra; la=np.radians(lat)
        return float(np.degrees(np.arcsin(np.sin(la)*np.sin(dec)+np.cos(la)*np.cos(dec)*np.cos(ha))))
    a=el(t_ms); return a,el(t_ms+600000)>a
if __name__=='__main__':
    import datetime
    for h in (0,5,6,7,12,17,18,19): 
        t=datetime.datetime(2026,12,29,h,30,tzinfo=datetime.timezone(datetime.timedelta(hours=7))).timestamp()*1000; a,r=sun(t); print(h,round(a,1),'rising' if r else 'setting',{k:round(v,2) for k,v in gains(dict(sun=a,rising=r,wind=6,rain=0,storm=False,pm=20)).items() if v>0.01})
