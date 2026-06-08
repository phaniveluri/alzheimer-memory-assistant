import json
import os

question = input("Ask a question: ").lower()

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

found = False

for memory in memories:
    item = memory.get("item", "")
    location = memory.get("location", "")
    time = memory.get("time", "")
    date = memory.get("date", "")
    original = memory.get("original_text", "")

    if "pill" in question and "pill" in item:
        print("Answer:")
        if location:
            print("The pills are at/in the " + location + ".")
        if time:
            print("Time: " + time)
        if date:
            print("Date: " + date)
        if not location and not time and not date:
            print(original)
        found = True

    elif "prescription" in question and "prescription" in item:
        print("Answer:")
        if time:
            print("Time: " + time)
        if date:
            print("Date: " + date)
        print(original)
        found = True

    elif "phone" in question and "phone" in item:
        print("Answer:")
        if location:
            print("Your phone is at/in the " + location + ".")
        else:
            print(original)
        found = True

if not found:
    print("I don't know yet.")