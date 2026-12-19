"""End-to-end HTTP -> real LangGraph -> SQL with deterministic model doubles."""
import json
import main
import workflow
from fastapi.testclient import TestClient
from retrieval import Answer, Claim
class FakeOllama:
    model='mock'
    embed_model='mock-embed'
    def embed(self,texts,query=False):return [[1.0,0.0] for _ in texts]
    def generate(self,q,e):
        if 'salary' in q:return Answer(claims=[]).model_dump_json()
        return Answer(claims=[Claim(text=e[0]['text'],source_id=e[0]['id'],quote=e[0]['text'])]).model_dump_json()
    def post(self,path,payload):
        return {'message':{'content':'{"status":"complete","missing":[],"conflict":[]}'}}
def account(email):
    c=TestClient(main.app)
    r=c.post('/api/v1/auth/register',json={'email':email,'password':'safe-test-password'})
    assert r.status_code==201
    c.headers['Authorization']='Bearer '+r.json()['token']
    return c
def test_pipeline_stream_tenant_memory(monkeypatch):
    monkeypatch.setattr(main,'Ollama',FakeOllama)
    monkeypatch.setattr(main,'rerank',lambda q,rows,k:rows[:k])
    monkeypatch.setattr(workflow,'ground',lambda q,claims:claims)
    a,b=account('first@example.com'),account('second@example.com')
    content=b'Staff may request up to twelve hours per month.'
    a.post('/api/v1/documents/upload',files={'file':('policy.txt',content)}).raise_for_status()
    i=a.post('/api/v1/conversations').json()['id']
    r=a.post('/api/v1/ask/stream',json={'question':'How many hours per month may staff request?','conversation_id':i})
    assert r.status_code==200
    events=[json.loads(line) for line in r.text.splitlines()]
    assert [x['type'] for x in events]==['status','claim','done']
    assert events[-1]['result']['claims'][0]['quote']==content.decode()
    assert a.get('/api/v1/conversations/'+i).json()[0]['answer']['status']=='complete'
    assert a.get('/api/v1/stats').json()['requests']==1
    assert b.post('/api/v1/search',json={'question':'hours'}).json()==[]
    assert b.post('/api/v1/ask/stream',json={'question':'hours','conversation_id':i}).status_code==404
    assert a.post('/api/v1/ask',json={'question':'What is the salary policy?'}).json()['abstained']
