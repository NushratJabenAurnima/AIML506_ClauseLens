import json, hashlib, time, zipfile, shutil
from pathlib import Path
from collections import Counter
import pandas as pd
import chromadb
from .config import (ROOT, WORK, TOP_K, EMBEDDING_MODEL_ID, CHUNK_WORDS,
                     CHUNK_OVERLAP_WORDS, UPSERT_BATCH_SIZE)
from .data import (pages, annotations, MATCHED_PDFS, ANNOT_META, PLATFORM_NAME,
                   PLATFORM_LANG, scores_df, codebook_df, pid, chunk_words, clean_text,
                   record, value_score, CODEBOOK_NAMES, CODEBOOK_MEANINGS, link_platforms, INPUT_HASH)
from .embedding import embed_passages, embed_query

def corpus_fingerprint(corpus):
    h = hashlib.sha256()
    for r in corpus:
        h.update(json.dumps(r, sort_keys=True, ensure_ascii=False).encode('utf-8'))
        h.update(b'\n')
    return h.hexdigest()

def build_corpus():
    CORPUS=[]

    # Source type A: Original PDF page passages (matched to the 100 platform records).
    for item in pages:
        source_id=str(item['evidence_id'])
        meta=MATCHED_PDFS.get(source_id)
        if meta is None: continue
        p=pid(meta['platform_id'])
        for j,passage in enumerate(chunk_words(item.get('text','')),start=1):
            text=f"Original historical Terms of Service | Platform: {PLATFORM_NAME[p]} | PDF page: {item['page']} | Passage: {passage}"
            CORPUS.append(record(f'{source_id}#c{j:03d}',text,'pdf_passage',p,PLATFORM_NAME[p],source_id,
                                 item['source_file'],int(item['page']),lang=PLATFORM_LANG[p]))

    # Source type B: Original reviewer DOCX annotations with their anchored source excerpts.
    # A reviewer tag is reported data, not an independently validated legal conclusion.
    for ann in annotations:
        source_id=str(ann['annotation_id'])
        meta=ANNOT_META.get(source_id)
        if meta is None: raise AssertionError('Annotation lost source index: '+source_id)
        p=pid(meta['platform_id'])
        if p not in PLATFORM_NAME: continue
        anchor=clean_text(ann.get('anchor_text',''))
        comment=clean_text(ann.get('comment_text',''))
        base=(f"Reviewer-annotated historical Terms of Service | Platform: {PLATFORM_NAME[p]} | "
              f"Reviewer: {ann.get('reviewer','')} | Original comment: {comment or '[empty]'} | "
              f"Highlighted clause: ")
        # Keep the same reviewer's comment alongside every chunk for long anchors.
        portions=chunk_words(anchor) if anchor else ['[no complete anchored span]']
        for j,portion in enumerate(portions,start=1):
            CORPUS.append(record(f'{source_id}#c{j:03d}',base+portion,'reviewer_annotation',p,
                                 PLATFORM_NAME[p],source_id,ann.get('source_file',''),
                                 reviewer=ann.get('reviewer',''),lang=PLATFORM_LANG[p]))

    # Source type C: Study-provided platform-level criterion scores; missing != zero.
    # Also serialize the SOURCE codebook name/meaning for that exact recorded score,
    # as the Task 3 graph retrieves the same source-defined linked score meaning.
    for row in scores_df.to_dict('records'):
        p=pid(row['ID']); criterion=str(row['criterion_code'])
        if p not in PLATFORM_NAME: raise AssertionError('Unknown score platform '+str(p))
        v=value_score(row.get('score'))
        status='not recorded (missing)' if v=='MISSING' else 'recorded'
        name=CODEBOOK_NAMES.get(criterion,'')
        meaning=CODEBOOK_MEANINGS.get((criterion,v),'[not available for missing or undefined score]')
        text=(f"Historical 2022 study Results CSV | Platform: {PLATFORM_NAME[p]} | "
              f"Criterion code: {criterion} | Criterion name: {name} | Study score: {v} | Status: {status} | "
              f"Source-defined meaning for this value: {meaning}. "
              'A study-level score is not the same as a reviewer comment.')
        CORPUS.append(record(f'SCORE:{p}:{criterion}',text,'study_score',p,PLATFORM_NAME[p],
                             f'SCORE:{p}:{criterion}','Terms of Service Analysis and Evaluation_RESULTS.csv',
                             criterion=criterion,score=v,lang=PLATFORM_LANG[p]))

    # Source type D: Official codebook meaning for EACH specific score per criterion.
    for row in codebook_df.to_dict('records'):
        criterion=str(row['criterion_code']); score=value_score(row['score'])
        text=(f"Original codebook | Criterion code: {criterion} | Name: {clean_text(row.get('Variable name',''))} | "
              f"Codebook score: {score} | Source-defined meaning: {clean_text(row.get('meaning',''))} | "
              f"Legal reference: {clean_text(row.get('Legal ground',''))}")
        CORPUS.append(record(f'DEF:{criterion}:{score}',text,'criterion_definition',
                             source_id=f'DEF:{criterion}:{score}',source_file='Variables Definitions.xlsx',
                             criterion=criterion,score=score))

    IDS=[r['id'] for r in CORPUS]
    assert len(IDS)==len(set(IDS)), 'Nonunique vector IDs'
    COUNTS=Counter(r['metadata']['kind'] for r in CORPUS)
    assert COUNTS['study_score']==2400 and COUNTS['criterion_definition']==72
    assert COUNTS['reviewer_annotation']>=5887 and COUNTS['pdf_passage']>=1590
    # Empty PDF pages have no text to embed. They remain in Task 1 and the Neo4j source graph.
    # Our vector index correctly skips those pages rather than manufacturing passage content.
    VECTORIZED_PAGE_COUNT=len(set(r['metadata']['source_id'] for r in CORPUS if r['metadata']['kind']=='pdf_passage'))
    EMPTY_PDF_PAGES=1590-VECTORIZED_PAGE_COUNT
    assert VECTORIZED_PAGE_COUNT>=1500
    print('Empty matched PDF pages skipped:',EMPTY_PDF_PAGES,'| Vectorized pages:',VECTORIZED_PAGE_COUNT)
    assert len(set(r['metadata']['source_id'] for r in CORPUS if r['metadata']['kind']=='reviewer_annotation'))==5887

    # Corpus fingerprint catches changes in chunk size, content and metadata.
    CORPUS_HASH=corpus_fingerprint(CORPUS)
    print('Vector records:',len(CORPUS),'| By source:',dict(COUNTS))
    print('Corpus SHA256:',CORPUS_HASH)
    return CORPUS, CORPUS_HASH


def collection_name(corpus_hash):
    return 'clauselens_tos_'+hashlib.sha256((corpus_hash+'|'+EMBEDDING_MODEL_ID+'|cosine').encode()).hexdigest()[:12]


def verify_index(collection, corpus, fingerprint):
    assert collection.count() == len(corpus), 'Index record count mismatch'
    assert collection.metadata.get('corpus_sha256') == fingerprint, 'Index corpus fingerprint mismatch'
    assert collection.metadata.get('embedding_model') == EMBEDDING_MODEL_ID, 'Embedding model mismatch'
    assert set(collection.get(include=[])['ids']) == {r['id'] for r in corpus}, 'Index ID mismatch'
    for offset in range(0,len(corpus),UPSERT_BATCH_SIZE):
        batch=corpus[offset:offset+UPSERT_BATCH_SIZE]
        rows=collection.get(ids=[r['id'] for r in batch],include=['documents','metadatas'])
        stored={rid:(doc,meta) for rid,doc,meta in zip(rows['ids'],rows['documents'],rows['metadatas'])}
        assert all(stored.get(r['id']) == (r['text'],r['metadata']) for r in batch), 'Stored source text/metadata mismatch'


def build_index(out):
    """Only Task 4 builds the persistent index."""
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    stage_start = time.perf_counter()
    corpus, fingerprint = build_corpus()
    corpus_seconds = time.perf_counter() - stage_start
    stage_start = time.perf_counter()
    client = chromadb.PersistentClient(path=str(out/'chroma_index'))
    name = collection_name(fingerprint)
    collection = client.get_or_create_collection(name=name, metadata={
        'hnsw:space':'cosine','corpus_sha256':fingerprint,'embedding_model':EMBEDDING_MODEL_ID,
        'embedding_dim':384,'metric':'cosine'})
    initial_records = collection.count()
    collection_seconds = time.perf_counter() - stage_start
    embedded_records = 0
    embedding_seconds = 0.0
    upsert_seconds = 0.0
    start = time.perf_counter()
    for offset in range(0,len(corpus),UPSERT_BATCH_SIZE):
        batch=corpus[offset:offset+UPSERT_BATCH_SIZE]
        existing=set(collection.get(ids=[r['id'] for r in batch],include=[])['ids'])
        todo=[r for r in batch if r['id'] not in existing]
        if todo:
            stage_start = time.perf_counter()
            vectors=embed_passages([r['text'] for r in todo])
            embedding_seconds += time.perf_counter() - stage_start
            stage_start = time.perf_counter()
            collection.upsert(ids=[r['id'] for r in todo],embeddings=vectors.tolist(),
                              documents=[r['text'] for r in todo],metadatas=[r['metadata'] for r in todo])
            upsert_seconds += time.perf_counter() - stage_start
            embedded_records += len(todo)
        if offset % (UPSERT_BATCH_SIZE*10)==0:
            print('Indexed', collection.count(), '/', len(corpus))
    indexing_loop_seconds = time.perf_counter() - start
    stage_start = time.perf_counter()
    verify_index(collection,corpus,fingerprint)
    verification_seconds = time.perf_counter() - stage_start
    manifest={'task1_input_sha256':INPUT_HASH,'corpus_sha256':fingerprint,'collection':name,
              'embedding_model':EMBEDDING_MODEL_ID,'embedding_dim':384,'metric':'cosine',
              'records':len(corpus),'chunk_words':CHUNK_WORDS,'overlap_words':CHUNK_OVERLAP_WORDS,
              'build_seconds':indexing_loop_seconds + verification_seconds,
              'corpus_preparation_seconds':corpus_seconds,
              'collection_setup_seconds':collection_seconds,
              'indexing_loop_seconds':indexing_loop_seconds,
              'embedding_seconds':embedding_seconds,
              'upsert_seconds':upsert_seconds,
              'index_verification_seconds':verification_seconds,
              'initial_records':initial_records,'embedded_records':embedded_records,
              'chromadb_version':__import__('importlib.metadata',fromlist=['version']).version('chromadb')}
    (out/'task4_index_manifest.json').write_text(json.dumps(manifest,indent=2))
    with (out/'task4_corpus.jsonl').open('w',encoding='utf-8') as f:
        for r in corpus: f.write(json.dumps(r,ensure_ascii=False)+'\n')
    return VectorRetriever(collection), corpus, manifest


class VectorRetriever:
    def __init__(self, collection):
        self.collection = collection

    def retrieve(self, question, use_filters=True):
        start=time.perf_counter(); ps=link_platforms(question) if use_filters else []
        query=embed_query(question)
        found=[]
        for p in ps[:3] or [None]:
            where={'platform_id':str(p)} if p is not None else None
            result=self.collection.query(query_embeddings=[query],n_results=TOP_K,where=where,
                                         include=['documents','metadatas','distances'])
            found.extend(zip(result['ids'][0],result['documents'][0],result['metadatas'][0],result['distances'][0]))
        found.sort(key=lambda row:row[3])
        items=[{'kind':m['kind'],'source_ids':[m['source_id']],'text':doc,'chunk_id':cid}
               for cid,doc,m,distance in found[:TOP_K]]
        return {'items':items,'platforms':ps,'criteria':[], 'retrieval_seconds':time.perf_counter()-start}


def export_index(out):
    out=Path(out); archive=out/'Task4_ChromaDB_Index.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for name in ['task4_index_manifest.json','task4_corpus.jsonl']:
            z.write(out/name,name)
        for p in sorted((out/'chroma_index').rglob('*')):
            if p.is_file(): z.write(p,p.relative_to(out))
    return archive


def open_saved_index(index_archive):
    """Read the index exported by Task 4; never rebuild during evaluation."""
    index_archive = Path(index_archive)
    if not index_archive.is_file():
        raise FileNotFoundError(f'Task 4 index archive missing: {index_archive}')
    folder=WORK/'clauselens_task4_index_read'
    if folder.exists(): shutil.rmtree(folder)
    folder.mkdir(parents=True)
    with zipfile.ZipFile(index_archive) as z:
        for member in z.infolist():
            if not (folder/member.filename).resolve().is_relative_to(folder.resolve()):
                raise ValueError('Unsafe archive path')
        z.extractall(folder)
    manifest_path=folder/'task4_index_manifest.json'
    if not manifest_path.exists(): raise ValueError('Run updated Task 4 first: old index archive lacks corpus and manifest.')
    m=json.loads(manifest_path.read_text())
    assert m['task1_input_sha256']==INPUT_HASH, 'Task 1 snapshot mismatch'
    assert m['embedding_model']==EMBEDDING_MODEL_ID and m['metric']=='cosine'
    assert m['chunk_words']==CHUNK_WORDS and m['overlap_words']==CHUNK_OVERLAP_WORDS
    from importlib.metadata import version
    assert m['chromadb_version']==version('chromadb'), 'ChromaDB version mismatch; use Task 4 version'
    corpus=[json.loads(line) for line in (folder/'task4_corpus.jsonl').read_text(encoding='utf-8').split('\n') if line.strip()]
    assert corpus_fingerprint(corpus)==m['corpus_sha256']
    client=chromadb.PersistentClient(path=str(folder/'chroma_index'))
    collection=client.get_collection(m['collection'])
    assert m['records']==len(corpus)
    verify_index(collection,corpus,m['corpus_sha256'])
    print('Reused Task 4 index:',m['collection'], '| records:',len(corpus))
    return VectorRetriever(collection),corpus,m
