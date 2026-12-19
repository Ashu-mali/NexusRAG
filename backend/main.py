import os, hashlib, uuid, io, json, time, logging
from pathlib import Path
from datetime import datetime, timezone
import pymupdf as fitz
from docx import Document
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from storage import db, execute
from auth import owner, register, login, Credentials
from retrieval import Ollama, bm25, rrf, validate
from advanced import rerank, ground, blocked
from answerability import verify
from vector_index import rank
app=FastAPI(title='NexusRAG',version='2.1.0')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_methods=['GET','POST','DELETE'],allow_headers=['*'])
app.post('/api/v1/auth/register',status_code=201)(register)
app.post('/api/v1/auth/login')(login)
def parse(raw,ext):
    if ext=='.pdf':
        with fitz.open(stream=raw,filetype='pdf') as pdf:
            return [(f'Page {i+1}',p.get_text()) for i,p in enumerate(pdf)]
    if ext=='.docx':
        import zipfile
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist())>80*1024*1024: raise ValueError('Expanded document too large')
        d=Document(io.BytesIO(raw)); return [(f'Paragraph {i+1}',p.text) for i,p in enumerate(d.paragraphs)]+[(f'Table {i+1}', '\n'.join(' | '.join(c.text for c in r.cells) for r in t.rows)) for i,t in enumerate(d.tables)]
    return [('Text',raw.decode('utf-8-sig'))]

def chunk(text,size=1000,overlap=150):
    if not 0<=overlap<size: raise ValueError('Invalid overlap')
    start=0
    while start<len(text):
        end=min(start+size,len(text))
        if end<len(text):
            boundary=max(text.rfind('\n',start+size//2,end),text.rfind(' ',start+size//2,end))
            if boundary>start+overlap: end=boundary+1
        if text[start:end].strip(): yield start,end,text[start:end]
        if end==len(text): break
        start=max(start+1,end-overlap)

@app.get('/api/v1/health')
def health():return {'status':'ok'}
@app.get('/api/v1/documents')
def documents(uid:str=Depends(owner)):
    with db() as c:return [dict(r) for r in execute(c,'SELECT d.id,d.name,d.size,d.created,count(k.id) AS chunks FROM documents d LEFT JOIN chunks k ON d.id=k.document_id WHERE d.owner=:uid GROUP BY d.id,d.name,d.size,d.created ORDER BY created DESC',uid=uid).mappings()]
@app.post('/api/v1/documents/upload',status_code=201)
def upload(file:UploadFile=File(...),uid:str=Depends(owner)):
    name=(file.filename or '').replace('\\','/').split('/')[-1];ext=Path(name).suffix.lower()
    if ext not in {'.pdf','.docx','.txt'}:raise HTTPException(415,'Unsupported file type')
    raw=file.file.read(20*1024*1024+1)
    if len(raw)>20*1024*1024:raise HTTPException(413,'File exceeds 20 MB')
    try:parts=[(source,a,b,t) for source,text in parse(raw,ext) for a,b,t in chunk(text)]
    except Exception:raise HTTPException(422,'Cannot parse document')
    if not parts:raise HTTPException(422,'No extractable text')
    if len(parts)>5000:raise HTTPException(413,'Too many chunks')
    ident=str(uuid.uuid4())
    try:
        with db() as c:
            execute(c,'INSERT INTO documents VALUES(:id,:uid,:name,:size,:sha,:created)',id=ident,uid=uid,name=name,size=len(raw),sha=hashlib.sha256(raw).hexdigest(),created=datetime.now(timezone.utc).isoformat())
            for i,(s,a,b,t) in enumerate(parts):execute(c,'INSERT INTO chunks VALUES(:id,:doc,:idx,:source,:start,:end,:text)',id=str(uuid.uuid4()),doc=ident,idx=i,source=s,start=a,end=b,text=t)
    except IntegrityError:raise HTTPException(409,'Duplicate document')
    return {'id':ident,'chunks':len(parts)}
@app.get('/api/v1/documents/{ident}/chunks')
def chunks(ident:str,uid:str=Depends(owner)):
    with db() as c:
        if not execute(c,'SELECT id FROM documents WHERE id=:id AND owner=:uid',id=ident,uid=uid).first():raise HTTPException(404,'Document not found')
        return [dict(r) for r in execute(c,'SELECT * FROM chunks WHERE document_id=:id ORDER BY idx',id=ident).mappings()]
@app.delete('/api/v1/documents/{ident}')
def delete(ident:str,uid:str=Depends(owner)):
    with db() as c:
        if not execute(c,'DELETE FROM documents WHERE id=:id AND owner=:uid',id=ident,uid=uid).rowcount:raise HTTPException(404,'Document not found')
    return {'deleted':True}
@app.get('/api/v1/stats')
def stats(uid:str=Depends(owner)):
    rows=documents(uid)
    with db() as c:r=execute(c,'SELECT count(*) AS requests,avg(latency) AS average_ms,sum(abstained) AS abstentions FROM runs WHERE owner=:uid',uid=uid).mappings().one()
    return {'documents':len(rows),'chunks':sum(r['chunks'] for r in rows),'bytes':sum(r['size'] for r in rows),'requests':r['requests'],'average_ms':float(r['average_ms'] or 0),'abstentions':r['abstentions'] or 0}
class Question(BaseModel):
    question:str=Field(min_length=1,max_length=2000)
    top_k:int=Field(default=5,ge=1,le=10)
    conversation_id:str|None=None

def retrieve(q,client,uid):
    with db() as c:
        rows=[dict(r) for r in execute(c,'SELECT k.*,d.name FROM chunks k JOIN documents d ON d.id=k.document_id WHERE d.owner=:uid ORDER BY k.id',uid=uid).mappings()]
        if not rows:return []
        if len(rows)>5000:raise HTTPException(413,'Local corpus limit: 5000 chunks')
        cached={r[0]:json.loads(r[1]) for r in execute(c,'SELECT e.chunk_id,e.vector FROM embeddings e JOIN chunks k ON k.id=e.chunk_id JOIN documents d ON d.id=k.document_id WHERE d.owner=:uid AND e.model=:model',uid=uid,model=client.embed_model)}
        missing=[r for r in rows if r['id'] not in cached]
        for i in range(0,len(missing),32):
            batch=missing[i:i+32];vectors=client.embed([r['text'] for r in batch])
            if len(vectors)!=len(batch):raise ValueError('Embedding count mismatch')
            for r,v in zip(batch,vectors):
                cached[r['id']]=v;execute(c,'INSERT INTO embeddings VALUES(:id,:model,:vector) ON CONFLICT(chunk_id,model) DO NOTHING',id=r['id'],model=client.embed_model,vector=json.dumps(v))
    query=client.embed([q.question],True)[0];lexical=bm25(q.question,[r['text'] for r in rows]);semantic=rank(query,rows,cached,client.embed_model)
    ids=[r['id'] for r in rows];ranks=rrf([[ids[i] for i in sorted(range(len(rows)),key=lambda i:-lexical[i]) if lexical[i]>0][:30],[ids[i] for i in semantic]])
    lookup={r['id']:r for r in rows};return rerank(q.question,[lookup[i] for i in ranks[:30]],q.top_k)
@app.post('/api/v1/search')
def search(q:Question,uid:str=Depends(owner)):
    try:return retrieve(q,Ollama(),uid)
    except HTTPException:raise
    except Exception:logging.exception('Search failed');raise HTTPException(503,'Retrieval unavailable')
@app.post('/api/v1/conversations',status_code=201)
def new_conversation(uid:str=Depends(owner)):
    ident=str(uuid.uuid4())
    with db() as c:execute(c,'INSERT INTO conversations VALUES(:id,:uid,:history)',id=ident,uid=uid,history='[]')
    return {'id':ident}
@app.get('/api/v1/conversations/{ident}')
def conversation(ident:str,uid:str=Depends(owner)):
    with db() as c:r=execute(c,'SELECT history FROM conversations WHERE id=:id AND owner=:uid',id=ident,uid=uid).first()
    if not r:raise HTTPException(404,'Conversation not found')
    return json.loads(r[0])
def pipeline(q,uid):
    from workflow import run
    history=conversation(q.conversation_id,uid) if q.conversation_id else []
    start=time.perf_counter();result=run(q,uid,history,retrieve,Ollama())
    result['latency_ms']=round((time.perf_counter()-start)*1000)
    with db() as c:
        execute(c,'INSERT INTO runs VALUES(:id,:uid,:latency,:abstained)',id=str(uuid.uuid4()),uid=uid,latency=result['latency_ms'],abstained=int(result['abstained']))
        if q.conversation_id:execute(c,'UPDATE conversations SET history=:history WHERE id=:id AND owner=:uid',history=json.dumps((history+[{'question':q.question,'answer':result}])[-12:]),id=q.conversation_id,uid=uid)
    return result
@app.post('/api/v1/ask')
def ask(q:Question,uid:str=Depends(owner)):
    try:return pipeline(q,uid)
    except HTTPException:raise
    except Exception:logging.exception('AI pipeline failed');raise HTTPException(503,'AI pipeline unavailable')
@app.post('/api/v1/ask/stream')
def stream(q:Question,uid:str=Depends(owner)):
    if q.conversation_id:conversation(q.conversation_id,uid)
    def events():
        yield json.dumps({'type':'status','message':'Retrieving and verifying evidence'})+'\n'
        try:
            result=pipeline(q,uid)
            for claim in result['claims']:yield json.dumps({'type':'claim','claim':claim})+'\n'
            yield json.dumps({'type':'done','result':result})+'\n'
        except Exception:logging.exception('Stream failed');yield json.dumps({'type':'error','message':'AI pipeline unavailable'})+'\n'
    return StreamingResponse(events(),media_type='application/x-ndjson',headers={'Cache-Control':'no-store','X-Accel-Buffering':'no'})
