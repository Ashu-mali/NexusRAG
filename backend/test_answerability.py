import json
from answerability import verify
import answerability as a

E=[{'id':'a','name':'policy.txt','source':'Text','text':'Staff may request up to twelve hours per month. Submit requests to the office.'}]
Q='How many hours per month may staff request?'
C=[{'text':'Staff may request up to twelve hours per month.','source_id':'a','quote':'Staff may request up to twelve hours per month.'}]
class Client:
    model='mock'
    def __init__(self,*reviews):self.reviews=iter(reviews);self.calls=0
    def post(self,path,payload):
        self.calls+=1
        assert payload['format']['properties']['status']
        return {'message':{'content':json.dumps(next(self.reviews))}}
def test_complete():
    c=Client({'status':'complete','missing':[],'conflict':[]})
    assert verify(c,Q,C,E).status=='complete' and c.calls==1
def test_bare_conflict_retry():
    c=Client({'status':'conflicting'},{'status':'complete'})
    assert verify(c,Q,C,E).status=='complete' and c.calls==2
def test_bare_partial_retry():
    c=Client({'status':'partial'},{'status':'complete'})
    assert verify(c,Q,C,E).status=='complete'
def test_invalid_twice():
    assert verify(Client({},{}),Q,C,E).status=='uncertain'
def test_review_disagreement():
    c=Client({'status':'partial','missing':['deadline']},{'status':'complete'})
    assert verify(c,Q,C,E).status=='uncertain'
def test_confirmed_partial():
    v={'status':'partial','missing':['deadline']}
    assert verify(Client(v,v),Q,C,E).status=='partial'
def test_missing_approval():
    v={'status':'unsupported','missing':['approval authority']}
    assert verify(Client(v,v),'Who approves requests?',C,E).status=='unsupported'
def test_empty():assert verify(None,Q,[],E).status=='unsupported'
def conflict_case(left_id='a'):
    other={'id':'b','text':'Staff may request at most two hours per month.','name':'other.txt','source':'Text'}
    review={'status':'conflicting','conflict':[{'source_id':left_id,'quote':C[0]['quote']},{'source_id':'b','quote':other['text']}]}
    return review,E+[other]
def test_fabricated_conflict():
    v,e=conflict_case('fake')
    assert verify(Client(v,v),Q,C,e).status=='uncertain'
def test_conflict_needs_neural_confirmation(monkeypatch):
    v,e=conflict_case()
    monkeypatch.setattr(a,'scores',lambda pairs:[5,5])
    monkeypatch.setattr(a,'contradiction',lambda pairs:[.1,.1])
    assert verify(Client(v,v),Q,C,e).status=='uncertain'
    monkeypatch.setattr(a,'contradiction',lambda pairs:[.99,.98])
    decision=verify(Client(v),Q,C,e)
    assert decision.status=='conflicting'
    assert [x['name'] for x in decision.conflicts]==['policy.txt','other.txt']

# The direct route must match the requested modality, action, subject, unit and
# scope rather than a policy-specific word or hardcoded numerical answer.
def direct_fixture(question='How many tickets per week may staff request?',
                   quote='Staff may request up to seven tickets per week.',
                   surrounding='',
                   answer=None):
    return (question,
            [{'text':answer or quote,'quote':quote,'source_id':'a',
              'entailment_score':0.98,'relevance_score':5.0}],
            [{'id':'a','text':quote+surrounding,'name':'file.txt','source':'Text'}])

def test_direct_quantity_skips_unnecessary_model_review(monkeypatch):
    monkeypatch.setattr(a,'contradiction',lambda pairs:[0.01]*len(pairs))
    q,c,e=direct_fixture(surrounding=' Requests go to the office.')
    client=Client({'status':'partial','missing':['approval']},{'status':'complete'})
    decision=verify(client,q,c,e)
    assert decision.status=='complete' and decision.reason=='exact_quantity_coverage'
    assert decision.attempts==0 and client.calls==0

def test_reported_remote_work_regression(monkeypatch):
    monkeypatch.setattr(a,'contradiction',lambda pairs:[0.01]*len(pairs))
    q,c,e=direct_fixture(
        'How many days of remote work per month may employees request?',
        'Employees may request up to five days of remote work per month.',
        ' Requests must be submitted to the team manager at least two business days in advance. Equipment requests require approval from the IT department.')
    e[0]['text']='FICTIONAL SAMPLE — Northstar Research\n'+e[0]['text']
    decision=verify(Client(),q,c,e)
    assert decision.status=='complete' and decision.reason=='exact_quantity_coverage'

import pytest
@pytest.mark.parametrize('question,quote',[
    ('How many tickets per week may staff request?','Staff may request up to seven tickets per month.'),
    ('How many tickets per week may staff request?','Staff must request seven tickets per week.'),
    ('How many tickets per week may staff request?','Managers may request seven tickets per week.'),
    ('How many tickets may Bob give Alice?','Alice may give Bob five tickets.'),
    ('How many tickets per week may staff request and when?','Staff may request seven tickets per week.'),
    ('Who approves requests?','Staff may request seven tickets per week.'),
    ('How many tickets per week may staff request?','Staff may request seven tickets per week if approved.'),
])
def test_direct_quantity_requires_full_question_scope(question,quote):
    q,c,e=direct_fixture(question,quote)
    assert not a.direct_quantity(q,c,e)

def test_direct_quantity_defers_conflicts_and_qualifiers(monkeypatch):
    monkeypatch.setattr(a,'contradiction',lambda pairs:[0.01]*len(pairs))
    q,c,e=direct_fixture(surrounding=' Staff may request at most nine tickets per week.')
    assert not a.direct_quantity(q,c,e)
    q,c,e=direct_fixture(surrounding=' However, that limit no longer applies.')
    assert not a.direct_quantity(q,c,e)
    q,c,e=direct_fixture(surrounding=' The permitted weekly limit is nine.')
    monkeypatch.setattr(a,'contradiction',lambda pairs:[0.92]*len(pairs))
    assert not a.direct_quantity(q,c,e)

def test_direct_quantity_requires_exact_grounded_sentence():
    q,c,e=direct_fixture(answer='Staff are guaranteed seven tickets per week.')
    assert not a.direct_quantity(q,c,e)
    q,c,e=direct_fixture()
    e[0]['text']='It is false that '+e[0]['text']
    assert not a.direct_quantity(q,c,e)
    q,c,e=direct_fixture()
    c[0]['entailment_score']=0.1
    assert not a.direct_quantity(q,c,e)
    q,c,e=direct_fixture()
    e.append({'id':'b','text':'Another policy'})
    assert not a.direct_quantity(q,c,e)

from acceptance import SAMPLE

def full_sample():
    return [{'id':'any-new-source-id','text':SAMPLE,'name':'sample_policy.txt','source':'Text'}]

@pytest.mark.parametrize('question,kind,answer_piece',[
    ('How many days of remote work per month may employees request?','quantity','up to five days of remote work per month'),
    ('What is the minimum advance notice for remote work?','deadline','at least two business days in advance'),
])
def test_extract_full_live_fixture_without_unrelated_nli(question,kind,answer_piece,monkeypatch):
    def fail_if_called(pairs):
        pytest.fail('Unrelated non-competing policy facts must not be sent to contradiction')
    monkeypatch.setattr(a,'contradiction',fail_if_called)
    result=a.extract_direct(question,full_sample())
    assert result is not None
    got,claim=result
    assert got==kind and answer_piece in claim['text']
    assert claim['text']==claim['quote'] and claim['quote'] in SAMPLE

@pytest.mark.parametrize('text',[
    'Employees may request up to seven days of conference leave per month. Equipment requests must be submitted at least two business days in advance.',
    'Employees may request equipment for conference leave. Requests must be submitted at least two business days in advance.',
    'Conference leave and equipment purchases are permitted. Requests must be submitted at least two business days in advance.',
    'For conference leave expenses, receipts must be submitted at least two business days in advance.',
    'Conference leave requests must be submitted at least two business days in advance if the supervisor has approved.',
    'Conference leave requests must be submitted two business days in advance.',
    'Employees may request conference leave.\nRequests must be submitted at least two business days in advance.',
])
def test_deadline_declines_wrong_scope_or_qualifier(text):
    e=[{'id':'b','text':text,'name':'other.txt','source':'Text'}]
    assert a.extract_direct('What is the minimum advance notice for conference leave?',e) is None

def test_deadline_explicit_subject_and_different_quantity():
    e=[{'id':'b','text':'Conference leave requests must be submitted at least six working days in advance.','name':'other.txt','source':'Text'}]
    kind,claim=a.extract_direct('What is the minimum advance notice for conference leave?',e)
    assert kind=='deadline' and 'six working days' in claim['quote']

def test_deadline_declines_two_competing_deadlines():
    e=[{'id':'b','text':'Conference leave requests must be submitted at least six working days in advance. Conference leave requests must be submitted at least three working days in advance.','name':'other.txt','source':'Text'}]
    assert a.extract_direct('What is the minimum advance notice for conference leave?',e) is None
