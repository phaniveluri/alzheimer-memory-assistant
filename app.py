import json
import os
import re
import threading
import time
from pathlib import Path

import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(path):
        if not path.exists():
            return

        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
CONFIG_PATH = BASE_DIR / "config.json"

load_dotenv(BASE_DIR / ".env")

HOST = os.getenv("HOST", "0.0.0.0")
try:
    PORT = int(os.getenv("PORT", "8001"))
except ValueError:
    PORT = 8001


def load_assistant_functions():
    namespace = {
        "json": json,
        "os": os,
        "re": re,
        "requests": requests,
        "time": time,
    }

    with open(BASE_DIR / "assistant.py", "r", encoding="utf-8") as file:
        source = file.read()

    start = source.index("STOPWORDS =")
    end = source.index("def main():")
    exec(source[start:end], namespace)
    return namespace


def load_caregiver_pin():
    environment_pin = os.getenv("CAREGIVER_PIN")
    if environment_pin:
        return environment_pin

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as file:
            config = json.load(file)
    except FileNotFoundError:
        return "1234"

    return str(config.get("caregiver_pin", "1234"))


assistant = load_assistant_functions()
memory_lock = threading.Lock()
app = FastAPI(title="Alzheimer's Memory Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/")
def read_index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/style.css")
def read_style():
    return FileResponse(WEB_DIR / "style.css")


@app.get("/script.js")
def read_script():
    return FileResponse(WEB_DIR / "script.js")


@app.get("/health")
def health():
    return {"status": "ok"}


class AskRequest(BaseModel):
    text: str


class CaregiverAuthRequest(BaseModel):
    pin: str


def is_question(text):
    lower = text.lower().strip()
    return (
        lower.endswith("?")
        or lower.startswith("who ")
        or lower.startswith("where ")
        or lower.startswith("where's ")
        or lower.startswith("when ")
        or lower.startswith("what ")
        or lower.startswith("any ")
        or "reminder" in lower
        or "who is" in lower
        or "where is" in lower
        or "where are" in lower
        or "when is" in lower
        or "when are" in lower
    )


@app.post("/auth/caregiver")
def auth_caregiver(request: CaregiverAuthRequest):
    if request.pin == load_caregiver_pin():
        return {"ok": True}

    return {"ok": False, "error": "Invalid PIN"}


@app.post("/ask")
def ask(request: AskRequest):
    text = request.text.strip()

    if text == "":
        return {"answer": "Ignored."}

    if assistant["detect_confusion"](text):
        return {"answer": assistant["generate_comfort_response"](text)}

    if assistant["is_summary_request"](text):
        memories = assistant["load_memories"]()
        return {"answer": assistant["generate_daily_summary"](memories)}

    if is_question(text):
        return {"answer": assistant["answer_question"](text)}

    memory = assistant["extract_memory_with_ai"](text)

    if assistant["is_useful_memory"](memory, text):
        with memory_lock:
            message = assistant["save_or_update"](memory)
        return {"answer": message}

    return {"answer": "Ignored."}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host=HOST, port=PORT)
