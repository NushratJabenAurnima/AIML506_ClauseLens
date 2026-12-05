"""Optional Task 4 retrieval-only comparisons on the same Chroma embeddings."""
import time, re, json, subprocess, sys, zipfile
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
from .config import TOP_K, UPSERT_BATCH_SIZE
from .data import PLATFORM_NAME, link_platforms
from .embedding import embed_query


def rrf(dense_ids, lexical_ids, k=TOP_K, constant=60):
    scores = Counter()
    for ids in (dense_ids,lexical_ids):
        for rank,rid in enumerate(ids,1):
            scores[rid] += 1/(constant+rank)
    return sorted(scores,key=lambda rid:(-scores[rid],rid))[:k]


def run_optional_comparison(out, retriever, corpus, manifest):
    # Install only for the optional experiment.
    from importlib.metadata import version, PackageNotFoundError
    specs={'qdrant-client':'1.20.0','rank-bm25':'0.2.2'}
    missing=[]
    for name,wanted in specs.items():
        try:
            if version(name)!=wanted: missing.append(f'{name}=={wanted}')
        except PackageNotFoundError:
            missing.append(f'{name}=={wanted}')
    if missing: subprocess.check_call([sys.executable,'-m','pip','install','-q',*missing])
    from qdrant_client import QdrantClient, models as qm
    from rank_bm25 import BM25Okapi
    out=Path(out)
    client=QdrantClient(path=str(out/'qdrant_index'))
    name='clauselens_'+manifest['corpus_sha256'][:16]
    if not client.collection_exists(name):
        client.create_collection(collection_name=name,vectors_config=qm.VectorParams(size=384,distance=qm.Distance.COSINE))
    start=time.perf_counter()
    for offset in range(0,len(corpus),UPSERT_BATCH_SIZE):
        batch=corpus[offset:offset+UPSERT_BATCH_SIZE]
        existing=retriever.collection.get(ids=[r['id'] for r in batch],include=['embeddings'])
        lookup=dict(zip(existing['ids'],np.asarray(existing['embeddings'],dtype='float32')))
        points=[qm.PointStruct(id=offset+i+1,vector=lookup[r['id']].tolist(),
                   payload={'vector_id':r['id'],'platform_id':r['metadata']['platform_id']}) for i,r in enumerate(batch)]
        client.upsert(collection_name=name,points=points,wait=True)
    qdrant_build_seconds=time.perf_counter()-start
    assert client.count(name,exact=True).count==len(corpus)
    def tokens(text): return re.findall(r'(?u)\b\w+\b',str(text).casefold())
    bm25=BM25Okapi([tokens(r['text']) for r in corpus])
    corpus_by_id={r['id']:r for r in corpus}

    def dense(question, k, filtered=True):
        ps=link_platforms(question)[:3] if filtered else []
        vector=embed_query(question); hits=[]
        for p in ps or [None]:
            filt=qm.Filter(must=[qm.FieldCondition(key='platform_id',match=qm.MatchValue(value=str(p)))]) if p is not None else None
            hits.extend(client.query_points(collection_name=name,query=vector,query_filter=filt,limit=k,with_payload=True).points)
        hits.sort(key=lambda h:-h.score)
        return [h.payload['vector_id'] for h in hits[:k]]

    def lexical(question,k):
        ps=set(link_platforms(question)[:3]); scores=bm25.get_scores(tokens(question))
        eligible=[i for i,r in enumerate(corpus) if (not ps or r['metadata']['platform_id'] in ps) and scores[i]>0]
        eligible.sort(key=lambda i:-scores[i])
        return [corpus[i]['id'] for i in eligible[:k]]

    probes=[]
    for p in list(PLATFORM_NAME)[:5]:
        rid=f'SCORE:{p}:arb'
        if rid in corpus_by_id: probes.append((f"What is {PLATFORM_NAME[p]}'s recorded arb score?",rid))
    for code in ('arb','ltd','prv'):
        rid=f'DEF:{code}:-1'
        if rid in corpus_by_id: probes.append((f'What does {code} mean for score -1?',rid))
    rows=[]; filter_rows=[]
    try:
        for q,target in probes:
            for mode in ('ChromaDB','Qdrant','Hybrid'):
                start=time.perf_counter()
                if mode=='ChromaDB': ids=[r['chunk_id'] for r in retriever.retrieve(q)['items']]
                elif mode=='Qdrant': ids=dense(q,TOP_K)
                else: ids=rrf(dense(q,30),lexical(q,30))
                elapsed=time.perf_counter()-start
                rows.append({'mode':mode,'question':q,'expected_id':target,'hit_at_5':int(target in ids),
                             'rr_at_5':1/(ids.index(target)+1) if target in ids else 0.,'retrieval_seconds':elapsed})
            for flag in (True,False):
                filter_rows.append({'filter':flag,'question':q,'hit_at_5':int(target in dense(q,TOP_K,flag))})
    finally:
        client.close()
    frame=pd.DataFrame(rows); filters=pd.DataFrame(filter_rows)
    summary=frame.groupby('mode').agg(probes=('hit_at_5','size'),hit_at_5=('hit_at_5','mean'),
                                     mrr_at_5=('rr_at_5','mean'),median_retrieval_seconds=('retrieval_seconds','median'))
    frame.to_csv(out/'optional_retrieval_probes.csv',index=False)
    summary.to_csv(out/'optional_retrieval_summary.csv')
    filters.to_csv(out/'optional_filter_ablation.csv',index=False)
    (out/'optional_manifest.json').write_text(json.dumps({'qdrant_build_seconds':qdrant_build_seconds,
       'source_corpus_sha256':manifest['corpus_sha256'],'note':'Source-derived development probes; not Task 6 benchmark.'},indent=2))
    return summary, filters.groupby('filter').hit_at_5.mean()
