import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from app import main, verify
from app.fetch import is_safe_url

client = TestClient(main.app)


def post(body, secret):
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return client.post("/webhook", content=body, headers={"x-hub-signature-256": signature})


def test_private_addresses_are_blocked():
    assert not is_safe_url("http://127.0.0.1/")
    assert not is_safe_url("http://169.254.169.254/")
    assert not is_safe_url("file:///etc/passwd")


def test_signature_and_reply(monkeypatch):
    sent = []
    monkeypatch.setenv("APP_SECRET", "test")
    monkeypatch.setattr(main, "check", lambda text: "checked")
    monkeypatch.setattr(main, "send", lambda to, text: sent.append(text))
    message = {"id": "1", "from": "910000000000", "type": "text", "text": {"body": "hi"}}
    body = json.dumps({"entry": [{"changes": [{"value": {"messages": [message]}}]}]}).encode()
    assert post(body, "wrong").status_code == 403
    assert post(body, "test").status_code == 200
    assert sent == ["checked"]


def test_no_source_means_no_verdict(monkeypatch):
    monkeypatch.setattr(verify, "extract_claim", lambda m: {"claim": "X cures Y"})
    monkeypatch.setattr(verify, "search_papers", lambda q: [{"link": "l"}])
    monkeypatch.setattr(verify, "judge", lambda *a: {"verdict": "SUPPORTED", "sources": [9]})
    assert "Not enough evidence" in verify.check("X cures Y")
