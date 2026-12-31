from where import W
import sys
import json,random,collections,pickle,time,pyarrow.parquet as pq
from multiprocessing import Pool
import ctc
def pick():
    rows=json.load(open(W+'/rows.json'));random.Random(1).shuffle(rows)
    n=collections.Counter();sel=[]
    for r in rows:   # all utterances with rr first
        t=ctc.tokens(r[4])[1]
        if any(k=='rr' for _,k,_ in t) and n[(r[2],r[3],'rr')]<6: sel.append(r);[n.update([(r[2],r[3],k)]) for _,k,_ in t]
    have={(r[0],r[1]) for r in sel}
    for r in rows:
        if (r[0],r[1]) in have: continue
        t=ctc.tokens(r[4])[1];s=(r[2],r[3])
        if (any(k=='r' and w!='para' for _,k,w in t) and n[s+('r',)]<8) or (any(k=='init' for _,k,_ in t) and n[s+('init',)]<3):
            sel.append(r);[n.update([s+(k,)]) for _,k,_ in t]
    return sel,n
def work(job):
    (r,b)=job
    try:
        x=ctc.load(b)
        if len(x)>16000*14: return []
        lp=ctc.logp(x);ph,t=ctc.tokens(r[4]);res=ctc.align(lp,ph);out=[]
        for i,k,w in t:
            c=ctc.cut(x,lp,ph,res,i)
            if c: c.update(kind=k,word=w,spk=(r[2],r[3]),utt=(r[0][-20:],r[1]),text=r[4]);out.append(c)
        return out
    except Exception as e: return [dict(err=repr(e))]
def jobs(sel):
    by=collections.defaultdict(dict)
    for r in sel: by[r[0]][r[1]]=r
    for f,d in by.items():
        i=0
        for b in pq.ParquetFile(f).iter_batches(columns=['audio'],batch_size=64):
            for j in range(len(b)):
                if i+j in d: yield d[i+j],b['audio'][j]['bytes'].as_py()
            i+=len(b)
if __name__=='__main__':
    sel,n=pick();c=collections.Counter()
    for k,v in n.items(): c[k[2]]+=v
    print(len(sel),c,flush=True)
    lim=int(sys.argv[1]); random.Random(2).shuffle(sel); sel=sel[:lim] if lim else sel
    t=time.time();out=[]
    with Pool(4) as p:
        for i,o in enumerate(p.imap_unordered(work,jobs(sel),chunksize=2)):
            out+=o
            if i%200==199: pickle.dump(out,open(sys.argv[2],'wb'))
            if i%200==0: print(i,round(time.time()-t),flush=True)
    pickle.dump(out,open(sys.argv[2],'wb'));print(len(out),sum('err' in o for o in out),time.time()-t)
