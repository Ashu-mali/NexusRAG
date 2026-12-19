"""Portable SQLAlchemy storage, with PostgreSQL as the Compose default."""
import os
from pathlib import Path
from functools import lru_cache
from sqlalchemy import create_engine, text
from contextlib import contextmanager
DDL = [
 'CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)',
 'CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id), name TEXT, size INTEGER, sha TEXT, created TEXT, UNIQUE(owner,sha))',
 'CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY, document_id TEXT REFERENCES documents(id) ON DELETE CASCADE, idx INTEGER, source TEXT, start INTEGER, "end" INTEGER, text TEXT)',
 'CREATE TABLE IF NOT EXISTS embeddings(chunk_id TEXT REFERENCES chunks(id) ON DELETE CASCADE, model TEXT, vector TEXT, PRIMARY KEY(chunk_id,model))',
 'CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id), history TEXT NOT NULL)',
 'CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id), latency INTEGER, abstained INTEGER)']
@lru_cache(maxsize=8)
def engine(url):
    e=create_engine(url,pool_pre_ping=True)
    if url.startswith('sqlite'):
        from sqlalchemy import event
        @event.listens_for(e,'connect')
        def fk(conn,_): conn.execute('PRAGMA foreign_keys=ON')
    with e.begin() as c:
        for ddl in DDL:c.execute(text(ddl))
    return e
@contextmanager
def db():
    url=os.getenv('DATABASE_URL')
    if not url:
        root=Path(os.getenv('NEXUS_DATA',str(Path(__file__).parent/'data')));root.mkdir(parents=True,exist_ok=True)
        url='sqlite:///'+str(root/'nexus_v2.db')
    with engine(url).begin() as c:yield c

def execute(c,sql,**params):return c.execute(text(sql),params)
