from where import W
import pyarrow.parquet as pq,glob,re,collections,json
rows=[]
for f in sorted([f for f in glob.glob(W+"/data/*.parquet") if "ls.parquet" not in f]):
    p=pq.ParquetFile(f); reg='-'.join(f.split('/')[-1].split('-')[:2]); i=0
    for b in p.iter_batches(columns=['text','speaker_id'],batch_size=5000):
        for t,s in zip(b['text'].to_pylist(),b['speaker_id'].to_pylist()):
            rows.append((f,i,reg,s,t)); i+=1
json.dump(rows,open(W+'/rows.json','w'))
print(len(rows)); sp=collections.defaultdict(lambda:[0,0,0])
V='aeiouáéíóúü'
for f,i,reg,s,t in rows:
    k=sp[(reg,s)]; tl=t.lower(); k[0]+=1
    k[1]+=len(re.findall(f'(?<=[{V}])r(?=[{V}])',tl)); k[2]+=len(re.findall(f'(?<=[{V}])rr(?=[{V}])',tl))
print(len(sp),'speakers')
for k,v in sorted(sp.items()): print(k,v,end='; ')
print()
for r in rows[:4]: print(r)
b=next(pq.ParquetFile(rows[0][0]).iter_batches(batch_size=1)).to_pylist()[0]
print({k:(v if k!='audio' else (v['path'],len(v['bytes']),v['bytes'][:48])) for k,v in b.items()})
