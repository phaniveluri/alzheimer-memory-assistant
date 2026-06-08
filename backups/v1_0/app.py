import json
import os
import re
import threading
import time

import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


def load_assistant_functions():
    namespace = {
        "json": json,
        "os": os,
        "re": re,
        "requests": requests,
        "time": time,
    }

    with open("assistant.py", "r") as file:
        source = file.read()

    start = source.index("STOPWORDS =")
    end = source.index("def main():")
    exec(source[start:end], namespace)
    return namespace


assistant = load_assistant_functions()
memory_lock = threading.Lock()
app = FastAPI(title="Alzheimer's Memory Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory="web"), name="static")


@app.get("/")
def read_index():
    return FileResponse("web/index.html")


@app.get("/style.css")
def read_style():
    return FileResponse("web/style.css")


@app.get("/script.js")
def read_script():
    return FileResponse("web/script.js")


class AskRequest(BaseModel):
    text: str


def is_question(text):
    lower = text.lower().strip()
    return (
        lower.endswith("?")
        or lower.startswith("who ")
        or lower.startswith("where ")
        or lower.startswith("where's ")
        or lower.startswith("when ")
        or lower.startswith("what ")
        or "who is" in lower
        or "where is" in lower
        or "where are" in lower
        or "when is" in lower
        or "when are" in lower
    )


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
