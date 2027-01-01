from where import W
import pickle,zlib,numpy as np
from multiprocessing import Pool
import parselmouth
from count import closures
from sklearn.model_selection import GroupKFold
def f0(x):
    try:
        p=parselmouth.Sound(np.pad(x['x'],1600).astype('float64'),16000).to_pitch(0.005,60,400).selected_array['frequency'];p=p[p>0]
        return float(np.median(p)) if len(p)>3 else 150.
    except Exception: return 150.
# A Hann window two pitch periods long cancels the beat of the voice exactly.
G=[dict(k=k,lo=lo,prom=p,lead=l) for k in(1.5,2,2.4) for lo in(10,12,16) for p in(1,1.5,2,3,4,6) for l in(0,15)]
def cnt(x,g,f): return closures(x,win=max(g['lo'],g['k']*1000/f),prom=g['prom'],rise=min(2,g['prom']),lead=g['lead'])[0]
def allg(x):
    f=f0(x);return f,[cnt(x,g,f) for g in G],closures(x,win=12,prom=4,rise=2,lead=0)[0]
if __name__=='__main__':
    o=[x for x in pickle.load(open(W+'/full2.pkl','rb')) if x['score']>-1 and x['word']!='para' and x['kind']!='init']
    en=pickle.load(open(W+'/en.pkl','rb'));tts=pickle.load(open(W+'/tts.pkl','rb'))
    with Pool(4) as p: R=p.map(allg,o,chunksize=20);E=p.map(allg,en,chunksize=20);Q=p.map(allg,tts)
    y=np.array([x['kind']=='rr' for x in o]);g=np.array([zlib.crc32(repr(x['spk']).encode()) for x in o]);C=np.array([r[1] for r in R]);F=np.array([r[0] for r in R]);old=np.array([r[2] for r in R])
    l=np.log([(x['wr']+1e-4)/(x['wt']+1e-4) for x in o]);T=1.6084831;pe=np.array([x['pe'] for x in o])
    b=lambda p,i:((p[i]&y[i]).sum()/y[i].sum()+(~p[i]&~y[i]).sum()/(~y[i]).sum())/2
    n=np.zeros(len(y),int);al=np.arange(len(y))
    for tr,te in GroupKFold(5).split(al,y,g):
        k=int(np.argmax([b(C[:,j]>=2,tr) for j in range(len(G))]));print('pick',G[k]);n[te]=C[te,k]
    best=int(np.argmax([b(C[:,j]>=2,al) for j in range(len(G))]));print('FINAL',G[best]);pickle.dump(G[best],open(W+'/pitchcfg.pkl','wb'))
    def rep(t,c,m):
        a=c==(l>T);print(f'{t:22s} n={m.sum()} count: rr {c[m&y].mean():.3f} r {(~c)[m&~y].mean():.3f} | pair: rr {c[m&y&a].mean():.3f} r {(~c)[m&~y&a].mean():.3f} answers {a[m].mean():.2f}')
    for t,m in(('all',al>=0),('pitch <110',F<110),('pitch 110-160',(F>=110)&(F<160)),('pitch >160',F>=160)): rep('old '+t,old>=2,m);rep('new '+t,n>=2,m)
    for k in('ɹ','ɾ'):
        m=[i for i,x in enumerate(en) if x['kind']==k];print('English',k,'old',np.mean([E[i][2]>=2 for i in m]).round(3),'new',np.mean([E[i][1][best]>=2 for i in m]).round(3))
    for s in('word','sentence'):
        for k in('r','rr'): print('tts',s,k,np.mean([q[1][best]>=2 for q,x in zip(Q,tts) if x['style']==s and x['kind']==k]).round(3))
    print('native English-r prob >.5: rr',(pe[y]>.5).mean().round(3),'r',(pe[~y]>.5).mean().round(3))
