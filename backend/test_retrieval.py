import json
from retrieval import bm25,cosine,rrf,validate

def test_bm25():assert bm25('leave',['annual leave policy','computer hardware'])[0]>0 and bm25('leave',['annual leave policy','computer hardware'])[1]==0
def test_cosine():assert cosine([1,0],[1,0])==1 and cosine([1,0],[0,1])==0
def test_rrf():assert rrf([['a','b'],['b','c']])[0]=='b'
def test_citations():
    e=[{'id':'a','name':'policy','source':'Page 1','text':'Employees receive twenty days of leave.'}]
    raw=json.dumps({'claims':[{'text':'Twenty days','source_id':'a','quote':'twenty days of leave'},{'text':'Fake','source_id':'a','quote':'thirty days of leave'}]})
    assert len(validate(raw,e))==1
