"""WhatsApp webhook."""
import hashlib
import hmac
import json
import logging
import os
import time
from collections import defaultdict, deque

import httpx
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse

from app.verify import check

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
seen = deque(maxlen=1000)     # message ids already handled
usage = defaultdict(deque)    # hashed sender -> recent request times
LIMIT_PER_HOUR = 10


@app.get("/")
def home():
    return {"status": "MedVerify is running"}


@app.get("/webhook")
def verify_webhook(request: Request):
    q = request.query_params
    token = os.getenv("VERIFY_TOKEN")
    if token and q.get("hub.mode") == "subscribe" and q.get("hub.verify_token") == token:
        return PlainTextResponse(q.get("hub.challenge", ""))
    raise HTTPException(403)


def signature_ok(body: bytes, header: str) -> bool:
    secret = os.getenv("APP_SECRET", "")
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return bool(secret) and hmac.compare_digest(expected.encode(), header.encode())


def allowed(sender: str) -> bool:
    key = hashlib.sha256(sender.encode()).hexdigest()
    times, now = usage[key], time.time()
    while times and now - times[0] > 3600:
        times.popleft()
    if len(times) >= LIMIT_PER_HOUR:
        return False
    times.append(now)
    return True


def send(to: str, text: str):
    r = httpx.post(
        f"https://graph.facebook.com/{os.getenv('GRAPH_VERSION', 'v23.0')}/"
        f"{os.environ['PHONE_NUMBER_ID']}/messages",
        headers={"Authorization": f"Bearer {os.environ['WHATSAPP_TOKEN']}"},
        json={"messaging_product": "whatsapp", "to": to, "type": "text",
              "text": {"body": text[:4000]}},
        timeout=30,
    )
    if r.status_code >= 400:
        logging.error("WhatsApp send failed: %s %s", r.status_code, r.json().get("error", {}).get("message"))


def reply(sender: str, message: dict):
    if not allowed(sender):
        return  # stay silent: saves your free quota
    try:
        if message.get("type") != "text":
            answer = "For now I can only read text and article links."
        else:
            answer = check(message["text"]["body"])
    except Exception as error:  # log the error type only, never the user's message
        logging.error("Check failed: %s", type(error).__name__)
        answer = "Sorry, I couldn't check that right now. Please try again later."
    send(sender, answer)


@app.post("/webhook")
async def receive(request: Request, tasks: BackgroundTasks):
    body = await request.body()
    if len(body) > 100_000:
        raise HTTPException(413)
    if not signature_ok(body, request.headers.get("x-hub-signature-256", "")):
        raise HTTPException(403)
    for entry in json.loads(body).get("entry", []):
        for change in entry.get("changes", []):
            for message in change.get("value", {}).get("messages", []):
                if message["id"] not in seen:
                    seen.append(message["id"])
                    tasks.add_task(reply, message["from"], message)
    return {"ok": True}
