from where import W
import sys
import pickle,numpy as np,itertools,collections
from multiprocessing import Pool
from count import *
def data(f=W+'/full.pkl'):
    o=[x for x in pickle.load(open(f,'rb')) if 'err' not in x and x['score']>-1 and x['word']!='para']
    return o
def split(o):
    sp=sorted({x['spk'] for x in o});dev=set(sp[::2]);return [x for x in o if x['spk'] in dev],[x for x in o if x['spk'] not in dev]
G=[dict(band=b,win=w,prom=p,rise=r,lead=l) for b in((400,3500),(200,3500),(800,4500)) for w in(8,12,16) for p in(2,3,4,6,8) for r in(2,4,7) for l in(0,15)]
def run(a):
    g,o=a;return [closures(x,**g)[0] for x in o]
def bal(n,y): n=np.array(n);return (n[y]>=2).mean(),(n[~y]<=1).mean()
if __name__=='__main__':
    o=[x for x in data() if x['kind']!='init'];dev,te=split(o);y=np.array([x['kind']=='rr' for x in dev]);yt=np.array([x['kind']=='rr' for x in te])
    print('dev',len(dev),y.sum(),'test',len(te),yt.sum())
    with Pool(3) as p: R=p.map(run,[(g,dev) for g in G],chunksize=4)
    sc=[np.mean(bal(n,y)) for n in R]
    for i in np.argsort(sc)[::-1][:6]: print(round(sc[i],3),np.round(bal(R[i],y),3),G[i])
    g=G[int(np.argmax(sc))];n=run((g,te));print('TEST',np.round(bal(n,yt),3),np.mean(bal(n,yt)))
    for k in(True,False): print('rr' if k else 'r',sorted(collections.Counter(np.array(n)[yt==k].tolist()).items()))
