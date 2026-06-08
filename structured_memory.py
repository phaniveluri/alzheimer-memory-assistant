import json

text = input("Enter memory: ")
lower = text.lower()

memory = {
    "original_text": text,
    "type": "unknown",
    "item": "",
    "location": "",
    "time": ""
}

if "pill" in lower or "medicine" in lower or "medication" in lower:
    memory["type"] = "medical"
    memory["item"] = "pills/medicine"

if "counter" in lower:
    memory["location"] = "counter"
elif "cabinet" in lower:
    memory["location"] = "cabinet"
elif "drawer" in lower:
    memory["location"] = "drawer"

if "8 pm" in lower or "8 p.m" in lower:
    memory["time"] = "8 PM"

with open("structured_memories.json", "a") as file:
    file.write(json.dumps(memory) + "\n")

print("Structured memory saved:")
print(memory)