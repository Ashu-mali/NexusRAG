from fastapi.testclient import TestClient
from main import app
import pytest
@pytest.fixture
def users(tmp_path,monkeypatch):
    monkeypatch.setenv('NEXUS_DATA',str(tmp_path));monkeypatch.delenv('DATABASE_URL',raising=False)
    clients=[]
    for email in ['a@example.com','b@example.com']:
        c=TestClient(app);r=c.post('/api/v1/auth/register',json={'email':email,'password':'strong-password'});assert r.status_code==201;c.headers['Authorization']='Bearer '+r.json()['token'];clients.append(c)
    return clients

def test_isolation(users):
    a,b=users;r=a.post('/api/v1/documents/upload',files={'file':('secret.txt',b'private document')});i=r.json()['id']
    assert b.get('/api/v1/documents').json()==[]
    assert b.get(f'/api/v1/documents/{i}/chunks').status_code==404
    assert b.delete(f'/api/v1/documents/{i}').status_code==404
    assert b.post('/api/v1/documents/upload',files={'file':('same.txt',b'private document')}).status_code==201
    assert a.get('/api/v1/stats').json()['documents']==1

def test_auth(users):
    a,b=users;assert TestClient(app).get('/api/v1/documents').status_code==401
    assert a.post('/api/v1/auth/login',json={'email':'a@example.com','password':'wrong-password'}).status_code==401
    assert a.post('/api/v1/auth/login',json={'email':'a@example.com','password':'strong-password'}).status_code==200
    assert a.get('/api/v1/documents',headers={'Authorization':'Bearer invalid'}).status_code==401

def test_conversation_isolation(users):
    a,b=users;i=a.post('/api/v1/conversations').json()['id'];assert a.get('/api/v1/conversations/'+i).json()==[]
    assert b.get('/api/v1/conversations/'+i).status_code==404
    assert b.post('/api/v1/ask/stream',json={'question':'hello','conversation_id':i}).status_code==404

def test_stream(users,monkeypatch):
    import main
    a,b=users;monkeypatch.setattr(main,'pipeline',lambda q,uid:{'claims':[{'text':'verified'}],'abstained':False})
    import json
    r=a.post('/api/v1/ask/stream',json={'question':'hello'});assert [json.loads(x)['type'] for x in r.text.splitlines()]==['status','claim','done']

def test_expired_token(users):
    import jwt,time,auth
    a,_=users
    old=a.headers['Authorization'].split(' ',1)[1]
    payload=jwt.decode(old,auth.secret(),algorithms=['HS256'],issuer='nexusrag')
    payload['exp']=int(time.time())-5
    expired=jwt.encode(payload,auth.secret(),algorithm='HS256')
    assert a.get('/api/v1/documents',headers={'Authorization':'Bearer '+expired}).status_code==401
    assert a.post('/api/v1/ask/stream',headers={'Authorization':'Bearer '+expired},json={'question':'hello'}).status_code==401
