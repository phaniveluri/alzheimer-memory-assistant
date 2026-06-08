import whisper
import joblib
import sounddevice as sd
from scipy.io.wavfile import write
import json
import os
import pyttsx3
import requests
import re
import time
# ---------- SPEAK ----------
def speak(text):
    print(text)

    import subprocess

    subprocess.run([
        "python",
        "edge_speaker.py",
        text
    ])
# ---------- MEMORY ----------
def load_memories():
    memories = []
    if not os.path.exists("structured_memories.json"):
        return memories

    with open("structured_memories.json", "r") as file:
        for line in file:
            try:
                memories.append(json.loads(line))
            except:
                pass
    return memories


def save_memories(memories):
    with open("structured_memories.json", "w") as file:
        for memory in memories:
            file.write(json.dumps(memory) + "\n")


def extract_memory(text):
    lower = text.lower()

    memory = {
        "original_text": text,
        "type": "general",
        "item": "",
        "person": "",
        "relationship": "",
        "event": "",
        "location": "",
        "time": "",
        "date": ""
    }

    if "granddaughter" in lower:
        memory["type"] = "person"
        memory["relationship"] = "granddaughter"
    elif "grandson" in lower:
        memory["type"] = "person"
        memory["relationship"] = "grandson"
    elif "daughter" in lower:
        memory["type"] = "person"
        memory["relationship"] = "daughter"
    elif "son" in lower:
        memory["type"] = "person"
        memory["relationship"] = "son"

    if "visiting" in lower or "visit" in lower:
        memory["type"] = "person_event"
        memory["event"] = "visiting"

    if memory["type"] in ["person", "person_event"]:
        words = text.replace(".", "").replace(",", "").split()
        for word in words:
            if word.istitle():
                memory["person"] = word
                break

    if "pill" in lower or "medicine" in lower or "medication" in lower or "prescription" in lower:
        memory["type"] = "medical"
        memory["item"] = "prescription" if "prescription" in lower else "pills/medicine"

    if "phone" in lower:
        memory["item"] = "phone"
    elif "keys" in lower:
        memory["item"] = "keys"
    elif "wallet" in lower:
        memory["item"] = "wallet"

    if "bathroom shelf" in lower:
        memory["location"] = "bathroom shelf"
    elif "kitchen counter" in lower:
        memory["location"] = "kitchen counter"
    elif "countertop" in lower:
        memory["location"] = "countertop"
    elif "drawer" in lower:
        memory["location"] = "drawer"
    elif "table" in lower:
        memory["location"] = "table"

    if "4am" in lower or "4 am" in lower:
        memory["time"] = "4 AM"
    elif "2pm" in lower or "2 pm" in lower:
        memory["time"] = "2 PM"

    if "monday" in lower:
        memory["date"] = "Monday"
    elif "tuesday" in lower:
        memory["date"] = "Tuesday"
    elif "saturday" in lower:
        memory["date"] = "Saturday"
    elif "sunday" in lower:
        memory["date"] = "Sunday"

    return memory
def extract_memory_with_ai(text):

    prompt = f"""
You are extracting memory for an Alzheimer's assistant.

Return ONLY valid JSON.
No explanation.
No markdown.
Never use null.
Use empty strings for unknown fields.

Sentence: {text}

Return:
{{
  "type": "",
  "person": "",
  "relationship": "",
  "event": "",
  "item": "",
  "location": "",
  "time": "",
  "date": ""
}}
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "qwen2.5:0.5b",
                "prompt": prompt,
                "stream": False
            },
            timeout=30
        )

        raw = response.json()["response"]

        match = re.search(r"\{.*\}", raw, re.DOTALL)

        if not match:
            return extract_memory(text)

        memory = json.loads(match.group(0))

        print("\nAI Extracted:")
        print(memory)

        return memory

    except Exception as e:
        print("AI extraction failed:", e)

        return extract_memory(text)

def normalize_item(item):
    if item in ["pill", "pills", "pills/medicine", "medicine", "medication"]:
        return "pills"
    return item


def normalize_item(item):
    if item in ["pill", "pills", "pills/medicine", "medicine", "medication"]:
        return "pills"
    return item


def save_or_update(new_memory):
    memories = load_memories()

    new_item = normalize_item(new_memory.get("item", ""))

    for i in range(len(memories)):
        old = memories[i]
        old_item = normalize_item(old.get("item", ""))

        if new_memory.get("person") and old.get("person") == new_memory.get("person") and old.get("type") == new_memory.get("type"):
            memories[i] = new_memory
            save_memories(memories)
            return "Updated memory."

        if new_item and old_item == new_item:
            memories[i] = new_memory
            save_memories(memories)
            return "Updated memory."

    memories.append(new_memory)
    save_memories(memories)
    return "Saved memory."
# ---------- QUESTIONS ----------
def answer_question(text):
    import requests

    memories = load_memories()

    if len(memories) == 0:
        return "I do not know yet."

    memory_text = ""

    for i, memory in enumerate(memories, start=1):
        original = memory.get("original_text", "")

        item = memory.get("item", "")
        person = memory.get("person", "")
        relationship = memory.get("relationship", "")
        event = memory.get("event", "")
        location = memory.get("location", "")
        time = memory.get("time", "")
        date = memory.get("date", "")

        memory_text += f"{i}. Original: {original}\n"
        memory_text += f"   Item: {item}\n"
        memory_text += f"   Person: {person}\n"
        memory_text += f"   Relationship: {relationship}\n"
        memory_text += f"   Event: {event}\n"
        memory_text += f"   Location: {location}\n"
        memory_text += f"   Time: {time}\n"
        memory_text += f"   Date: {date}\n\n"

    prompt = f"""
You are a memory assistant.

Answer the user's question using ONLY the saved memories below.
Use both the Original sentence and the structured fields.
If the question asks "where", look for matching items and locations.
If the wording is similar, still match it. For example, "car key" and "my car key" are the same.
If the answer is not in the memories, say only: "I do not know yet."

Be short, gentle, and clear.
Do not explain your reasoning.
Answer in 10 words or fewer.
Return only ONE answer sentence.
Do not list multiple memories.
Choose the single best matching memory.
Do not say "I have a memory of".
Do not add uncertainty if the memory contains the answer.
If location is available, answer directly.
For example:
Question: Where is my car key?
Memory: My car key is in the car.
Answer: Your car key is in the car.

Saved memories:
{memory_text}

Question:
{text}

Answer:
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "qwen2.5:0.5b",
                "prompt": prompt,
                "stream": False
            },
            timeout=60
        )

        answer = response.json()["response"].strip()
        return answer

    except Exception as e:
        print("Ollama answer failed:", e)
        return "I had trouble checking my memories."

# ---------- START ----------
print("Loading Whisper...")
whisper_model = whisper.load_model("tiny")

print("Loading Memory AI...")
memory_model = joblib.load("memory_classifier.pkl")

sample_rate = 16000
seconds = 6

print("Memory assistant started. I will listen continuously. Say stop assistant to quit.")

while True:
    print("\nListening...")
    audio = sd.rec(int(seconds * sample_rate), samplerate=sample_rate, channels=1)
    sd.wait()

    write("assistant_audio.wav", sample_rate, audio)

    start = time.time()

    result = whisper_model.transcribe(
        "assistant_audio.wav",
        fp16=False,
        language="en"
    )

    print("Whisper:", round(time.time() - start, 2), "sec")
    text = result["text"].strip()

    if text == "":
        continue

    print("You said:", text)
    lower = text.lower()

    stop_phrases = [
        "stop assistant",
        "stop assisted",
        "stop assist",
        "quit",
        "exit"
    ]

    if any(phrase in lower for phrase in stop_phrases):
        speak("Goodbye.")
        break

    important_words = [
        "pill", "pills", "medicine", "medication", "prescription",
        "doctor", "appointment", "pharmacy", "insulin",
        "keys", "wallet", "phone",
        "granddaughter", "grandson", "daughter", "son",
        "wife", "husband", "mother", "father",
        "brother", "sister",
        "visiting", "visit"
    ]

    # QUESTIONS FIRST
    if (
        "who is" in lower
        or "where" in lower
        or "remember today" in lower
        or "summary" in lower
    ):
        start = time.time()

        answer = answer_question(text)

        print("Ollama:", round(time.time() - start, 2), "sec")

        speak(answer)
        continue

    # THEN SAVE MEMORIES
    memory = extract_memory_with_ai(text)

    has_useful_info = (
        memory.get("location", "") != ""
        or memory.get("person", "") != ""
        or memory.get("relationship", "") != ""
        or memory.get("event", "") != ""
        or memory.get("time", "") != ""
        or memory.get("date", "") != ""
    )

    if has_useful_info:
        message = save_or_update(memory)
        print(message)
    else:
        print("Ignored.")

    continue