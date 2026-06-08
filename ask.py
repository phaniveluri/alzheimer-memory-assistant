question = input("Ask a question: ").lower()

try:
    with open("memories.txt", "r") as file:
        memories = file.readlines()

    matches = []

    for memory in memories:
        memory_lower = memory.lower()

        if "pill" in question and ("pill" in memory_lower or "medicine" in memory_lower or "medication" in memory_lower):
            matches.append(memory.strip())

        elif "medicine" in question and ("pill" in memory_lower or "medicine" in memory_lower or "medication" in memory_lower):
            matches.append(memory.strip())

        elif "where" in question and ("counter" in memory_lower or "table" in memory_lower or "drawer" in memory_lower or "cabinet" in memory_lower):
            matches.append(memory.strip())

        elif "when" in question and ("am" in memory_lower or "pm" in memory_lower or "morning" in memory_lower or "night" in memory_lower or "today" in memory_lower):
            matches.append(memory.strip())

    if len(matches) == 0:
        print("I don't know yet.")
    else:
        print("\nAnswer:")
        for match in matches:
            print("- " + match)

except FileNotFoundError:
    print("No memories found yet.")