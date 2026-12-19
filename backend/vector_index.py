"""Optional Qdrant vector ranking; authoritative chunk membership comes from metadata."""
import os,uuid,hashlib
from retrieval import cosine

def collection_name(model):
    namespace=os.getenv('NEXUS_VECTOR_NAMESPACE','')
    key=(namespace+'::'+model) if namespace else model
    return 'nexus_'+hashlib.sha256(key.encode()).hexdigest()[:16]

def rank(query,rows,cached,model):
    url=os.getenv('QDRANT_URL')
    if not url:return sorted(range(len(rows)),key=lambda i:-cosine(query,cached[rows[i]['id']]))[:30]
    from qdrant_client import QdrantClient,models
    collection=collection_name(model)
    client=QdrantClient(url=url,timeout=30)
    try:
        if not client.collection_exists(collection):client.create_collection(collection,vectors_config=models.VectorParams(size=len(query),distance=models.Distance.COSINE))
        ids=[r['id'] for r in rows];lookup={v:i for i,v in enumerate(ids)}
        for start in range(0,len(ids),128):
            client.upsert(collection,[models.PointStruct(id=i,vector=cached[i]) for i in ids[start:start+128]],wait=True)
        hits=client.query_points(collection,query=query,query_filter=models.Filter(must=[models.HasIdCondition(has_id=ids)]),limit=min(30,len(ids))).points
        return [lookup[str(h.id)] for h in hits if str(h.id) in lookup]
    finally:client.close()
