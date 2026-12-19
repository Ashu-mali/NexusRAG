import pytest
@pytest.fixture(autouse=True)
def isolated_storage(monkeypatch, tmp_path):
    monkeypatch.delenv('DATABASE_URL',raising=False)
    monkeypatch.delenv('QDRANT_URL',raising=False)
    monkeypatch.setenv('NEXUS_DATA',str(tmp_path))
    monkeypatch.setenv("NEXUS_SECRET","test-only-ephemeral-secret-never-use-in-production")
