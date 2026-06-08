import json

def extract_memory(text):
    lower = text.lower()

    memory = {
        "original_text": text,
        "type": "general",
        "item": "",
        "person": "",
        "location": "",
        "time": "",
        "date": ""
    }

    # Medical
    if "pill" in lower or "medicine" in lower or "medication" in lower:
        memory["type"] = "medical"
        memory["item"] = "pills/medicine"

    # Appointments
    if "doctor" in lower or "appointment" in lower or "dentist" in lower:
        memory["type"] = "appointment"

    # Locations
    if "countertop" in lower or "counter top" in lower:
        memory["location"] = "countertop"
    elif "kitchen counter" in lower:
        memory["location"] = "kitchen counter"
    elif "drawer" in lower:
        memory["location"] = "drawer"
    elif "cabinet" in lower:
        memory["location"] = "cabinet"

    # Times
    if "6" in lower:
        memory["time"] = "6"
    if "7" in lower:
        memory["time"] = "7"
    if "8 pm" in lower or "8 p.m" in lower:
        memory["time"] = "8 PM"

    # Dates
    if "tuesday" in lower:
        memory["date"] = "Tuesday"
    elif "friday" in lower:
        memory["date"] = "Friday"
    elif "tomorrow" in lower:
        memory["date"] = "tomorrow"

    return memory


text = input("Enter memory: ")

memory = extract_memory(text)

with open("structured_memories.json", "a") as file:
    file.write(json.dumps(memory) + "\n")

print("Saved structured memory:")
print(memory)