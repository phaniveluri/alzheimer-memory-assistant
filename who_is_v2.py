import json
import os

name = input("Who are you looking for? ").strip().lower()

if not os.path.exists("structured_memories.json"):
    print("No memories found.")
    exit()

relationship = ""
event = ""
date = ""

with open("structured_memories.json", "r") as file:

    for line in file:

        try:
            memory = json.loads(line)
        except:
            continue

        person = memory.get("person", "").lower()

        if person != name:
            continue

        if memory.get("relationship", ""):
            relationship = memory["relationship"]

        if memory.get("event", ""):
            event = memory["event"]

        if memory.get("date", ""):
            date = memory["date"]

if relationship == "" and event == "":
    print("I don't know that person.")
    exit()

print()

if relationship:
    print(f"{name.title()} is your {relationship}.")

if event:
    if date:
        print(f"{name.title()} is {event} on {date}.")
    else:
        print(f"{name.title()} is {event}.")