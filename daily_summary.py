import json
import os

if not os.path.exists("structured_memories.json"):
    print("No memories found.")
    exit()

memories = []

with open("structured_memories.json", "r") as file:
    for line in file:
        try:
            memories.append(json.loads(line))
        except:
            pass

print("\nToday's Memory Summary")
print("----------------------")

found = False

for memory in memories:
    item = memory.get("item", "")
    location = memory.get("location", "")
    time = memory.get("time", "")
    date = memory.get("date", "")
    memory_type = memory.get("type", "")
    original = memory.get("original_text", "")

    if memory_type == "medical":
        found = True

        if item == "pills/medicine" and location:
            print("- Your pills/medicine are in/on the " + location + ".")

        elif item == "prescription":
            line = "- Prescription reminder"
            if date:
                line += " on " + date
            if time:
                line += " at " + time
            line += "."
            print(line)

        else:
            print("- " + original)

    elif memory_type == "appointment":
        found = True
        print("- Appointment: " + original)

    elif item and location:
        found = True
        print("- Your " + item + " is in/on the " + location + ".")

if not found:
    print("No important reminders found.")