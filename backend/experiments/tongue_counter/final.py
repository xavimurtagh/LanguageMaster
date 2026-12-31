from where import W
import sys
import pickle,zlib,numpy as np,collections
from multiprocessing import Pool
from count import closures,feats
from evaluate import run
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import GroupKFold
A=[x for x in pickle.load(open(W+'/full2.pkl','rb')) if x['score']>-1 and x['word']!='para']
o=[x for x in A if x['kind']!='init'];y=np.array([x['kind']=='rr' for x in o]);g=np.array([zlib.crc32(repr(x['spk']).encode()) for x in o])
al=[x for x in pickle.load(open(W+'/full2.pkl','rb'))]
print('all cut',collections.Counter(x['kind'] for x in al),'used',len(o),'rr',y.sum(),'r',(~y).sum(),'speakers',len(set(g)),'words rr',len({x['word'] for x in o if x['kind']=='rr'}),'r',len({x['word'] for x in o if x['kind']=='r'}))
G=[dict(win=w,prom=p,rise=r,lead=l) for w in(8,12,16) for p in(2,3,4,6,8) for r in(2,4,7) for l in(0,15)]
def rep(name,pred,m=None):
    m=np.ones(len(y),bool) if m is None else m
    a=pred[m&y].mean();b=(~pred[m&~y]).mean();rng=np.random.default_rng(0);S=np.unique(g);idx={s:np.where((g==s)&m)[0] for s in S};bs=[]
    for _ in range(500):
        i=np.concatenate([idx[s] for s in rng.choice(S,len(S))]);bs.append((pred[i][y[i]].mean()+(~pred[i][~y[i]]).mean())/2)
    print(f'{name:42s} rr right {a:.3f}  r right {b:.3f}  mean {(a+b)/2:.3f} [{np.percentile(bs,2.5):.3f}-{np.percentile(bs,97.5):.3f}] answered {m.mean():.2f} (rr {m[y].mean():.2f} r {m[~y].mean():.2f})')
if __name__=='__main__':
    with Pool(4) as p: R=np.array(p.map(run,[(q,o) for q in G],chunksize=4));F=np.array(p.map(feats,o,chunksize=50))
    n=np.zeros(len(y),int);du=np.zeros(len(y));pc=np.zeros(len(y));wd=F[:,2];pdur=np.zeros(len(y),bool);prw=np.zeros(len(y),bool)
    lw=np.log([(x['wr']+1e-4)/(x['wt']+1e-4) for x in o]);lf=np.log([(x['pr']+1e-4)/(x['pt']+1e-4) for x in o])
    bacc=lambda p,i:(p[i][y[i]].mean()+(~p[i][~y[i]]).mean())/2
    def thr(v,tr): c=np.percentile(v[tr],range(5,96));return c[np.argmax([bacc(v>t,tr) for t in c])]
    pf=prw.copy()
    for tr,te in GroupKFold(5).split(o,y,g):
        k=int(np.argmax([bacc(r>=2,tr) for r in R]));print('  picked',G[k]);n[te]=R[k][te]
        pdur[te]=wd[te]>thr(wd,tr);prw[te]=lw[te]>thr(lw,tr);pf[te]=lf[te]>thr(lf,tr)
        pc[te]=GradientBoostingClassifier(random_state=0,max_depth=3,n_estimators=120,subsample=.7).fit(F[tr],y[tr]).predict_proba(F[te])[:,1]
    print('counts rr',sorted(collections.Counter(n[y].tolist()).items()));print('counts r',sorted(collections.Counter(n[~y].tolist()).items()))
    c=n>=2;rep('count >=2',c);rep('count, silent on 0',c,n>0);rep('length alone',pdur);rep('count+length agree',c,c==pdur);rep('acoustic classifier',pc>.5)
    for t in(.7,.8,.9): rep(f'classifier, sure >{t}',pc>.5,(pc>t)|(pc<1-t))
    rep('recogniser, whole sentence',pf);rep('recogniser, sound cut out alone',prw);rep('count & recogniser(cut) agree',c,c==prw)
    reg=np.array([x['spk'][0] for x in o])
    for r in np.unique(reg): rep(' count '+r,c,reg==r)
    s=[np.mean(c[g==q]==y[g==q]) for q in np.unique(g)];print('speakers with >=90% right',np.mean(np.array(s)>=.9),'worst',np.sort(s)[:8].round(2))
    miss=[1-c[(g==q)&y].mean() for q in np.unique(g) if ((g==q)&y).sum()>=3];print('speakers with half+ of their rr counted as r',np.mean(np.array(miss)>=.5),len(miss))
    ini=[x for x in A if x['kind']=='init'];q=dict(win=12,prom=4,rise=2,lead=0);print('initial r-',len(ini),'>=2:',np.mean([closures(x,**q)[0]>=2 for x in ini]))
    en=pickle.load(open(W+'/en.pkl','rb'))
    for k in('ɹ','ɾ'):
        z=[x for x in en if x['kind']==k];print('English',k,len(z),'speakers',len({x['spk'] for x in z}),sorted(collections.Counter(closures(x,**q)[0] for x in z).items()))
    pickle.dump((n,pdur,pc,prw,lf,y),open(W+'/pred.pkl','wb'))
