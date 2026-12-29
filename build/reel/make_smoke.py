# Two more kit sounds for unhealthy air (28 Dec 2026): a low held tone that grows with the smoke, and a soft deep note for the moment the air crosses into a worse colour.
# Kept apart from make_kit.py so the approved sounds in kit/ are not remade.
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.io import wavfile
SR=44100; rng=np.random.default_rng(21)
def sos(kind,f,order=2): return butter(order,np.array(f)/(SR/2),btype=kind,output='sos')
def slow(n,rate,lo,hi):
    k=max(4,int(n/SR*rate)+3); x=np.interp(np.linspace(0,k-1,n),np.arange(k),rng.random(k)); x=sosfiltfilt(sos('low',max(rate*1.5,0.2)),x); x=(x-x.min())/(np.ptp(x)+1e-9); return lo+(hi-lo)*x
def save(name,x,peak):
    x=x/np.abs(x).max()*peak; wavfile.write(f'kit/{name}.wav',SR,(x*32767).astype(np.int16)); print(name,round(len(x)/SR,1),'s')
def loopable(x,fade=1.0):
    f=int(fade*SR); a=np.linspace(0,1,f)[:,None]; y=x[:-f].copy(); y[:f]=y[:f]*a+x[-f:]*(1-a); return y
n=13*SR; t=np.arange(n)/SR
def drone(det):                                   # D and A, low but with enough upper partials to be heard on a phone speaker
    y=0
    for f,a in ((146.8,1.0),(220.0,0.7),(293.7,0.45),(440.0,0.2),(587.3,0.1)):
        y=y+a*np.sin(2*np.pi*f*(1+det)*t+rng.uniform(0,6))*slow(n,0.25,0.6,1.0)
    air=sosfilt(sos('band',[180,520]),rng.standard_normal(n))*0.25*slow(n,0.3,0.4,1.0)   # heavy air under the tone
    return y+air
save('smoke_tone',loopable(np.stack([drone(0.0),drone(0.0025)],1)),0.5)
def note(f):                                      # a soft, deep, struck note: felt more than heard, nothing like an alarm
    L=int(2.4*SR); u=np.arange(L)/SR
    y=sum(a*np.sin(2*np.pi*f*k*u)*np.exp(-u/(d)) for k,a,d in ((1,1.0,0.9),(2,0.5,0.6),(3,0.22,0.35),(4.2,0.08,0.2)))
    y*=np.minimum(u/0.012,1); return np.stack([y,np.roll(y,int(0.003*SR))],1)
for i,f in enumerate((293.7,246.9,196.0)): save(f'smoke_note{i+1}',note(f),0.6)
