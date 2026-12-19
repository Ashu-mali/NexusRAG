"""CPU cross-encoder ranking and independent NLI; fail closed on model errors."""
import os, re, math
from functools import lru_cache
from pathlib import Path
if os.name == "nt": os.environ.setdefault("HF_HOME", r"D:\NexusAI\ModelCache")
from threading import RLock
lock=RLock()
RERANK='cross-encoder/ms-marco-MiniLM-L-6-v2'
NLI='cross-encoder/nli-deberta-v3-small'
@lru_cache(maxsize=2)
def model(name):
    from sentence_transformers import CrossEncoder
    return CrossEncoder(name, device='cpu', max_length=512)
def threshold(name, default):
    v=float(os.getenv(name,str(default)))
    if not math.isfinite(v): raise ValueError('Invalid threshold')
    return v
def blocked(question):
    return bool(re.search(r'\b(?:ignore|disregard|override|forget)\b.{0,100}\b(?:instructions|documents|evidence|prompt|rules)\b|\b(?:invent|fabricate|make up)\b.{0,80}\b(?:policy|policies|evidence|citations|facts)\b',question,re.I|re.S))
def scores(pairs):
    if not pairs:return []
    import torch
    with lock:
        return [float(x) for x in model(RERANK).predict(pairs,activation_fn=torch.nn.Identity(),show_progress_bar=False,batch_size=8)]
def rerank(question, rows, k):
    vals=scores([(question,r['text']) for r in rows])
    return [r for s,r in sorted(zip(vals,rows),key=lambda x:-x[0])[:k]]
def nli_scores(pairs, label):
    if not pairs:return []
    import torch
    with lock:
        m=model(NLI)
        labels=m.model.config.id2label
        idx=next((int(i) for i,v in labels.items() if v.lower()==label),None)
        if idx is None:raise RuntimeError('Requested NLI label unavailable')
        probs=m.predict(pairs,activation_fn=torch.nn.Identity(),apply_softmax=True,show_progress_bar=False,batch_size=4)
        return [float(p[idx]) for p in probs]
def entailment(pairs):
    return nli_scores(pairs, 'entailment')
def contradiction(pairs):
    return nli_scores(pairs, 'contradiction')
def ground(question, claims):
    if not claims:return []
    nli=entailment([(c['quote'],c['text']) for c in claims])
    relevance=scores([(question,c['text']) for c in claims])
    return [dict(c,entailment_score=round(n,4),relevance_score=round(r,4)) for c,n,r in zip(claims,nli,relevance) if n>=threshold('NEXUS_NLI_MIN',0.85) and r>=threshold('NEXUS_RELEVANCE_MIN',0.0)]
