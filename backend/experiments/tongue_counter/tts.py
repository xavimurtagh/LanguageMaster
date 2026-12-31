from where import W
import sys
import os,asyncio,pickle,re
os.environ.update(LM_KOKORO_MODEL_PATH=W+'/m/kokoro-v1.0.onnx',LM_KOKORO_VOICES_PATH=W+'/m/voices-v1.0.bin',LM_SPAIN_VOICE_PATH=W+'/m/es_ES-sharvard-medium.onnx')
from dataclasses import replace
from app.config import Settings
from app.languages import LANGUAGES
from app.providers.tts_kokoro import KokoroTTS
import ctc
P='pero perro,caro carro,coro corro,ahora ahorra,para parra,cero cerro,foro forro,mira mirra,vara barra,moro morro,enterado enterrado,querido querrido'.split(',')
P=[p.split() for p in P[:11]]
def main():
    k=KokoroTTS(Settings());L=LANGUAGES['es'];out=[]
    for v in('ef_dora','em_alex','piper:F','piper:M'):
        lang=replace(L,tts_voices={'f':v,'m':v},tts_lang='es' if 'piper' in v else 'es-419')
        assert lang.tts_voice==v
        for pair in P:
            for w in pair:
                for style,t in(('word',w),('sentence',f'Ahora digo {w} otra vez.')):
                    x=ctc.load(asyncio.run(k.synthesize(t,lang,1.0)));lp=ctc.logp(x);ph,tk=ctc.tokens(t);res=ctc.align(lp,ph)
                    for i,kind,ww in tk:
                        if ww!=w or (style=='sentence' and w=='ahora' and i<5): continue
                        c=ctc.cut(x,lp,ph,res,i)
                        if c: c.update(kind=kind,word=w,spk=(v,0),style=style);out.append(c)
    pickle.dump(out,open(W+'/tts.pkl','wb'));print(len(out))
main()
