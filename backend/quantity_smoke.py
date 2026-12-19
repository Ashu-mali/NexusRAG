"""Run the reported regression in an isolated synthetic workspace."""
import json
import re
import time
import uuid
from fastapi.testclient import TestClient
from acceptance import isolated, SAMPLE

QUESTION = 'How many days of remote work per month may employees request?'

def run():
    with isolated():
        from main import app
        with TestClient(app) as client:
            response = client.post('/api/v1/auth/register',json={
                'email':uuid.uuid4().hex+'@example.test','password':uuid.uuid4().hex})
            response.raise_for_status()
            client.headers['Authorization']='Bearer '+response.json()['token']
            client.post('/api/v1/documents/upload',files={'file':('sample_policy.txt',SAMPLE.encode())}).raise_for_status()
            start=time.perf_counter()
            response=client.post('/api/v1/ask',json={'question':QUESTION})
            if not response.is_success:
                print(json.dumps({'passed':False,'http_status':response.status_code}))
                return False
            result=response.json()
            claims=result.get('claims',[])
            # Require the quantity, scope, exact excerpt, correct source, and
            # complete classification; not merely HTTP success.
            passed=(
                result.get('status')=='complete' and not result.get('abstained') and
                any(re.search(r'\b(?:five|5)\b.*\bdays\b',c['text'],re.I)
                    and re.search(r'\b(?:up to|at most|no more than)\b',c['text'],re.I)
                    and re.search(r'\b(?:per|each) month\b',c['text'],re.I)
                    and re.search(r'\bremote work\b',c['text'],re.I)
                    for c in claims)
                and all(c['quote'] in SAMPLE and c['name']=='sample_policy.txt' for c in claims)
            )
            print(json.dumps({'passed':bool(passed),'status':result.get('status'),
                'reason':result.get('reason'),'claims':claims,
                'related_facts':result.get('related_facts',[]),
                'timings_ms':result.get('timings_ms',{}),
                'elapsed_ms':round((time.perf_counter()-start)*1000)},ensure_ascii=True),flush=True)
            return bool(passed)

if __name__=='__main__':
    raise SystemExit(0 if run() else 1)
