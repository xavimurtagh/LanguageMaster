from where import W
import numpy as np
from scipy.signal import butter,sosfiltfilt,find_peaks
SOS={}
def env(x,band,win):
    if band not in SOS: SOS[band]=butter(4,band,'band',fs=16000,output='sos')
    y=sosfiltfilt(SOS[band],x);n=int(win*16);w=np.hanning(n+2)[1:-1];w/=w.sum()
    return 10*np.log10(np.convolve(y*y,w,'same')[::8]+1e-8)   # 0.5 ms steps
def closures(tok,band=(400,3500),win=12,prom=4,rise=6,lead=10,edge=8):
    """A closure: energy falls by `prom` dB and comes back, with a rise of `rise` dB within 12 ms (the release)."""
    e=env(tok['x'],band,win);a=int((tok['a']*1000-lead)*2);b=int((tok['b']*1000+lead)*2)
    a=max(a,0);s=e[a:b]
    if len(s)<20: return 0,[],e
    pk,_=find_peaks(-s,prominence=prom,distance=edge*2)
    q=e[a:b+60];out=[p for p in pk if q[p:p+40].max()-s[p]>=prom and np.max(q[p+8:p+40]-q[p:p+32])>=rise]
    return len(out),[(a+p)/2000 for p in out],e
def feats(tok):
    n,t,e=closures(tok);a=int(tok['a']*2000);b=int(tok['b']*2000);s=e[a:b]
    v=min(e[max(0,a-20):a+20].max(),e[b-20:b+20].max());f=[(b-a)/2]
    f+=[(s<v-d).sum()/2 for d in(3,6,10,15)]+[v-s.min()]
    for p in(2,4,7): f.append(closures(tok,prom=p,rise=p)[0])
    for w in(8,): f+= [closures(tok,win=w,prom=p,rise=p)[0] for p in(3,6)]
    h=env(tok['x'],(2500,7500),12)[a:b];f+=[h.max()-h.min(),h.mean()-s.mean()]
    f.append(1000*(t[-1]-t[0]) if n>1 else 0)
    return f
