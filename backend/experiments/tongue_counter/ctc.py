from where import W
import sys,json,io,re,numpy as np,soundfile as sf,onnxruntime as ort
from scipy.signal import resample_poly
from app.pronunciation.es_g2p import word_phones,words
VOC=json.load(open(W+'/m/phoneme/vocab.json'))
EQ={'a':'a aː ɐ ä ɑ ɑː','e':'e ɛ eː e̞','i':'i iː j ɪ','o':'o ɔ oː o̞','u':'u uː w ʊ','b':'b β v','d':'d ð','ɡ':'ɡ ɣ','ʝ':'ʝ ʎ ʒ ʃ j dʒ y','x':'x h χ ç','s':'s z θ s̪','n':'n ŋ m','m':'m n','t':'t t̪','r':'r ɾ rʲ r̝ ɹ','ɾ':'r ɾ rʲ r̝ ɹ'}
ID={p:[VOC[q] for q in v.split() if q in VOC] for p,v in EQ.items()}
V=set('aeiou')
_s=None
def sess(threads=1):
    global _s
    if _s is None:
        o=ort.SessionOptions();o.intra_op_num_threads=threads
        _s=ort.InferenceSession(W+'/m/phoneme/model.onnx',o,providers=['CPUExecutionProvider'])
    return _s
def load(b):
    x,sr=sf.read(io.BytesIO(b),dtype='float32')
    if x.ndim>1:x=x.mean(1)
    if sr!=16000:
        from math import gcd
        g=gcd(sr,16000);x=resample_poly(x,16000//g,sr//g).astype('float32')
    return x
def logp(x):
    s=sess();z=(x-x.mean())/(x.std()+1e-7)
    l=s.run(None,{s.get_inputs()[0].name:z[None]})[0][0]
    m=l.max(-1,keepdims=True);return l-m-np.log(np.exp(l-m).sum(-1,keepdims=True))
def phones(text):
    out=[]
    for w in words(text):
        ps=word_phones(w)
        lw=w.lower()
        for k,p in enumerate(ps): out.append((p,lw,k))
    return out
def align(lp,ph):
    T=len(lp);S=2*len(ph)+1
    em=np.empty((T,S));em[:,0::2]=lp[:,[0]]
    for i,(p,_,_) in enumerate(ph): em[:,2*i+1]=lp[:,ID.get(p,[VOC.get(p,3)])].max(1)
    D=np.full(S,-1e9);D[0]=em[0,0];D[1]=em[0,1];B=np.zeros((T,S),np.int8)
    for t in range(1,T):
        a=D;b=np.r_[-1e9,D[:-1]];c=np.r_[-1e9,-1e9,D[:-2]].copy();c[0::2]=-1e9
        st=np.stack([a,b,c]);k=st.argmax(0);B[t]=k;D=st[k,np.arange(S)]+em[t]
    s=S-1 if D[S-1]>D[S-2] else S-2;path=[s]
    for t in range(T-1,0,-1): s-=int(B[t,s]);path.append(s)
    path=np.array(path[::-1]);res=[]
    for i in range(len(ph)):
        f=np.where(path==2*i+1)[0]
        if len(f)==0: res.append((-1,-9.));continue
        k=f[em[f,2*i+1].argmax()];res.append((k,em[k,2*i+1]))
    return res
def tokens(text):
    """index of intervocalic r / rr / word-initial r after a vowel"""
    ph=phones(text);out=[]
    for i in range(1,len(ph)-1):
        p,w,k=ph[i]
        if p not in('r','ɾ') or ph[i-1][0] not in V or ph[i+1][0] not in V: continue
        if ph[i+1][1]!=w: continue
        if k==0: kind='init'
        elif p=='r': kind='rr'
        else: kind='r'
        out.append((i,kind,w))
    return ph,out
def cut(x,lp,ph,res,i):
    f=lambda k:(res[k][0]*320+200)/16000
    if min(res[i-1][0],res[i][0],res[i+1][0])<0: return None
    a,c,b=f(i-1),f(i),f(i+1);s=int(max(0,(a-.08)*16000));e=int((b+.08)*16000)
    fr=lp[res[i-1][0]:res[i+1][0]+1]
    P=np.exp(fr)
    return dict(x=x[s:e],a=a-s/16000,c=c-s/16000,b=b-s/16000,pr=float(P[:,VOC['r']].sum()),pt=float(P[:,VOC['ɾ']].sum()),pe=float(P[:,VOC['ɹ']].sum()),
      score=float(np.mean([r[1] for r in res[max(0,i-3):i+4]])),v1=ph[i-1][0],v2=ph[i+1][0])
