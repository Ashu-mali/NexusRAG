import pytest, io, fitz
from docx import Document
from fastapi.testclient import TestClient
from main import app,chunk
@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('NEXUS_DATA',str(tmp_path)); c=TestClient(app); r=c.post('/api/v1/auth/register',json={'email':'test@example.com','password':'test-password-123'}); assert r.status_code==201; c.headers['Authorization']='Bearer '+r.json()['token']; return c
def upload(c,name,raw): return c.post('/api/v1/documents/upload',files={'file':(name,raw)})
def test_health(client): assert client.get('/api/v1/health').json()=={'status':'ok'}
def test_lifecycle(client):
    r=upload(client,'a.txt',b'hello world'); assert r.status_code==201; i=r.json()['id']; assert upload(client,'b.txt',b'hello world').status_code==409
    assert client.get(f'/api/v1/documents/{i}/chunks').json()[0]['text']=='hello world'; assert client.get('/api/v1/stats').json()['documents']==1
    assert client.delete(f'/api/v1/documents/{i}').status_code==200; assert client.get(f'/api/v1/documents/{i}/chunks').status_code==404
@pytest.mark.parametrize('name,raw,status',[('a.exe',b'x',415),('a.txt',b'',422),('a.pdf',b'bad',422),('a.txt',b'\xff',422)])
def test_invalid(client,name,raw,status): assert upload(client,name,raw).status_code==status
def test_pdf(client):
    with fitz.open() as d:
        d.new_page().insert_text((50,50),'Sample policy'); raw=d.tobytes()
    i=upload(client,'a.pdf',raw).json()['id']; assert client.get(f'/api/v1/documents/{i}/chunks').json()[0]['source']=='Page 1'
def test_docx(client):
    d=Document(); d.add_paragraph('Sample policy'); b=io.BytesIO(); d.save(b); assert upload(client,'a.docx',b.getvalue()).status_code==201
def test_chunk():
    t='x'*2500; rows=list(chunk(t)); assert rows[1][0]==850; assert rows[-1][1]==len(t); assert all(t[a:b]==s for a,b,s in rows)
