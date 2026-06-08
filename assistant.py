import json
import os
import requests
import re
import time

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "you", "your", "where",
    "what", "when", "who", "why", "how", "are", "is", "was", "were", "did",
    "does", "do", "my", "our", "his", "her", "their", "a", "an", "to", "of",
    "in", "on", "at", "by", "from", "it", "its"
}

RELATIONSHIPS = {
    "granddaughter", "grandson", "daughter", "son", "wife", "husband",
    "mother", "father", "sister", "brother", "friend", "neighbor"
}

EVENT_WORDS = {
    "appointment", "visit", "visiting", "meeting", "event", "reminder"
}

REMINDER_TASK_STARTS = {
    "take", "call", "text", "phone", "visit", "check", "drink", "eat",
    "go", "bring", "wear", "use", "medication", "medicine", "pills"
}

DATE_WORDS = {
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
    "sunday", "today", "tomorrow"
}

NUMBER_WORDS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "eleven": "11", "twelve": "12", "noon": "12 pm"
}

LOCATION_WORDS = {
    "nightstand", "night stand", "closet", "table", "car", "drawer",
    "kitchen counter", "desk", "sofa", "porch", "front porch",
    "hallway chair", "bed", "shoe rack", "bookshelf", "bathroom shelf",
    "dresser", "living room table", "basket", "mail basket",
    "refrigerator door", "front table", "coat rack", "entry bench",
    "kitchen chair", "charging station", "coffee table", "filing cabinet",
    "cup holder", "bedside drawer", "laundry room", "guest bed",
    "hall closet", "top drawer", "key hook", "garage shelf", "small bowl",
    "sink", "bathroom counter", "front door", "chair", "dresser drawer",
    "office desk", "phone table", "pantry shelf", "bathroom drawer",
    "kitchen sink", "entry table", "bedroom floor", "side table",
    "tv stand", "nightstand drawer"
}

IN_LOCATIONS = {
    "car", "closet", "drawer", "basket", "mail basket", "filing cabinet",
    "cup holder", "bedside drawer", "laundry room", "hall closet",
    "top drawer", "small bowl", "dresser drawer", "pantry shelf",
    "bathroom drawer", "kitchen sink", "nightstand drawer"
}


def normalize_text(text):
    lower = text.lower()
    lower = lower.replace("where's", "where is")
    lower = lower.replace("who's", "who is")
    lower = lower.replace("what's", "what is")
    lower = lower.replace("can't", "cannot")
    lower = lower.replace("don't", "do not")
    lower = re.sub(r"\bcellphone\b", "cell phone", lower)
    lower = re.sub(r"\bnight\s+stand\b", "nightstand", lower)

    for word, number in NUMBER_WORDS.items():
        if word == "noon":
            lower = re.sub(r"\bnoon\b", number, lower)
        else:
            lower = re.sub(rf"\b{word}\s+(am|pm)\b", rf"{number} \1", lower)

    lower = re.sub(r"[^a-z0-9: ]+", " ", lower)
    return " ".join(lower.split())


def tokenize(text):
    return {
        token
        for token in re.findall(r"[a-z0-9]+", normalize_text(text))
        if len(token) > 1 and token not in STOPWORDS
    }


def singularize(word):
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith("sses"):
        return word[:-2]
    if len(word) > 3 and word.endswith(("ches", "shes", "xes", "zes")):
        return word[:-2]
    if len(word) > 4 and word.endswith("ses"):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def normalized_tokens(text):
    return {singularize(token) for token in tokenize(text)}


def clean_phrase(text):
    text = re.sub(r"[.?!,]+$", "", text.strip())
    text = re.sub(r"\b(right now|today|tonight|this morning|this afternoon)\b", "", text, flags=re.I)
    return " ".join(text.split())


def default_location_preposition(location):
    normalized = normalize_text(location)
    return "in" if normalized in IN_LOCATIONS else "on"


def extract_item_location_from_text(text):
    normalized = normalize_text(text)
    patterns = [
        r"\b(?:my|the|our|his|her|their)\s+(.+?)\s+(?:is|are|was|were)\s+(in|on|at|inside|near|beside|under|over)\s+(?:the\s+)?(.+)",
        r"\b(?:i|we)\s+(?:put|left|placed|kept|stored)\s+(?:my|the|our|his|her|their)?\s*(.+?)\s+(in|on|at|inside|near|beside|under|over)\s+(?:the\s+)?(.+)",
        r"\b(?:my|the|our|his|her|their)\s+(.+?)\s+(in|on|at|inside|near|beside|under|over)\s+(?:the\s+)?(.+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, normalized, re.I)
        if match:
            item = clean_phrase(match.group(1))
            preposition = match.group(2).lower()
            location = clean_phrase(match.group(3))
            return item, preposition, location

    words = normalized.split()
    if len(words) >= 2:
        for location in sorted(LOCATION_WORDS, key=lambda value: len(value.split()), reverse=True):
            location_words = location.split()
            if words[-len(location_words):] == location_words:
                item = clean_phrase(" ".join(words[:-len(location_words)]))
                if item:
                    return item, default_location_preposition(location), location

    return "", "", ""


def extract_person_relationship_from_text(text):
    relationship_pattern = "|".join(sorted(RELATIONSHIPS, key=len, reverse=True))
    patterns = [
        rf"\b([A-Z][a-z]+)\s+(?:is|was)\s+(?:my|your|our|the)\s+({relationship_pattern})\b",
        rf"\b(?:my|your|our|the)\s+({relationship_pattern})\s+(?:is|was)\s+([A-Z][a-z]+)\b",
        rf"\b([A-Z][a-z]+)\s+(?:my|your|our|the)?\s*({relationship_pattern})\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if not match:
            continue

        if match.group(1).lower() in RELATIONSHIPS:
            return match.group(2).strip().title(), match.group(1).lower()

        return match.group(1).strip().title(), match.group(2).lower()

    return "", ""


def extract_date_time_from_text(text):
    lower = normalize_text(text)
    date = ""
    time_value = ""

    for date_word in DATE_WORDS:
        if re.search(rf"\b{date_word}\b", lower):
            date = date_word.title()
            break

    match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", lower)
    if match:
        hour = match.group(1)
        minutes = match.group(2)
        suffix = match.group(3).upper()
        time_value = f"{hour}:{minutes} {suffix}" if minutes else f"{hour} {suffix}"

    return date, time_value


def extract_event_from_text(text):
    lower = normalize_text(text)
    event_pattern = "|".join(sorted(EVENT_WORDS, key=len, reverse=True))

    person_match = re.search(
        r"\b([a-z]+)\s+(?:is|was|will be)?\s*(visiting|visit)\b",
        text,
        re.I
    )
    if person_match:
        event = person_match.group(2).lower()
        if event == "visit":
            event = "visiting"
        return person_match.group(1).strip().title(), event

    event_match = re.search(
        rf"\b([a-z][a-z ]*?\b(?:{event_pattern}))\b",
        lower
    )
    if event_match:
        return "", clean_phrase(event_match.group(1))

    date, time_value = extract_date_time_from_text(text)
    if date or time_value:
        date_pattern = "|".join(sorted(DATE_WORDS, key=len, reverse=True))
        event_text = re.sub(rf"\b({date_pattern})\b.*$", "", lower).strip()
        if event_text:
            return "", clean_phrase(event_text)

    return "", ""


def format_task_person(task, person):
    if not person:
        return task

    return re.sub(rf"\b{re.escape(person.lower())}\b", person, task, flags=re.I)


def extract_reminder_from_text(text):
    normalized = normalize_text(text)
    date, time_value = extract_date_time_from_text(text)

    has_reminder_word = "reminder" in normalized or normalized.startswith("remind me to ")
    first_word = normalized.split()[0] if normalized.split() else ""
    if not has_reminder_word and first_word not in REMINDER_TASK_STARTS:
        return "", "", "", ""

    task = normalized
    task = re.sub(r"^remind me to\s+", "", task)
    task = re.sub(r"^reminder to\s+", "", task)
    task = re.sub(r"\breminder\b", "", task).strip()

    date_pattern = "|".join(sorted(DATE_WORDS, key=len, reverse=True))
    task = re.sub(rf"\b({date_pattern})\b.*$", "", task).strip()
    task = re.sub(r"\bat\s+\d{1,2}(?::\d{2})?\s*(am|pm)\b.*$", "", task).strip()
    task = re.sub(r"\b\d{1,2}(?::\d{2})?\s*(am|pm)\b.*$", "", task).strip()
    task = " ".join(task.split())

    if task in {"medication", "medicine", "pills"}:
        task = "take " + task

    if not task or not (date or time_value or has_reminder_word):
        return "", "", "", ""

    person = ""
    person_match = re.search(r"\b(?:call|text|phone|visit)\s+([A-Z][a-z]+)\b", text)
    if person_match:
        person = person_match.group(1)
        task = format_task_person(task, person)

    return task, date, time_value, person


def memory_search_text(memory):
    return " ".join([
        memory.get("original_text", ""),
        memory.get("item", ""),
        memory.get("person", ""),
        memory.get("task", ""),
        memory.get("location", "")
    ])


def location_phrase(memory):
    location = memory.get("location", "")
    if not location:
        return ""

    preposition = memory.get("location_preposition", "")
    if not preposition:
        original = memory.get("original_text", "")
        match = re.search(
            r"\b(in|on|at|inside|near|beside|under|over)\s+(?:the\s+)?"
            + re.escape(location) + r"\b",
            original,
            re.I
        )
        preposition = match.group(1).lower() if match else "in"

    article = "" if location.lower().startswith(("the ", "my ", "our ", "his ", "her ", "their ")) else "the "
    return f"{preposition} {article}{location}"


def infer_item(memory, question=""):
    item = memory.get("item", "")
    if item:
        return item

    original_item, _, _ = extract_item_location_from_text(memory.get("original_text", ""))
    if original_item:
        return original_item

    question_tokens = normalized_tokens(question)
    memory_tokens = normalized_tokens(memory_search_text(memory))
    overlap = question_tokens & memory_tokens
    if overlap:
        return sorted(overlap, key=len, reverse=True)[0]

    return ""


def is_plural_phrase(phrase):
    words = re.findall(r"[a-z0-9]+", phrase.lower())
    return bool(words and words[-1].endswith("s") and not words[-1].endswith("ss"))


def relationship_in_text(text):
    text_tokens = normalized_tokens(text)
    for relationship in RELATIONSHIPS:
        if relationship in text_tokens:
            return relationship

    return ""


def when_phrase(memory):
    parts = []
    if memory.get("date"):
        parts.append(memory.get("date"))
    if memory.get("time"):
        parts.append(memory.get("time"))
    return " at ".join(parts) if len(parts) == 2 else " ".join(parts)


def format_reminder(memory):
    task = memory.get("task", "")
    when = when_phrase(memory)
    if not task:
        return ""

    if when:
        if memory.get("time") and not memory.get("date"):
            when = "at " + when
        return f"You have a reminder to {task} {when}."

    return f"You have a reminder to {task}."


def memory_summary_key(memory):
    if memory.get("type") == "reminder":
        return "reminder:" + normalize_item(memory.get("task", ""))

    if memory.get("event"):
        return "event:" + " ".join([
            memory.get("person", "").lower(),
            normalize_item(memory.get("event", "")),
        ]).strip()

    if memory.get("relationship"):
        return "relationship:" + " ".join([
            memory.get("person", "").lower(),
            memory.get("relationship", "").lower(),
        ]).strip()

    if memory.get("item"):
        return "item:" + normalize_item(memory.get("item", ""))

    return "text:" + normalize_item(memory.get("original_text", ""))


def format_memory_summary_item(memory):
    person = memory.get("person", "")
    relationship = memory.get("relationship", "")
    event = memory.get("event", "")
    item = memory.get("item", "")
    when = when_phrase(memory)
    place = location_phrase(memory)

    if memory.get("type") == "reminder":
        return format_reminder(memory)

    if event and person and when:
        return f"{person} is {event} {when}."

    if event and when:
        return f"Your {event} is {when}."

    if person and relationship:
        return f"{person} is your {relationship}."

    if item and place:
        verb = "are" if is_plural_phrase(item) else "is"
        return f"Your {item} {verb} {place}."

    original = memory.get("original_text", "").strip()
    if original:
        return original if original.endswith((".", "?", "!")) else original + "."

    return ""


def memory_summary_priority(memory):
    if memory.get("type") == "reminder":
        return 0
    if memory.get("event"):
        return 1
    if memory.get("relationship"):
        return 2
    if memory.get("item") and memory.get("location"):
        return 3
    return 4


def generate_daily_summary(memories):
    if not memories:
        return "I do not have anything saved yet."

    latest_by_key = {}
    for index, memory in enumerate(memories):
        latest_by_key[memory_summary_key(memory)] = (index, memory)

    ordered = sorted(
        latest_by_key.values(),
        key=lambda entry: (memory_summary_priority(entry[1]), entry[0])
    )

    items = []
    seen_text = set()
    for _, memory in ordered:
        summary_item = format_memory_summary_item(memory)
        normalized = normalize_item(summary_item)
        if not summary_item or normalized in seen_text:
            continue

        seen_text.add(normalized)
        items.append(summary_item)
        if len(items) >= 10:
            break

    if not items:
        return "I do not have anything saved yet."

    return "Today I remember:\n\n" + "\n".join(f"* {item}" for item in items)


def is_summary_request(text):
    lower = text.lower()
    summary_phrases = [
        "what should i remember today",
        "what happened today",
        "daily summary",
        "give me my summary",
        "summary",
    ]
    return any(phrase in lower for phrase in summary_phrases)


def has_clear_location_pattern(text):
    item, _, location = extract_item_location_from_text(text)
    return bool(item and location)


def is_vague_value(value):
    if not value:
        return True

    words = normalized_tokens(value)
    vague_words = {"unknown", "none", "nothing", "cause", "thing", "stuff"}
    return not words or bool(words & vague_words)


def is_useful_memory(memory, original_text):
    text = original_text.strip()
    words = re.findall(r"[a-z0-9]+", text.lower())

    if len(words) < 3:
        return False

    item = memory.get("item", "").strip()
    person = memory.get("person", "").strip()
    relationship = memory.get("relationship", "").strip()
    event = memory.get("event", "").strip()
    task = memory.get("task", "").strip()
    location = memory.get("location", "").strip()
    date = memory.get("date", "").strip()
    time_value = memory.get("time", "").strip()

    has_when = bool(date or time_value)

    if item and location:
        return True

    if memory.get("type") == "reminder" and task:
        return True

    if person and relationship and not is_vague_value(relationship):
        return True

    if person and event and (has_when or not is_vague_value(event)):
        return True

    if event and has_when and not is_vague_value(event):
        return True

    if has_clear_location_pattern(text):
        return True

    return False


def detect_confusion(text):
    lower = text.lower()
    confusion_patterns = [
        r"\bconfused\b",
        r"\bscared\b",
        r"\bafraid\b",
        r"\bworried\b",
        r"\blost\b",
        r"\bdon'?t remember\b",
        r"\bcannot remember\b",
        r"\bcan't remember\b",
        r"\bwhere am i\b",
        r"\bwho are you\b",
    ]

    return any(re.search(pattern, lower) for pattern in confusion_patterns)


def generate_comfort_response(text):
    lower = text.lower()

    if "who are you" in lower:
        return "I am your assistant. I'm here to help you remember things."

    if "where am i" in lower or "lost" in lower:
        return "You are safe. I am here to help."

    if "scared" in lower or "afraid" in lower or "worried" in lower:
        return "You are safe. Let's figure things out together."

    if "remember" in lower:
        return "It's okay. I can help you remember."

    return "It's okay. Take your time. I'm here with you."


def normalize_question_for_repeat(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def is_repeated_question(text, recent_questions, now, window_seconds=120):
    normalized = normalize_question_for_repeat(text)
    if not normalized:
        return False

    recent_matches = [
        question
        for question, asked_at in recent_questions
        if question == normalized and now - asked_at <= window_seconds
    ]
    return len(recent_matches) >= 2


def remember_question(text, recent_questions, now):
    normalized = normalize_question_for_repeat(text)
    if not normalized:
        return

    recent_questions.append((normalized, now))
    del recent_questions[:-5]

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
    memory = {
        "original_text": text,
        "type": "general",
        "item": "",
        "person": "",
        "relationship": "",
        "event": "",
        "task": "",
        "location": "",
        "location_preposition": "",
        "time": "",
        "date": "",
        "source": "",
        "confidence": 0.0
    }

    # Highest priority: object/location memories should not be polluted by AI.
    item, preposition, location = extract_item_location_from_text(text)
    if item and location:
        memory["item"] = item
        memory["location"] = location
        memory["location_preposition"] = preposition
        memory["source"] = "regex"
        memory["confidence"] = 1.0
        return memory

    task, date, time_value, reminder_person = extract_reminder_from_text(text)
    if task:
        memory["type"] = "reminder"
        memory["task"] = task
        memory["person"] = reminder_person
        if date:
            memory["date"] = date
        if time_value:
            memory["time"] = time_value
        memory["source"] = "regex"
        memory["confidence"] = 1.0
        return memory

    person, relationship = extract_person_relationship_from_text(text)
    if person and relationship:
        memory["type"] = "person"
        memory["person"] = person
        memory["relationship"] = relationship
        memory["source"] = "regex"
        memory["confidence"] = 1.0
        return memory

    event_person, event = extract_event_from_text(text)
    date, time_value = extract_date_time_from_text(text)
    if event:
        memory["type"] = "event"
        memory["event"] = event
        if event_person:
            memory["person"] = event_person
        if date:
            memory["date"] = date
        if time_value:
            memory["time"] = time_value
        memory["source"] = "regex"
        memory["confidence"] = 1.0
        return memory

    return memory
def extract_memory_with_ai(text):
    deterministic = extract_memory(text)
    if deterministic.get("source") == "regex":
        print("\nRegex Extracted:")
        print(deterministic)
        return deterministic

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
  "task": "",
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
            return deterministic

        memory = json.loads(match.group(0))

        # If Ollama returns empty JSON, use old rule-based extraction
        if memory == {}:
            memory = deterministic

        for key in [
            "type", "person", "relationship", "event", "task", "item", "location",
            "location_preposition", "time", "date"
        ]:
            if key not in memory:
                memory[key] = ""

        memory["original_text"] = text
        memory["source"] = "llm"
        memory["confidence"] = 0.6

        print("\nLLM Extracted:")
        print(memory)

        return memory

    except Exception as e:
        print("AI extraction failed:", e)

        return deterministic

def normalize_item(item):
    return " ".join(singularize(token) for token in tokenize(item))



def save_or_update(new_memory):
    memories = load_memories()

    if "original_text" not in new_memory:
        new_memory["original_text"] = ""

    new_item = normalize_item(new_memory.get("item", ""))
    new_task = normalize_item(new_memory.get("task", ""))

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

        old_task = normalize_item(old.get("task", ""))
        if new_memory.get("type") == "reminder" and new_task and old_task == new_task:
            memories[i] = new_memory
            save_memories(memories)
            return "Updated memory."

    memories.append(new_memory)
    save_memories(memories)
    return "Saved memory."
# ---------- QUESTIONS ----------
def find_relevant_memories(question, memories):
    question_tokens = normalized_tokens(question)
    if not question_tokens:
        return []

    relevant = []
    for memory in memories:
        original_tokens = normalized_tokens(memory.get("original_text", ""))
        item_tokens = normalized_tokens(memory.get("item", ""))
        person_tokens = normalized_tokens(memory.get("person", ""))
        relationship_tokens = normalized_tokens(memory.get("relationship", ""))
        event_tokens = normalized_tokens(memory.get("event", ""))
        task_tokens = normalized_tokens(memory.get("task", ""))
        date_tokens = normalized_tokens(memory.get("date", ""))
        time_tokens = normalized_tokens(memory.get("time", ""))
        location_tokens = normalized_tokens(memory.get("location", ""))
        all_tokens = (
            original_tokens | item_tokens | person_tokens | relationship_tokens
            | event_tokens | task_tokens | date_tokens | time_tokens | location_tokens
        )

        overlap = question_tokens & all_tokens
        if not overlap:
            continue

        score = len(overlap)
        score += 2 * len(question_tokens & item_tokens)
        score += 2 * len(question_tokens & person_tokens)
        score += 2 * len(question_tokens & relationship_tokens)
        score += 2 * len(question_tokens & event_tokens)
        score += 3 * len(question_tokens & task_tokens)
        score += len(question_tokens & date_tokens)
        score += len(question_tokens & time_tokens)
        score += len(question_tokens & location_tokens)
        score += len(question_tokens & original_tokens) / max(len(question_tokens), 1)

        relevant.append((score, memory))

    relevant.sort(reverse=True, key=lambda x: x[0])
    return [memory for score, memory in relevant[:3]]

def is_reminder_question(text):
    lower = normalize_text(text)
    return (
        "reminder" in lower
        or "what should i do today" in lower
        or lower.startswith("when do i ")
        or lower.startswith("when should i ")
    )


def answer_reminder_question(text, memories):
    reminder_memories = [
        memory
        for memory in memories
        if memory.get("type") == "reminder" and memory.get("task")
    ]

    if not reminder_memories:
        return "I do not know yet."

    lower = normalize_text(text)
    question_tokens = normalized_tokens(text)

    if "what" in lower or "any reminder" in lower:
        return " ".join(format_reminder(memory) for memory in reminder_memories[:3])

    for memory in reminder_memories:
        task_tokens = normalized_tokens(memory.get("task", ""))
        person_tokens = normalized_tokens(memory.get("person", ""))
        if task_tokens & question_tokens or person_tokens & question_tokens:
            return format_reminder(memory)

    return format_reminder(reminder_memories[0])

def answer_question(text):
    import requests

    memories = load_memories()
    relevant_memories = find_relevant_memories(text, memories)
    lower = normalize_text(text)

    if is_reminder_question(text):
        return answer_reminder_question(text, relevant_memories or memories)

    if len(relevant_memories) == 0:
        return "I do not know yet."

    memories = relevant_memories

    # Fast path for event and appointment questions
    if lower.startswith("when "):
        question_tokens = normalized_tokens(text)

        for memory in memories:
            event = memory.get("event", "")
            person = memory.get("person", "")
            when = when_phrase(memory)

            if not event or not when:
                continue

            event_tokens = normalized_tokens(event)
            person_tokens = normalized_tokens(person)

            if person and person_tokens & question_tokens:
                return f"{person} is {event} {when}."

            if event_tokens & question_tokens:
                return f"Your {event} is {when}."

    # Fast path for people and relationship questions
    if "who" in lower:
        requested_relationship = relationship_in_text(text)
        question_tokens = normalized_tokens(text)

        for memory in memories:
            person = memory.get("person", "")
            relationship = memory.get("relationship", "")

            if person and relationship and requested_relationship == relationship:
                return f"Your {relationship} is {person}."

            if person and relationship and normalized_tokens(person) & question_tokens:
                return f"{person} is your {relationship}."

    # Fast path for location questions
    if "where" in lower:
        for memory in memories:
            item = infer_item(memory, text)
            place = location_phrase(memory)

            if item and place:
                if is_plural_phrase(item):
                    return f"Your {item} are {place}."
                else:
                    return f"Your {item} is {place}."

        # If retrieval found a close original sentence but structured fields are thin,
        # let the answering model read the original_text instead of guessing.

    if len(memories) == 0:
        return "I do not know yet."

    memory_text = ""

    for i, memory in enumerate(memories, start=1):
        original = memory.get("original_text", "")

        item = memory.get("item", "")
        person = memory.get("person", "")
        relationship = memory.get("relationship", "")
        event = memory.get("event", "")
        task = memory.get("task", "")
        location = memory.get("location", "")
        time = memory.get("time", "")
        date = memory.get("date", "")

        memory_text += f"{i}. Original: {original}\n"
        memory_text += f"   Item: {item}\n"
        memory_text += f"   Person: {person}\n"
        memory_text += f"   Relationship: {relationship}\n"
        memory_text += f"   Event: {event}\n"
        memory_text += f"   Task: {task}\n"
        memory_text += f"   Location: {location}\n"
        memory_text += f"   Location Preposition: {memory.get('location_preposition', '')}\n"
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

def main():
    import joblib
    import sounddevice as sd
    import whisper
    from scipy.io.wavfile import write

    print("Loading Whisper...")
    whisper_model = whisper.load_model("tiny")

    print("Loading Memory AI...")
    memory_model = joblib.load("memory_classifier.pkl")

    sample_rate = 16000
    seconds = 6
    recent_questions = []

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

        if detect_confusion(text):
            speak(generate_comfort_response(text))
            continue

        if is_summary_request(text):
            speak(generate_daily_summary(load_memories()))
            continue

        # QUESTIONS FIRST
        if (
            "who is" in lower
            or "who are you" in lower
            or "where" in lower
            or "when is" in lower
            or "when are" in lower
            or lower.startswith("when ")
            or lower.startswith("what ")
            or lower.startswith("any ")
            or "reminder" in lower
        ):
            start = time.time()
            now = time.time()

            if is_repeated_question(text, recent_questions, now):
                remember_question(text, recent_questions, now)
                answer = "It's okay. We can go over it again slowly."
                print("Comfort:", round(time.time() - start, 2), "sec")
                speak(answer)
                continue

            remember_question(text, recent_questions, now)

            answer = answer_question(text)

            print("Ollama:", round(time.time() - start, 2), "sec")

            speak(answer)
            continue

        # THEN SAVE MEMORIES
        memory = extract_memory_with_ai(text)

        if is_useful_memory(memory, text):
            message = save_or_update(memory)
            print(message)
        else:
            print("Ignored.")

        continue


if __name__ == "__main__":
    main()
