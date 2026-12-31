from where import W
import sys
import pickle,collections,random,numpy as np,pyarrow.parquet as pq
from multiprocessing import Pool
import ctc
from ctc import VOC
INV={i:p for p,i in VOC.items()}
VW=set('a e i o u ə ɐ ɪ ʊ ʌ ɜ æ ɛ ɔ ɑ eɪ oʊ aɪ aʊ ɔɪ iː uː oː eː aː ɑː ᵻ ɚ ɔː ɜː'.split())
def work(j):
    s,b=j;x=ctc.load(b)
    lp=ctc.logp(x);ids=lp.argmax(1);seq=[];pv=-1
    for t,i in enumerate(ids):
        if i!=pv and INV[i][0]!='<': seq.append((INV[i],t))
        pv=i
    out=[]
    for (p,a),(q,c),(r,d) in zip(seq,seq[1:],seq[2:]):
        if q in('ɹ','ɾ') and p in VW and r in VW and 3<=d-a<=14:
            f=lambda t:(t*320+200)/16000
            u,v=f(a),f(d);S=int(max(0,u-.08)*16000)
            out.append(dict(x=x[S:int((v+.08)*16000)],a=u-S/16000,c=f(c)-S/16000,b=v-S/16000,kind=q,word='',spk=('en',s),score=0))
    return out
if __name__=='__main__':
    n=collections.Counter();J=[]
    for b in pq.ParquetFile(W+'/data/ls.parquet').iter_batches(columns=['audio','speaker_id','text'],batch_size=64):
        for r in b.to_pylist():
            if n[r['speaker_id']]<5 and any(w in r['text'] for w in('RR','VERY','ERY','ARI','ORI','TTE','ATE')) and len(r['audio']['bytes'])<250000: n[r['speaker_id']]+=1;J.append((r['speaker_id'],r['audio']['bytes']))
    print(len(n),len(J))
    with Pool(4) as p: o=sum(p.map(work,J),[])
    pickle.dump(o,open(W+'/en.pkl','wb'));print(collections.Counter(x['kind'] for x in o))
