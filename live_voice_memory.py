import whisper
import joblib
import sounddevice as sd
from scipy.io.wavfile import write
import json
import os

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

    # People / relationships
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
    elif "wife" in lower:
        memory["type"] = "person"
        memory["relationship"] = "wife"
    elif "husband" in lower:
        memory["type"] = "person"
        memory["relationship"] = "husband"
    elif "mother" in lower:
        memory["type"] = "person"
        memory["relationship"] = "mother"
    elif "father" in lower:
        memory["type"] = "person"
        memory["relationship"] = "father"

    # Person events
    if "visiting" in lower or "visit" in lower:
        memory["type"] = "person_event"
        memory["event"] = "visiting"

    # Extract person name
    if memory["type"] == "person" or memory["type"] == "person_event":
        words = text.replace(".", "").replace(",", "").split()
        for word in words:
            if word.istitle():
                memory["person"] = word
                break

    # Medical
    if "pill" in lower or "medicine" in lower or "medication" in lower or "prescription" in lower:
        memory["type"] = "medical"
        if "prescription" in lower:
            memory["item"] = "prescription"
        else:
            memory["item"] = "pills/medicine"

    # Appointment
    if "doctor" in lower or "appointment" in lower or "dentist" in lower:
        memory["type"] = "appointment"

    # Objects
    if "phone" in lower:
        memory["item"] = "phone"
    elif "keys" in lower:
        memory["item"] = "keys"
    elif "wallet" in lower:
        memory["item"] = "wallet"

    # Locations
    if "bathroom shelf" in lower:
        memory["location"] = "bathroom shelf"
    elif "bathroom cabinet" in lower:
        memory["location"] = "bathroom cabinet"
    elif "kitchen counter" in lower:
        memory["location"] = "kitchen counter"
    elif "countertop" in lower or "counter top" in lower:
        memory["location"] = "countertop"
    elif "bathroom" in lower:
        memory["location"] = "bathroom"
    elif "shelf" in lower:
        memory["location"] = "shelf"
    elif "cabinet" in lower:
        memory["location"] = "cabinet"
    elif "drawer" in lower:
        memory["location"] = "drawer"
    elif "table" in lower:
        memory["location"] = "table"

    # Times
    if "4 am" in lower or "4am" in lower or "4 a.m" in lower:
        memory["time"] = "4 AM"
    elif "6 pm" in lower or "6pm" in lower or "6 p.m" in lower:
        memory["time"] = "6 PM"
    elif "7 pm" in lower or "7pm" in lower or "7 p.m" in lower:
        memory["time"] = "7 PM"
    elif "8 pm" in lower or "8pm" in lower or "8 p.m" in lower:
        memory["time"] = "8 PM"
    elif "2 pm" in lower or "2pm" in lower or "2 p.m" in lower:
        memory["time"] = "2 PM"

    # Dates
    if "monday" in lower:
        memory["date"] = "Monday"
    elif "tuesday" in lower:
        memory["date"] = "Tuesday"
    elif "wednesday" in lower:
        memory["date"] = "Wednesday"
    elif "thursday" in lower:
        memory["date"] = "Thursday"
    elif "friday" in lower:
        memory["date"] = "Friday"
    elif "saturday" in lower:
        memory["date"] = "Saturday"
    elif "sunday" in lower:
        memory["date"] = "Sunday"
    elif "tomorrow" in lower:
        memory["date"] = "tomorrow"

    return memory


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


def save_all_memories(memories):
    with open("structured_memories.json", "w") as file:
        for memory in memories:
            file.write(json.dumps(memory) + "\n")


def same_memory_topic(old_memory, new_memory):
    if new_memory.get("person", "") != "" and old_memory.get("person", "") == new_memory.get("person", ""):
        if new_memory.get("type", "") == "person":
            return old_memory.get("type", "") == "person"
        if new_memory.get("type", "") == "person_event":
            return old_memory.get("type", "") == "person_event"

    if new_memory.get("item", "") != "" and old_memory.get("item", "") == new_memory.get("item", ""):
        return True

    if old_memory.get("type", "") == "appointment" and new_memory.get("type", "") == "appointment":
        return True

    return False


def save_or_update_memory(new_memory):
    memories = load_memories()
    updated = False

    for i in range(len(memories)):
        if same_memory_topic(memories[i], new_memory):
            memories[i] = new_memory
            updated = True
            break

    if not updated:
        memories.append(new_memory)

    save_all_memories(memories)
    return updated


print("Loading Whisper...")
whisper_model = whisper.load_model("tiny")

print("Loading Memory AI...")
memory_model = joblib.load("memory_classifier.pkl")

sample_rate = 16000
seconds = 7

important_words = [
    "pill", "pills", "medicine", "medication", "prescription",
    "doctor", "appointment", "pharmacy", "insulin",
    "keys", "wallet", "phone",
    "granddaughter", "grandson", "daughter", "son",
    "wife", "husband", "mother", "father",
    "brother", "sister",
    "visiting", "visit"
]

while True:
    user_input = input("\nPress ENTER to record or type q to quit: ")

    if user_input.lower() == "q":
        break

    print("Recording...")

    audio = sd.rec(
        int(seconds * sample_rate),
        samplerate=sample_rate,
        channels=1
    )

    sd.wait()

    write("live_audio.wav", sample_rate, audio)

    print("Transcribing...")

    result = whisper_model.transcribe("live_audio.wav")
    text = result["text"].strip()

    print("\nYou said:")
    print(text)

    if any(word in text.lower() for word in important_words):
        decision = "store"
    else:
        decision = memory_model.predict([text])[0]

    print("Decision:", decision)

    if decision == "store":
        structured_memory = extract_memory(text)
        was_updated = save_or_update_memory(structured_memory)

        if was_updated:
            print("Updated existing memory:")
        else:
            print("Saved new memory:")

        print(structured_memory)

        with open("memories.txt", "a") as file:
            file.write(text + "\n")
    else:
        print("Not saved")

print("Goodbye!")