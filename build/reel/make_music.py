# The background music of the reels: a light, upbeat loop made from tones and noise, like the rest of the kit (nothing recorded or downloaded).
# 8 bars at 104 beats a minute (18.46 s), written to loop without a seam. Four plain chords in D major: D, A, B minor, G.
# Layers: a soft pad, a round bass, a kalimba-like pluck that walks the chord, a small melody, a soft kick and a shaker.
import numpy as np, os
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
SR=44100; BPM=104; BEAT=60/BPM; BARS=8; N=int(round(BARS*4*BEAT*SR)); rng=np.random.default_rng(29122026)
y=np.zeros((N,2),np.float32)
def hz(m): return 440*2**((m-69)/12)
def add(x,t,pan=0.0,g=1.0):                      # put a sound at second t; what runs past the end wraps to the start, so the loop has no seam
    a=int(round(t*SR))%N; l,r=np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4); idx=(a+np.arange(len(x)))%N
    np.add.at(y[:,0],idx,x*l*g); np.add.at(y[:,1],idx,x*r*g)
def env(n,a,d): t=np.arange(n)/SR; return np.minimum(1,t/a)*np.exp(-t/d)
def pluck(m,dur=1.1):                            # kalimba-like: a clear tone that dies quickly, with a little knock at the start
    n=int(dur*SR); t=np.arange(n)/SR; f=hz(m); x=np.sin(2*np.pi*f*t)+0.32*np.sin(2*np.pi*2*f*t)*np.exp(-t/0.12)+0.12*np.sin(2*np.pi*5.4*f*t)*np.exp(-t/0.03)
    return (x*env(n,0.004,0.32)).astype(np.float32)
def pad(ms,dur):
    n=int(dur*SR); t=np.arange(n)/SR; x=sum(np.sin(2*np.pi*hz(m)*t+rng.uniform(0,6))+0.25*np.sin(2*np.pi*hz(m)*2.003*t) for m in ms)/len(ms)
    e=np.minimum(1,t/0.5)*np.minimum(1,(dur-t)/0.6); return (x*e).astype(np.float32)
def bass(m,dur):
    n=int(dur*SR); t=np.arange(n)/SR; f=hz(m); x=np.sin(2*np.pi*f*t)+0.2*np.sin(2*np.pi*2*f*t); return (x*np.minimum(1,t/0.01)*np.exp(-t/0.5)*np.minimum(1,(dur-t)/0.03)).astype(np.float32)
def kick():
    n=int(0.28*SR); t=np.arange(n)/SR; f=48+70*np.exp(-t/0.035); return (np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/0.11)).astype(np.float32)
def shaker(l=0.07):
    n=int(l*SR); x=rng.standard_normal(n); x=sosfilt(butter(2,[5200/(SR/2),11000/(SR/2)],'band',output='sos'),x); t=np.arange(n)/SR; return (x*np.minimum(1,t/0.006)*np.exp(-t/0.022)).astype(np.float32)
CH=[(50,[62,66,69]),(45,[61,64,69]),(47,[62,66,71]),(43,[62,67,71])]*2          # root for the bass, three notes for the rest
ARP=[0,1,2,1,0,2,1,2]                                                             # the pluck walks the chord in eighth notes
MEL={0:[(0,78),(1.5,81),(3,78)],1:[(0,76),(2,73),(3,76)],2:[(0,78),(1.5,74),(2.5,78)],3:[(0,79),(1,78),(2,74)],
     4:[(0,81),(1.5,78),(3,81)],5:[(0,83),(2,81),(3,76)],6:[(0,78),(1,81),(2.5,78)],7:[(0,79),(1.5,78),(3,74)]}
for b,(root,ch) in enumerate(CH):
    t0=b*4*BEAT
    add(pad(ch,4*BEAT+0.5),t0,0,0.16)
    for bt,d in ((0,1.4),(1.5,0.5),(2,1.4),(3.5,0.5)): add(bass(root-12 if root>46 else root,d*BEAT),t0+bt*BEAT,0,0.34)
    for i,k in enumerate(ARP): add(pluck(ch[k]+(12 if i%4==3 else 0)),t0+i*BEAT/2,(-0.45 if i%2 else 0.45),0.20 if i%2 else 0.26)
    for bt,m in MEL[b]: add(pluck(m,1.6),t0+bt*BEAT,0.1,0.22); add(pluck(m,1.2),t0+bt*BEAT+0.75*BEAT,-0.5,0.07)     # the melody, with a quiet echo
    for bt in (0,2): add(kick(),t0+bt*BEAT,0,0.42)
    for i in range(8): add(shaker(),t0+i*BEAT/2+(0.012 if i%2 else 0),0.3,0.10 if i%2 else 0.05)
y/=np.abs(y).max(); y*=0.7
wavfile.write(os.path.join(os.path.dirname(os.path.abspath(__file__)),'kit','music_bed.wav'),SR,(y*32767).astype(np.int16)); print('music_bed', round(N/SR,2),'s, peak',round(float(np.abs(y).max()),2),'rms',round(float(np.sqrt((y**2).mean())),3))
