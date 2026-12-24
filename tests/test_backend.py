import sqlite3
from unittest.mock import MagicMock

import pymupdf
import pytest
from fastapi.testclient import TestClient

from backend import analysis, extract, history
from backend.main import app

TEXT = "We share your personal information with advertising partners for marketing purposes."
real = pytest.mark.skipif(not (analysis.ROOT / "models/phase32/LR-hybrid-1.joblib").exists(),
                          reason="Local classifier required")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "DB", tmp_path / "test.sqlite3")
    with TestClient(app) as test:
        yield test


@real
def test_history_and_rules(client):
    def post(text, query=""):
        response = client.post("/analyze/text"+query, json={"text": text})
        assert response.status_code == 200, response.text
        return response.json()
    unsaved = post(TEXT)
    assert unsaved["model"] == "LR-hybrid-1" and unsaved["id"] is None
    assert "bilstm_categories" not in unsaved["clauses"][0]
    assert not history.DB.exists()
    first = post(TEXT, "?save=true&website_name=Example")
    assert client.get("/analyses").json()[0]["website_name"] == "Example"
    findings = {f["id"]: f for f in first["findings"]}
    assert findings["sharing"]["evidence"] == [{"clause_id": 1, "text": TEXT}]
    assert findings["retention"]["evidence"] == []
    second = post(TEXT+"\nWe retain your information for 30 days.", "?save=true")
    assert len(client.get("/analyses").json()) == 2
    diff = client.post("/compare", json={"before":first["id"], "after":second["id"]})
    assert diff.status_code == 200
    assert "retention" in diff.json()["removed_rules"]
    assert [c["kind"] for c in diff.json()["clause_changes"]] == ["unchanged", "added"]
    path = "/analyses/"+first["id"]
    assert client.get(path).json() == client.get(path+"/report").json() == first
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404
    with sqlite3.connect(history.DB) as db:
        for table in ("clauses", "findings"):
            assert not db.execute(f"SELECT 1 FROM {table} WHERE parent=?", (first["id"],)).fetchone()


def test_negation():
    clause = {"id": 1, "categories": [analysis.LABELS[1]], "text": TEXT.replace("share", "do not share")}
    assert not any(r["id"] == "sharing" for r in analysis.findings([clause]))


@real
def test_pdf(client):
    def upload(data):
        return client.post("/analyze/pdf", files={"file": ("policy.pdf", data, "application/pdf")})
    with pymupdf.open() as doc:
        page = doc.new_page()
        assert upload(doc.tobytes()).status_code == 422
        page.insert_text((25, 70), TEXT)
        result = upload(doc.tobytes())
        assert result.json()["clauses"][0]["text"] == TEXT
    assert upload(b"%PDF-broken").status_code == 422
    assert upload(b"no").status_code == 415
    assert upload(b"x"*(extract.PDF_LIMIT+1)).status_code == 413


def test_limits(client):
    for t, code in [("",422), ("hello world "*20,422), ("data "*32000,413)]:
        assert client.post("/analyze/text", json={"text":t}).status_code == code


def test_unsafe_destinations(client):
    for url in ["file:///private","https://localhost","http://127.0.0.1","http://[::1]",
                "http://169.254.169.254","http://10.0.0.1","https://user@host","https://example.com:22"]:
        assert client.post("/analyze/url", json={"url":url}).status_code == 422


@real
def test_web_and_redirect(client, monkeypatch):
    def resolve(host, *args, **kwargs):
        return [(None,None,None,None,("8.8.8.8" if host=="example.org" else "192.168.1.2",443))]
    monkeypatch.setattr(extract.socket, "getaddrinfo", resolve)
    pool = MagicMock()
    monkeypatch.setattr(extract.urllib3, "HTTPSConnectionPool", pool)
    res = pool.return_value.urlopen.return_value
    res.status = 200
    res.headers = {"Content-Type":"text/html"}
    res.stream.return_value = [f"<meta property='og:site_name' content='Example Site'><main><p>{TEXT}</p><script>hidden</script></main>".encode()]
    def request():
        return client.post("/analyze/url", json={"url":"https://example.org/privacy"})
    result = request().json()
    assert result["clauses"][0]["text"] == TEXT
    assert result["website_name"] == "Example Site"
    pool.assert_called_with("8.8.8.8", server_hostname="example.org", assert_hostname="example.org")
    res.status = 302
    res.headers = {"Location":"https://private.example/"}
    assert request().status_code == 422
    assert pool.call_count == 2


def test_missing_model(client, monkeypatch):
    monkeypatch.setattr(analysis, "load", MagicMock(side_effect=FileNotFoundError))
    assert client.post("/analyze/text", json={"text": TEXT}).status_code == 503


@real
@pytest.mark.skipif(not (analysis.ROOT / "models/bilstm/config.json").exists(),
                    reason="Academic model required")
def test_academic_comparison(client):
    regular = client.post("/analyze/text", json={"text": TEXT}).json()
    result = client.post("/analyze/text?academic=true", json={"text": TEXT}).json()
    assert result["academic_comparison"]
    assert isinstance(result["clauses"][0]["bilstm_categories"], list)
    assert result["category_counts"] == regular["category_counts"]
    assert result["findings"] == regular["findings"]

@real
def test_inferred_policy_name(client):
    result = client.post("/analyze/text?save=true",
                         json={"text": "Example Co Privacy Policy\n" + TEXT}).json()
    assert result["website_name"] == "Example Co"
    assert client.get("/analyses").json()[0]["website_name"] == "Example Co"


def test_oversized_url(client):
    response = client.post("/analyze/url", json={"url": "https://example.org/" + "a" * 4096})
    assert response.status_code == 422


def test_oversized_request_body(client):
    response = client.post("/analyze/text", json={"text": "x" * 1000001})
    assert response.status_code == 413
