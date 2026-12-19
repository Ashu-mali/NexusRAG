import uuid
from qdrant_client import QdrantClient
import qdrant_client
from vector_index import rank

def test_qdrant_real_local_filter(monkeypatch):
    """Actual Qdrant local client, not a remote server or mocked search."""
    c=QdrantClient(':memory:')
    # Reuse same local index to prove an older tenant's nearest match is excluded.
    monkeypatch.setattr(qdrant_client,'QdrantClient',lambda **kw:c)
    monkeypatch.setattr(c,'close',lambda:None)
    monkeypatch.setenv('QDRANT_URL','http://unused')
    a,b=str(uuid.uuid4()),str(uuid.uuid4())
    assert rank([1.,0.],[{'id':a}],{a:[1.,0.]},'test')==[0]
    assert rank([1.,0.],[{'id':b}],{b:[0.,1.]},'test')==[0]
