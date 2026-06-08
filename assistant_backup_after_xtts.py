import whisper
import joblib
import sounddevice as sd
from scipy.io.wavfile import write
import json
import os
import pyttsx3
import requests
import re

# ---------- SPEAK ----------
def speak(text):
    print(text)

    engine = pyttsx3.init()
    engine.setProperty("rate", 150)
    engine.setProperty("volume", 1.0)

    voices = engine.getProperty("voices")
    engine.setProperty("voice", voices[0].id)

    engine.say(text)
    engine.runAndWait()
    engine.stop()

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
                "model": "llama3.2:3b",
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
    lower = text.lower()
    memories = load_memories()

    if "who is" in lower:
        name = lower.replace("who is", "").replace("?", "").strip()

        relationship = ""
        event = ""
        date = ""

        for memory in memories:
            if memory.get("person", "").lower() == name:
                if memory.get("relationship"):
                    relationship = memory["relationship"]
                if memory.get("event"):
                    event = memory["event"]
                if memory.get("date"):
                    date = memory["date"]

        if relationship or event:
            answer = ""
            if relationship:
                answer += name.title() + " is your " + relationship + ". "
            if event:
                answer += name.title() + " is " + event
                if date:
                    answer += " on " + date
                answer += "."
            return answer

        return "I do not know that person yet."

    if "where" in lower and "pill" in lower:
        for memory in memories:
            item = memory.get("item", "")
            location = memory.get("location", "")

            if item in ["pill", "pills", "pills/medicine", "medicine", "medication"]:
                if location:
                    return "Your pills are in/on the " + location + "."
                else:
                    return "I know about your pills, but I do not know the location."

        return "I do not know where the pills are."
   

    if "remember today" in lower or "summary" in lower:
        answer = "Here is what I remember. "
        for memory in memories:
            original = memory.get("original_text", "")
            if original:
                answer += original + ". "
        return answer

    return "I heard you, but I do not know how to answer that yet."


# ---------- START ----------
print("Loading Whisper...")
whisper_model = whisper.load_model("tiny")

print("Loading Memory AI...")
memory_model = joblib.load("memory_classifier.pkl")

sample_rate = 16000
speak("Voice test. I am speaking now.")
seconds = 6

speak("Memory assistant started. I will listen continuously. Say stop assistant to quit.")

while True:
    print("\nListening...")
    audio = sd.rec(int(seconds * sample_rate), samplerate=sample_rate, channels=1)
    sd.wait()

    write("assistant_audio.wav", sample_rate, audio)

    result = whisper_model.transcribe("assistant_audio.wav")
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
        answer = answer_question(text)
        speak(answer)
        continue

    # THEN SAVE MEMORIES
    if any(word in lower for word in important_words):
        memory = extract_memory_with_ai(text)
        message = save_or_update(memory)
        speak(message)
        continue

    speak("I heard you, but I do not think that is an important memory.")