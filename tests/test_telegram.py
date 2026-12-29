from fastapi.testclient import TestClient

from app import telegram as bot


def test_telegram_secret_and_reply(monkeypatch):
    sent = []
    monkeypatch.setenv("TELEGRAM_SECRET", "test")
    monkeypatch.setattr(bot, "check", lambda text: "*Result:* checked")
    monkeypatch.setattr(bot, "telegram", lambda method, data: sent.append(data["text"]))
    client = TestClient(bot.app)
    update = {"update_id": 1, "message": {"chat": {"id": 5}, "text": "claim"}}
    assert client.post("/telegram", json=update).status_code == 403
    good = {"x-telegram-bot-api-secret-token": "test"}
    assert client.post("/telegram", json=update, headers=good).status_code == 200
    assert sent == ["Result: checked"]
