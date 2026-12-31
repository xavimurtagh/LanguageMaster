from where import W
import sys
import pickle,numpy as np
from multiprocessing import Pool
import ctc
def w(x):
    s=np.pad(x['x'],2400);lp=ctc.logp(s);P=np.exp(lp);t=lambda q:int(((q+.15)*16000-200)/320)
    P=P[max(0,t(x['a'])-1):t(x['b'])+3]
    return float(P[:,ctc.VOC['r']].sum()),float(P[:,ctc.VOC['ɾ']].sum())
if __name__=='__main__':
    o=[x for x in pickle.load(open(W+'/full.pkl','rb')) if 'err' not in x]
    with Pool(4) as p: r=p.map(w,o,chunksize=20)
    for x,(a,b) in zip(o,r): x['wr'],x['wt']=a,b
    pickle.dump(o,open(W+'/full2.pkl','wb'));print(len(o))
