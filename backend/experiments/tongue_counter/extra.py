from where import W
import sys
import pickle,numpy as np,subprocess,soundfile as sf,collections
from multiprocessing import Pool
from window import w
from count import closures
q=dict(win=12,prom=4,rise=2,lead=0)
o=[x for x in pickle.load(open(W+'/full2.pkl','rb')) if x['score']>-1 and x['word']!='para' and x['kind']!='init']
y=np.array([x['kind']=='rr' for x in o]);v=np.array([(x['wr']+1e-4)/(x['wt']+1e-4) for x in o]);v=np.log(v)
T=np.percentile(v,range(5,96));t=T[np.argmax([((v>c)[y].mean()+(v<=c)[~y].mean()) for c in T])];print('threshold',t)
def show(name,z,r):
    n=np.array([closures(x,**q)[0] for x in z]);p=np.array([np.log((a+1e-4)/(b+1e-4))>t for a,b in r]);k=np.array([x['kind'] for x in z])
    for c in dict.fromkeys(k):
        m=k==c;print(f"{name:26s}{c:3s} n={m.sum()} count says rr {(n[m]>=2).mean():.3f} | recogniser says rr {p[m].mean():.3f} | both rr {((n>=2)&p)[m].mean():.3f} both r {((n<2)&~p)[m].mean():.3f}")
def phone(z,snr):
    gap=np.zeros(4800);rng=np.random.default_rng(1);s=[];pos=[];L=0
    for x in z:
        a=x['x']*(.3/(np.abs(x['x']).max()+1e-6));s+=[a,gap];pos.append(L);L+=len(a)+4800
    s=np.concatenate(s);lev=np.sqrt(np.mean([np.mean((x['x']*(.3/(np.abs(x['x']).max()+1e-6)))**2) for x in z]))
    s=s+rng.normal(0,lev*10**(-snr/20),len(s));sf.write(W+'/ph.wav',s,16000)
    subprocess.run('cd "'+W+'" && ffmpeg -y -loglevel error -i ph.wav -ar 48000 -c:a libopus -b:a 32k ph.webm && ffmpeg -y -loglevel error -i ph.webm -ar 16000 ph2.wav',shell=True,check=True)
    d,_=sf.read(W+'/ph2.wav',dtype='float32');return [{**x,'x':d[p:p+len(x['x'])]} for x,p in zip(z,pos)]
if __name__=='__main__':
    en=[x for x in pickle.load(open(W+'/en.pkl','rb'))];tts=pickle.load(open(W+'/tts.pkl','rb'));sub=[o[i] for i in np.random.default_rng(3).choice(len(o),300,False)]
    sets={'English':en,'voices, single word':[x for x in tts if x['style']=='word'],'voices, sentence':[x for x in tts if x['style']=='sentence'],'real clean':sub,'real opus+20dB noise':phone(sub,20),'real opus+10dB noise':phone(sub,10)}
    with Pool(4) as p:
        for k,z in sets.items(): show(k,z,p.map(w,z,chunksize=10))
    al=[x for x in pickle.load(open(W+'/full2.pkl','rb')) if x['kind']!='init' and x['word']!='para'];show('incl. badly matched',al,[(x['wr'],x['wt']) for x in al])
    print('dropped by match',len(al)-len(o),'para',sum(x['word']=='para' for x in pickle.load(open(W+'/full2.pkl','rb'))))
    ag=(np.array([closures(x,**q)[0]>=2 for x in o])==(v>t));reg=np.array([x['spk'][0] for x in o])
    for r in np.unique(reg):
        m=ag&(reg==r);print(r,'both agree',ag[reg==r].mean().round(2),'rr right',(v>t)[m&y].mean().round(3),'r right',(v<=t)[m&~y].mean().round(3))
