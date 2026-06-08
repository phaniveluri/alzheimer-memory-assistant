import json
import os

name = input("Who are you looking for? ").lower()

if not os.path.exists("structured_memories.json"):
    print("No memories found.")
    exit()

found = False

with open("structured_memories.json", "r") as file:
    for line in file:
        try:
            memory = json.loads(line)
        except:
            continue

        person = memory.get("person", "").lower()
        relationship = memory.get("relationship", "")
        original = memory.get("original_text", "")

        if person == name:
            if relationship:
                print(memory.get("person", "") + " is your " + relationship + ".")
            else:
                print(original)

            found = True

if not found:
    print("I don't know that person.")