from where import W
import sys
import numpy as np,ctc
from kokoro_onnx import Kokoro
k=Kokoro(W+'/m/kokoro-v1.0.onnx',W+'/m/voices-v1.0.bin')
# sentence whose meaning demands one of them, said right and said wrong
S=['El perro negro ladra mucho.','Vamos en el carro de mi hermano.','La casa está en el cerro más alto.','Quiero pero no puedo.','El café es muy caro para mí.','Tengo cero ganas de salir ahora.']
from count import closures
for v in('ef_dora','em_alex'):
  for t in S:
    ph0=k.tokenizer.phonemize(t,'es-419');rr='rr' in t
    T=[(i,kd,w) for i,kd,w in ctc.tokens(t)[1] if w in('perro','carro','cerro','pero','caro','cero')][0]
    for swap in(0,1):
      ph=ph0
      if swap:
        if rr: ph=ph0.replace('r','ɾ') if 'negro' not in t else ph0.replace('ero','eɾo').replace('ro nˈ','ɾo nˈ')
        else: ph=ph0.replace('eɾo','ero').replace('aɾo','aro')
      x,sr=k.create(ph,voice=v,speed=1.0,is_phonemes=True)
      from scipy.signal import resample_poly
      x=resample_poly(x,2,3).astype('float32');lp=ctc.logp(x);p,_=ctc.tokens(t);c=ctc.cut(x,lp,p,ctc.align(lp,p),T[0])
      said='rr' if rr^bool(swap) else 'r'
      print(v,T[2],'said',said,'recogniser','rr' if c['pr']>c['pt'] else 'r',round(c['pr'],2),round(c['pt'],2),'count',closures(c,win=12,prom=4,rise=2,lead=0)[0], ph if v=='ef_dora' else '')
