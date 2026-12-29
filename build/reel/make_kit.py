# Chiang Rai Today sound kit: every sound is made here from noise and tones, so there is no licence to check.
# Run: python3 make_kit.py   -> kit/*.wav (stereo, 44.1 kHz, loops that join without a click)
import numpy as np, json
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.io import wavfile
SR=44100; rng=np.random.default_rng(7)
def sos(kind,f,order=2): return butter(order,np.array(f)/(SR/2),btype=kind,output='sos')
def noise(n,colour='white'):
    x=rng.standard_normal(n)
    if colour=='white': return x
    X=np.fft.rfft(x); f=np.fft.rfftfreq(n,1/SR); f[0]=f[1]
    X/= (f**0.5 if colour=='pink' else f)          # pink: -3 dB/octave, brown: -6
    y=np.fft.irfft(X,n); return y/np.abs(y).max()
def slow(n,rate,lo=0.0,hi=1.0):                     # a smooth random curve that changes about `rate` times a second
    k=max(4,int(n/SR*rate)+3); pts=rng.random(k); x=np.interp(np.linspace(0,k-1,n),np.arange(k),pts)
    x=sosfiltfilt(sos('low',max(rate*1.5,0.2)),x); x=(x-x.min())/(np.ptp(x)+1e-9); return lo+(hi-lo)*x
def loopable(x,fade=1.0):                           # crossfade the tail into the head so the loop has no seam
    f=int(fade*SR); a=np.linspace(0,1,f)[:,None] if x.ndim==2 else np.linspace(0,1,f)
    y=x[:-f].copy(); y[:f]=y[:f]*a+x[-f:]*(1-a); return y
def stereo(l,r=None): return np.stack([l,l if r is None else r],1)
def norm(x,peak): return x/np.abs(x).max()*peak
def save(name,x,peak=0.7):
    x=norm(x,peak); wavfile.write(f'kit/{name}.wav',SR,(x*32767).astype(np.int16)); print(name,round(len(x)/SR,1),'s')
def env(n,a,d):                                     # attack and decay in seconds
    t=np.arange(n)/SR; return np.minimum(t/a,1)*np.exp(-np.maximum(t-a,0)/d)
D=13                                                # seconds made; one second is used up by the loop join

def wind(strength):
    n=D*SR; out=[]
    for ch in range(2):
        x=noise(n,'pink'); lo=sosfilt(sos('band',[90,500]),x); mid=sosfilt(sos('band',[350,1400]),x); hi=sosfilt(sos('band',[1200,4500]),x)
        g=slow(n,0.35,0.25,1.0)**(1.6 if strength>0.5 else 1.1)           # gusts
        y=lo*(0.9+0.3*g)+mid*g*(0.55+0.5*strength)+hi*g*g*(0.12+0.5*strength)
        out.append(y*(0.55+0.45*g))
    return loopable(stereo(*out))
def rain(heavy):
    n=D*SR; out=[]
    for ch in range(2):
        hiss=sosfilt(sos('band',[1800,9500]),noise(n)); body=sosfilt(sos('band',[250,1200]),noise(n,'pink'))
        drops=np.zeros(n); k=int((90 if heavy else 28)*D)                 # single drops on leaves and roofs
        pos=rng.integers(0,n-2000,k); amp=rng.random(k)**3
        for p,a in zip(pos,amp):
            L=int(rng.uniform(0.004,0.02)*SR); f=rng.uniform(1500,6500); t=np.arange(L)/SR
            drops[p:p+L]+=a*np.sin(2*np.pi*f*t)*np.exp(-t/(L/SR/4))
        y=hiss*(0.55 if heavy else 0.28)*(0.85+0.15*slow(n,0.5))+body*(0.5 if heavy else 0.08)+drops*(0.5 if heavy else 0.75)
        out.append(y)
    return loopable(stereo(*out))
def thunder():
    n=7*SR; t=np.arange(n)/SR
    rumble=sosfilt(sos('low',140,4),noise(n,'brown'))*env(n,0.25,2.2)*(0.6+0.4*slow(n,5))
    roll=sosfilt(sos('band',[60,380]),noise(n,'pink'))*env(n,0.08,1.1)*(0.5+0.5*slow(n,9))
    crack=sosfilt(sos('band',[300,3500]),noise(n))*env(n,0.004,0.12)*0.5
    x=rumble*1.0+roll*0.7+crack; x[-SR:]*=np.linspace(1,0,SR)
    return stereo(x,np.roll(x,int(0.006*SR)))
def crickets(density=1.0):
    n=D*SR; t=np.arange(n)/SR; out=np.zeros((n,2))
    for i in range(int(7*density)):
        f=rng.uniform(3900,5200); pr=rng.uniform(26,34); period=rng.uniform(0.45,0.9); ph=rng.uniform(0,period); pan=rng.random()
        chirp=((t+ph)%period)<3.2/pr                                       # three quick pulses, then a rest
        pulse=np.clip(np.sin(2*np.pi*pr*(t+ph)),0,1)**2
        y=np.sin(2*np.pi*f*t+0.3*np.sin(2*np.pi*pr*t))*pulse*chirp*rng.uniform(0.3,1.0)*slow(n,0.2,0.5,1.0)
        out[:,0]+=y*(1-pan); out[:,1]+=y*pan
    bed=sosfilt(sos('band',[5500,9000]),noise(n))*0.05                     # the far-off shimmer of many insects
    out+=bed[:,None]; return loopable(out)
def birds(density=1.0):
    n=D*SR; out=np.zeros((n,2))
    def note(f0,f1,dur,wob=0):
        L=int(dur*SR); t=np.arange(L)/SR; f=f0+(f1-f0)*(t/dur)**rng.uniform(0.6,1.6)+wob*np.sin(2*np.pi*rng.uniform(18,40)*t)
        ph=2*np.pi*np.cumsum(f)/SR; return (np.sin(ph)+0.25*np.sin(2*ph))*np.sin(np.pi*t/dur)**1.5
    songs=[lambda:[(rng.uniform(2800,3400),rng.uniform(3800,4600),0.09,0)]*int(rng.integers(2,5)),            # rising tweets
           lambda:[(4800,3600,0.12,250),(3600,4400,0.08,0),(4400,3200,0.16,200)],                                # a three-note phrase
           lambda:[(rng.uniform(2200,2500),rng.uniform(2000,2300),0.22,60)]*2,                                   # two low coos
           lambda:[(5200,5600,0.05,0)]*int(rng.integers(4,9))]                                                   # a quick trill
    k=int(16*density)
    for _ in range(k):
        s=songs[int(rng.integers(0,len(songs)))](); p=int(rng.uniform(0.2,D-2.2)*SR); pan=rng.random(); a=rng.uniform(0.15,1.0)**1.5; dist=rng.uniform(0.3,1)
        for f0,f1,dur,wob in s:
            y=note(f0,f1,dur,wob)*a
            if dist<0.6: y=sosfilt(sos('low',3500),y)                       # far birds lose their top
            out[p:p+len(y),0]+=y*(1-pan); out[p:p+len(y),1]+=y*pan; p+=len(y)+int(rng.uniform(0.02,0.09)*SR)
    return loopable(out)
def air():                                                                   # the quiet of a town by day: low, soft, almost nothing
    n=D*SR; l=sosfilt(sos('low',420,2),noise(n,'brown'))*(0.7+0.3*slow(n,0.2)); r=sosfilt(sos('low',420,2),noise(n,'brown'))*(0.7+0.3*slow(n,0.2))
    return loopable(stereo(l,r))

save('wind_light',wind(0.2),0.5); save('wind_strong',wind(0.9),0.8)
save('rain_light',rain(False),0.5); save('rain_heavy',rain(True),0.8); save('thunder',thunder(),0.95)
save('night',crickets(1.0),0.35); save('dusk',crickets(0.6)*0.8+np.pad(birds(0.3),((0,0),(0,0)))*0.25,0.35)
save('dawn',birds(2.4),0.75); save('day',air()*1.0+birds(0.25)*0.12,0.3)
