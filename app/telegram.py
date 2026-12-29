"""Telegram bot: receives messages and replies with a fact check."""
import hmac
import logging
import os
from collections import deque
from contextlib import asynccontextmanager

import httpx
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request

from app.image import read_image
from app.main import allowed
from app.verify import check

seen = deque(maxlen=1000)
HELLO = ("Hi! Send me a health claim or an article link and I will check it "
         "against published research. Please don't send personal health details. "
         "I can be wrong and I don't give medical advice.")


def telegram(method: str, data: dict):
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/{method}"
    r = httpx.post(url, json=data, timeout=30)
    if r.status_code != 200:  # never log the URL: it contains the token
        logging.error("Telegram %s failed: %s", method, r.status_code)


@asynccontextmanager
async def lifespan(app):
    site = os.getenv("RENDER_EXTERNAL_URL")  # Render fills this in itself
    if site:
        telegram("setWebhook", {"url": f"{site}/telegram",
                                "secret_token": os.environ["TELEGRAM_SECRET"]})
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/")
def home():
    return {"status": "MedVerify is running"}


def reply(chat_id: int, text: str):
    if not text:
        answer = "For now I can only read text and article links."
    elif text.startswith("/"):
        answer = HELLO
    elif not allowed(str(chat_id)):
        answer = "You've reached the limit of 10 checks per hour. Please try later."
    else:
        try:
            answer = check(text).replace("*", "").replace("_Automated", "Automated").rstrip("_")
        except Exception as error:
            logging.error("Check failed: %s", type(error).__name__)
            answer = "Sorry, I couldn't check that right now. Please try again in a minute."
    telegram("sendMessage", {"chat_id": chat_id, "text": answer[:4000]})


def reply_photo(chat_id: int, file_id: str):
    try:
        token = os.environ["TELEGRAM_TOKEN"]
        info = httpx.get(f"https://api.telegram.org/bot{token}/getFile",
                         params={"file_id": file_id}, timeout=30).json()
        picture = httpx.get(f"https://api.telegram.org/file/bot{token}/"
                            f"{info['result']['file_path']}", timeout=60)
        picture.raise_for_status()
        text = read_image(picture.content)
    except Exception as error:
        logging.error("Image failed: %s", type(error).__name__)
        text = ""
    if text:
        reply(chat_id, text.lstrip("/"))
    else:
        telegram("sendMessage", {"chat_id": chat_id, "text":
                 "I couldn't read a health claim in that picture. Try a clearer screenshot."})


@app.post("/telegram")
async def receive(request: Request, tasks: BackgroundTasks):
    secret = os.getenv("TELEGRAM_SECRET", "")
    given = request.headers.get("x-telegram-bot-api-secret-token", "")
    if not secret or not hmac.compare_digest(secret.encode(), given.encode()):
        raise HTTPException(403)
    update = await request.json()
    message = update.get("message")
    if message and update.get("update_id") not in seen:
        seen.append(update.get("update_id"))
        if message.get("photo") and allowed(f"photo{message['chat']['id']}"):
            tasks.add_task(reply_photo, message["chat"]["id"], message["photo"][-1]["file_id"])
            return {"ok": True}
        tasks.add_task(reply, message["chat"]["id"],
                       message.get("text") or message.get("caption") or "")
    return {"ok": True}
