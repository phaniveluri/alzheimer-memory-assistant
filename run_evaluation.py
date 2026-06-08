import json
import sys
import time

import assistant

def load_assistant_functions():
    return assistant.__dict__


def object_cases():
    items = [
        "glasses", "backpack", "coffee cup", "car key", "pills",
        "phone", "notebook", "remote control", "water bottle", "umbrella",
        "jacket", "shoes", "reading book", "hearing aid", "watch",
        "charger", "mail", "calendar", "medicine bottle", "grocery list",
        "hat", "scarf", "purse", "tablet", "newspaper",
        "folder", "pen", "flashlight", "laundry basket", "blanket",
        "photo album", "insurance card", "house key", "garage opener", "mail key",
        "tea mug", "thermometer", "walking cane", "sweater", "wallet",
        "checkbook", "address book", "snack bag", "eye drops", "hand lotion",
        "shopping bag", "slippers", "radio", "remote", "pill box",
    ]
    locations = [
        "nightstand", "closet", "table", "car", "drawer",
        "kitchen counter", "desk", "sofa", "front porch", "hallway chair",
        "bed", "shoe rack", "bookshelf", "bathroom shelf", "dresser",
        "living room table", "mail basket", "refrigerator door", "medicine cabinet", "front table",
        "coat rack", "entry bench", "kitchen chair", "charging station", "coffee table",
        "filing cabinet", "cup holder", "bedside drawer", "laundry room", "guest bed",
        "hall closet", "top drawer", "key hook", "garage shelf", "small bowl",
        "sink", "bathroom counter", "front door", "chair", "dresser drawer",
        "office desk", "phone table", "pantry shelf", "bathroom drawer", "kitchen sink",
        "entry table", "bedroom floor", "side table", "TV stand", "nightstand drawer",
    ]

    cases = []
    for item, location in zip(items, locations):
        verb = "are" if item.endswith("s") and not item.endswith("ss") else "is"
        cases.append({
            "category": "object",
            "memory": f"My {item} {verb} on the {location}.",
            "question": f"Where {'are' if verb == 'are' else 'is'} my {item}?",
            "expected_answer": f"Your {item} {verb} on the {location}.",
            "expected_fields": {
                "item": item,
                "location": location,
            },
        })
    return cases


def relationship_cases():
    names = [
        "Emma", "Liam", "Olivia", "Noah", "Ava",
        "Ethan", "Mia", "Lucas", "Sophia", "Mason",
        "Amelia", "Logan", "Harper", "James", "Ella",
        "Benjamin", "Grace", "Henry", "Chloe", "Jack",
        "Lily", "Owen", "Nora", "Samuel", "Isla",
    ]
    relationships = [
        "granddaughter", "grandson", "daughter", "son", "wife",
        "husband", "mother", "father", "sister", "brother",
        "friend", "neighbor", "granddaughter", "grandson", "daughter",
        "son", "wife", "husband", "mother", "father",
        "sister", "brother", "friend", "neighbor", "granddaughter",
    ]

    cases = []
    for name, relationship in zip(names, relationships):
        cases.append({
            "category": "relationship",
            "memory": f"{name} is my {relationship}.",
            "question": f"Who is {name}?",
            "expected_answer": f"{name} is your {relationship}.",
            "expected_fields": {
                "person": name,
                "relationship": relationship,
            },
        })
    return cases


def event_cases():
    cases_data = [
        ("Emma is visiting Saturday.", "When is Emma visiting?", "Emma is visiting Saturday.", {"person": "Emma", "event": "visiting", "date": "Saturday"}),
        ("Doctor appointment Tuesday at 2 PM.", "When is my doctor appointment?", "Your doctor appointment is Tuesday at 2 PM.", {"event": "doctor appointment", "date": "Tuesday", "time": "2 PM"}),
        ("Dentist appointment Friday at 10 AM.", "When is my dentist appointment?", "Your dentist appointment is Friday at 10 AM.", {"event": "dentist appointment", "date": "Friday", "time": "10 AM"}),
        ("Physical therapy appointment Monday at 9 AM.", "When is my physical therapy appointment?", "Your physical therapy appointment is Monday at 9 AM.", {"event": "physical therapy appointment", "date": "Monday", "time": "9 AM"}),
        ("Haircut appointment Wednesday at 3 PM.", "When is my haircut appointment?", "Your haircut appointment is Wednesday at 3 PM.", {"event": "haircut appointment", "date": "Wednesday", "time": "3 PM"}),
        ("Eye doctor appointment Thursday at 11 AM.", "When is my eye doctor appointment?", "Your eye doctor appointment is Thursday at 11 AM.", {"event": "eye doctor appointment", "date": "Thursday", "time": "11 AM"}),
        ("Lunch meeting Friday at 12 PM.", "When is my lunch meeting?", "Your lunch meeting is Friday at 12 PM.", {"event": "lunch meeting", "date": "Friday", "time": "12 PM"}),
        ("Family meeting Sunday at 4 PM.", "When is my family meeting?", "Your family meeting is Sunday at 4 PM.", {"event": "family meeting", "date": "Sunday", "time": "4 PM"}),
        ("Medication reminder Monday at 8 AM.", "When is my medication reminder?", "You have a reminder to take medication Monday at 8 AM.", {"type": "reminder", "task": "take medication", "date": "Monday", "time": "8 AM"}),
        ("Trash reminder Tuesday at 7 AM.", "When is my trash reminder?", "You have a reminder to trash Tuesday at 7 AM.", {"type": "reminder", "task": "trash", "date": "Tuesday", "time": "7 AM"}),
        ("Church event Sunday at 10 AM.", "When is my church event?", "Your church event is Sunday at 10 AM.", {"event": "church event", "date": "Sunday", "time": "10 AM"}),
        ("Community event Saturday at 1 PM.", "When is my community event?", "Your community event is Saturday at 1 PM.", {"event": "community event", "date": "Saturday", "time": "1 PM"}),
        ("Sarah is visiting Monday.", "When is Sarah visiting?", "Sarah is visiting Monday.", {"person": "Sarah", "event": "visiting", "date": "Monday"}),
        ("David is visiting Tuesday.", "When is David visiting?", "David is visiting Tuesday.", {"person": "David", "event": "visiting", "date": "Tuesday"}),
        ("Maria is visiting Wednesday.", "When is Maria visiting?", "Maria is visiting Wednesday.", {"person": "Maria", "event": "visiting", "date": "Wednesday"}),
        ("Robert is visiting Thursday.", "When is Robert visiting?", "Robert is visiting Thursday.", {"person": "Robert", "event": "visiting", "date": "Thursday"}),
        ("Susan is visiting Friday.", "When is Susan visiting?", "Susan is visiting Friday.", {"person": "Susan", "event": "visiting", "date": "Friday"}),
        ("Cardiology appointment Monday at 1 PM.", "When is my cardiology appointment?", "Your cardiology appointment is Monday at 1 PM.", {"event": "cardiology appointment", "date": "Monday", "time": "1 PM"}),
        ("Pharmacy appointment Tuesday at 5 PM.", "When is my pharmacy appointment?", "Your pharmacy appointment is Tuesday at 5 PM.", {"event": "pharmacy appointment", "date": "Tuesday", "time": "5 PM"}),
        ("Bank meeting Wednesday at 2 PM.", "When is my bank meeting?", "Your bank meeting is Wednesday at 2 PM.", {"event": "bank meeting", "date": "Wednesday", "time": "2 PM"}),
        ("Garden event Thursday at 6 PM.", "When is my garden event?", "Your garden event is Thursday at 6 PM.", {"event": "garden event", "date": "Thursday", "time": "6 PM"}),
        ("Breakfast meeting Friday at 8 AM.", "When is my breakfast meeting?", "Your breakfast meeting is Friday at 8 AM.", {"event": "breakfast meeting", "date": "Friday", "time": "8 AM"}),
        ("Exercise reminder Saturday at 9 AM.", "When is my exercise reminder?", "You have a reminder to exercise Saturday at 9 AM.", {"type": "reminder", "task": "exercise", "date": "Saturday", "time": "9 AM"}),
        ("Water plants reminder Sunday at 7 PM.", "When is my water plants reminder?", "You have a reminder to water plants Sunday at 7 PM.", {"type": "reminder", "task": "water plants", "date": "Sunday", "time": "7 PM"}),
        ("Clinic appointment Thursday at 10 AM.", "When is my clinic appointment?", "Your clinic appointment is Thursday at 10 AM.", {"event": "clinic appointment", "date": "Thursday", "time": "10 AM"}),
    ]

    return [
        {
            "category": "event",
            "memory": memory,
            "question": question,
            "expected_answer": expected_answer,
            "expected_fields": expected_fields,
        }
        for memory, question, expected_answer, expected_fields in cases_data
    ]


def build_dataset():
    return object_cases() + relationship_cases() + event_cases()


def noisy_cases():
    object_data = [
        ("My glasses are on night stand", "Where's my glass?", "Your glasses are on the nightstand.", {"item": "glasses", "location": "nightstand"}),
        ("Backpack closet", "Where backpack?", "Your backpack is in the closet.", {"item": "backpack", "location": "closet"}),
        ("Coffee cup table", "Where coffee cup?", "Your coffee cup is on the table.", {"item": "coffee cup", "location": "table"}),
        ("My car key in car", "Where car key?", "Your car key is in the car.", {"item": "car key", "location": "car"}),
        ("Pills drawer", "Where pills?", "Your pills are in the drawer.", {"item": "pills", "location": "drawer"}),
        ("Phone kitchen counter", "Where phone?", "Your phone is on the kitchen counter.", {"item": "phone", "location": "kitchen counter"}),
        ("Notebook desk", "Where notebook?", "Your notebook is on the desk.", {"item": "notebook", "location": "desk"}),
        ("Remote control sofa", "Where remote?", "Your remote control is on the sofa.", {"item": "remote control", "location": "sofa"}),
        ("Water bottle porch", "Where water bottle?", "Your water bottle is on the porch.", {"item": "water bottle", "location": "porch"}),
        ("Umbrella hallway chair", "Where umbrella?", "Your umbrella is on the hallway chair.", {"item": "umbrella", "location": "hallway chair"}),
        ("Jacket bed", "Where jacket?", "Your jacket is on the bed.", {"item": "jacket", "location": "bed"}),
        ("Shoes shoe rack", "Where shoes?", "Your shoes are on the shoe rack.", {"item": "shoes", "location": "shoe rack"}),
        ("Book bookshelf", "Where book?", "Your book is on the bookshelf.", {"item": "book", "location": "bookshelf"}),
        ("Hearing aid bathroom shelf", "Where hearing aid?", "Your hearing aid is on the bathroom shelf.", {"item": "hearing aid", "location": "bathroom shelf"}),
        ("Watch dresser", "Where watch?", "Your watch is on the dresser.", {"item": "watch", "location": "dresser"}),
        ("Charger living room table", "Where charger?", "Your charger is on the living room table.", {"item": "charger", "location": "living room table"}),
        ("Mail basket", "Where mail?", "Your mail is in the basket.", {"item": "mail", "location": "basket"}),
        ("Calendar refrigerator door", "Where calendar?", "Your calendar is on the refrigerator door.", {"item": "calendar", "location": "refrigerator door"}),
        ("Grocery list front table", "Where grocery list?", "Your grocery list is on the front table.", {"item": "grocery list", "location": "front table"}),
        ("Hat coat rack", "Where hat?", "Your hat is on the coat rack.", {"item": "hat", "location": "coat rack"}),
        ("Scarf entry bench", "Where scarf?", "Your scarf is on the entry bench.", {"item": "scarf", "location": "entry bench"}),
        ("Purse kitchen chair", "Where purse?", "Your purse is on the kitchen chair.", {"item": "purse", "location": "kitchen chair"}),
        ("Tablet charging station", "Where tablet?", "Your tablet is on the charging station.", {"item": "tablet", "location": "charging station"}),
        ("Newspaper coffee table", "Where newspaper?", "Your newspaper is on the coffee table.", {"item": "newspaper", "location": "coffee table"}),
        ("Folder filing cabinet", "Where folder?", "Your folder is in the filing cabinet.", {"item": "folder", "location": "filing cabinet"}),
    ]

    relationship_data = [
        ("Emma my granddaughter", "Who Emma?", "Emma is your granddaughter.", {"person": "Emma", "relationship": "granddaughter"}),
        ("Liam my grandson", "Who's Liam?", "Liam is your grandson.", {"person": "Liam", "relationship": "grandson"}),
        ("Olivia daughter", "Who Olivia?", "Olivia is your daughter.", {"person": "Olivia", "relationship": "daughter"}),
        ("Noah my son", "Who Noah?", "Noah is your son.", {"person": "Noah", "relationship": "son"}),
        ("Ava wife", "Who Ava?", "Ava is your wife.", {"person": "Ava", "relationship": "wife"}),
        ("Ethan husband", "Who Ethan?", "Ethan is your husband.", {"person": "Ethan", "relationship": "husband"}),
        ("Mia mother", "Who Mia?", "Mia is your mother.", {"person": "Mia", "relationship": "mother"}),
        ("Lucas father", "Who Lucas?", "Lucas is your father.", {"person": "Lucas", "relationship": "father"}),
        ("Sophia sister", "Who Sophia?", "Sophia is your sister.", {"person": "Sophia", "relationship": "sister"}),
        ("Mason brother", "Who Mason?", "Mason is your brother.", {"person": "Mason", "relationship": "brother"}),
        ("John neighbor", "Who John?", "John is your neighbor.", {"person": "John", "relationship": "neighbor"}),
        ("Harper friend", "Who Harper?", "Harper is your friend.", {"person": "Harper", "relationship": "friend"}),
        ("James grandson", "Who James?", "James is your grandson.", {"person": "James", "relationship": "grandson"}),
        ("Sarah daughter", "Who Sarah?", "Sarah is your daughter.", {"person": "Sarah", "relationship": "daughter"}),
        ("Grace sister", "Who Grace?", "Grace is your sister.", {"person": "Grace", "relationship": "sister"}),
    ]

    event_data = [
        ("Emma visiting Saturday", "When Emma visiting?", "Emma is visiting Saturday.", {"person": "Emma", "event": "visiting", "date": "Saturday"}),
        ("Doctor Tuesday two pm", "When doctor appointment?", "Your doctor is Tuesday at 2 PM.", {"event": "doctor", "date": "Tuesday", "time": "2 PM"}),
        ("Doctor appointment Tuesday two pm", "When doctor appointment?", "Your doctor appointment is Tuesday at 2 PM.", {"event": "doctor appointment", "date": "Tuesday", "time": "2 PM"}),
        ("Dentist Friday ten am", "When dentist appointment?", "Your dentist is Friday at 10 AM.", {"event": "dentist", "date": "Friday", "time": "10 AM"}),
        ("Dentist appointment Friday ten am", "When dentist appointment?", "Your dentist appointment is Friday at 10 AM.", {"event": "dentist appointment", "date": "Friday", "time": "10 AM"}),
        ("Therapy appointment Monday nine am", "When therapy appointment?", "Your therapy appointment is Monday at 9 AM.", {"event": "therapy appointment", "date": "Monday", "time": "9 AM"}),
        ("Haircut Wednesday three pm", "When haircut?", "Your haircut is Wednesday at 3 PM.", {"event": "haircut", "date": "Wednesday", "time": "3 PM"}),
        ("Eye doctor Thursday eleven am", "When eye doctor?", "Your eye doctor is Thursday at 11 AM.", {"event": "eye doctor", "date": "Thursday", "time": "11 AM"}),
        ("Lunch meeting Friday noon", "When lunch meeting?", "Your lunch meeting is Friday at 12 PM.", {"event": "lunch meeting", "date": "Friday", "time": "12 PM"}),
        ("Medication reminder Monday eight am", "When medication reminder?", "You have a reminder to take medication Monday at 8 AM.", {"type": "reminder", "task": "take medication", "date": "Monday", "time": "8 AM"}),
        ("Sarah visit Tuesday", "When Sarah visit?", "Sarah is visiting Tuesday.", {"person": "Sarah", "event": "visiting", "date": "Tuesday"}),
        ("Bank meeting Wednesday two pm", "When bank meeting?", "Your bank meeting is Wednesday at 2 PM.", {"event": "bank meeting", "date": "Wednesday", "time": "2 PM"}),
        ("Clinic Thursday ten am", "When clinic appointment?", "Your clinic is Thursday at 10 AM.", {"event": "clinic", "date": "Thursday", "time": "10 AM"}),
        ("Exercise reminder Saturday nine am", "When exercise reminder?", "You have a reminder to exercise Saturday at 9 AM.", {"type": "reminder", "task": "exercise", "date": "Saturday", "time": "9 AM"}),
        ("Family meeting Sunday four pm", "When family meeting?", "Your family meeting is Sunday at 4 PM.", {"event": "family meeting", "date": "Sunday", "time": "4 PM"}),
    ]

    cases = []
    for category, rows in [
        ("object", object_data),
        ("relationship", relationship_data),
        ("event", event_data),
    ]:
        for memory, question, expected_answer, expected_fields in rows:
            cases.append({
                "mode": "noisy",
                "category": category,
                "memory": memory,
                "question": question,
                "expected_answer": expected_answer,
                "expected_fields": expected_fields,
            })
    return cases


def comfort_cases():
    rows = [
        ("I confused.", "It's okay. Take your time. I'm here with you."),
        ("I am confused.", "It's okay. Take your time. I'm here with you."),
        ("I scared.", "You are safe. Let's figure things out together."),
        ("I'm scared.", "You are safe. Let's figure things out together."),
        ("I afraid.", "You are safe. Let's figure things out together."),
        ("I worried.", "You are safe. Let's figure things out together."),
        ("Where am I?", "You are safe. I am here to help."),
        ("Who are you?", "I am your assistant. I'm here to help you remember things."),
        ("I don't remember.", "It's okay. I can help you remember."),
        ("I cannot remember.", "It's okay. I can help you remember."),
    ]

    return [
        {
            "mode": "comfort",
            "category": "comfort",
            "input": text,
            "expected_answer": expected_answer,
        }
        for text, expected_answer in rows
    ]


def clean_cases():
    cases = build_dataset()
    for case in cases:
        case["mode"] = "clean"
    return cases


def fields_match(memory, expected_fields):
    for field, expected in expected_fields.items():
        actual = memory.get(field, "")
        if actual.lower() != expected.lower():
            return False
    return True


class LocalOnlyRequests:
    class Response:
        @staticmethod
        def json():
            return {"response": "I do not know yet."}

    @staticmethod
    def post(*args, **kwargs):
        return LocalOnlyRequests.Response()


def evaluate_case(assistant, case):
    saved_memories = []

    def load_memories():
        return list(saved_memories)

    def save_memories(memories):
        saved_memories[:] = memories

    assistant["load_memories"] = load_memories
    assistant["save_memories"] = save_memories

    extraction_start = time.perf_counter()
    memory = assistant["extract_memory"](case["memory"])
    extraction_time = time.perf_counter() - extraction_start

    extraction_ok = fields_match(memory, case["expected_fields"])

    assistant["save_or_update"](memory)

    original_requests = sys.modules.get("requests")
    sys.modules["requests"] = LocalOnlyRequests()
    response_start = time.perf_counter()
    try:
        answer = assistant["answer_question"](case["question"])
    finally:
        if original_requests is None:
            del sys.modules["requests"]
        else:
            sys.modules["requests"] = original_requests
    response_time = time.perf_counter() - response_start

    retrieval_ok = answer.strip().lower() == case["expected_answer"].lower()

    return {
        "mode": case.get("mode", "clean"),
        "category": case["category"],
        "input": case["memory"],
        "memory": case["memory"],
        "question": case["question"],
        "expected_answer": case["expected_answer"],
        "actual_answer": answer,
        "expected_fields": case["expected_fields"],
        "actual_fields": {
            field: memory.get(field, "")
            for field in ["item", "person", "relationship", "event", "location", "date", "time"]
        },
        "extraction_ok": extraction_ok,
        "retrieval_ok": retrieval_ok,
        "extraction_time_sec": extraction_time,
        "retrieval_time_sec": response_time,
        "response_time_sec": response_time,
    }


def evaluate_comfort_case(assistant, case):
    start = time.perf_counter()
    detected = assistant["detect_confusion"](case["input"])
    answer = assistant["generate_comfort_response"](case["input"]) if detected else "Not detected."
    retrieval_time = time.perf_counter() - start
    ok = detected and answer == case["expected_answer"]

    return {
        "mode": "comfort",
        "category": "comfort",
        "input": case["input"],
        "memory": "",
        "question": case["input"],
        "expected_answer": case["expected_answer"],
        "actual_answer": answer,
        "expected_fields": {},
        "actual_fields": {},
        "extraction_ok": True,
        "retrieval_ok": ok,
        "comfort_ok": ok,
        "extraction_time_sec": 0.0,
        "retrieval_time_sec": retrieval_time,
        "response_time_sec": retrieval_time,
    }


def accuracy(results, mode, category, field):
    category_results = [
        result
        for result in results
        if result["mode"] == mode and result["category"] == category
    ]
    if not category_results:
        return 0.0

    correct = sum(1 for result in category_results if result[field])
    return correct / len(category_results) * 100


def average_response_time(results, mode=None):
    selected = [
        result
        for result in results
        if mode is None or result["mode"] == mode
    ]
    if not selected:
        return 0.0

    return sum(result["response_time_sec"] for result in selected) / len(selected)


def average_time(results, field):
    if not results:
        return 0.0

    return sum(result[field] for result in results) / len(results)


def comfort_accuracy(results):
    comfort_results = [result for result in results if result["category"] == "comfort"]
    if not comfort_results:
        return 0.0

    correct = sum(1 for result in comfort_results if result.get("comfort_ok"))
    return correct / len(comfort_results) * 100


def failed_cases(results):
    failures = []
    for result in results:
        if result["extraction_ok"] and result["retrieval_ok"]:
            continue

        failures.append({
            "mode": result["mode"],
            "category": result["category"],
            "input": result["input"],
            "question": result["question"],
            "expected": result["expected_answer"],
            "actual": result["actual_answer"],
            "expected_answer": result["expected_answer"],
            "actual_answer": result["actual_answer"],
            "expected_fields": result["expected_fields"],
            "actual_fields": result["actual_fields"],
            "extraction_ok": result["extraction_ok"],
            "retrieval_ok": result["retrieval_ok"],
        })
    return failures


def main():
    assistant = load_assistant_functions()
    dataset = clean_cases() + noisy_cases()
    results = [evaluate_case(assistant, case) for case in dataset]
    results.extend(evaluate_comfort_case(assistant, case) for case in comfort_cases())

    summary = {
        "total_cases": len(results),
        "clean_cases": len([result for result in results if result["mode"] == "clean"]),
        "noisy_cases": len([result for result in results if result["mode"] == "noisy"]),
        "comfort_cases": len([result for result in results if result["mode"] == "comfort"]),
        "clean_object_accuracy": accuracy(results, "clean", "object", "retrieval_ok"),
        "noisy_object_accuracy": accuracy(results, "noisy", "object", "retrieval_ok"),
        "clean_relationship_accuracy": accuracy(results, "clean", "relationship", "retrieval_ok"),
        "noisy_relationship_accuracy": accuracy(results, "noisy", "relationship", "retrieval_ok"),
        "clean_event_accuracy": accuracy(results, "clean", "event", "retrieval_ok"),
        "noisy_event_accuracy": accuracy(results, "noisy", "event", "retrieval_ok"),
        "comfort_detection_accuracy": comfort_accuracy(results),
        "clean_object_extraction_accuracy": accuracy(results, "clean", "object", "extraction_ok"),
        "noisy_object_extraction_accuracy": accuracy(results, "noisy", "object", "extraction_ok"),
        "clean_relationship_extraction_accuracy": accuracy(results, "clean", "relationship", "extraction_ok"),
        "noisy_relationship_extraction_accuracy": accuracy(results, "noisy", "relationship", "extraction_ok"),
        "clean_event_extraction_accuracy": accuracy(results, "clean", "event", "extraction_ok"),
        "noisy_event_extraction_accuracy": accuracy(results, "noisy", "event", "extraction_ok"),
        "average_response_time_sec": average_response_time(results),
        "clean_average_response_time_sec": average_response_time(results, "clean"),
        "noisy_average_response_time_sec": average_response_time(results, "noisy"),
        "average_extraction_time_sec": average_time(results, "extraction_time_sec"),
        "average_retrieval_time_sec": average_time(results, "retrieval_time_sec"),
    }

    report = {
        "summary": summary,
        "failed_cases": failed_cases(results),
        "results": results,
    }

    with open("evaluation_results.json", "w") as file:
        json.dump(report, file, indent=2)

    print("=================================")
    print("ALZHEIMER ASSISTANT EVALUATION")
    print("==============================")
    print()
    print(f"Clean Object Accuracy: {summary['clean_object_accuracy']:.0f}%")
    print(f"Noisy Object Accuracy: {summary['noisy_object_accuracy']:.0f}%")
    print()
    print(f"Clean Relationship Accuracy: {summary['clean_relationship_accuracy']:.0f}%")
    print(f"Noisy Relationship Accuracy: {summary['noisy_relationship_accuracy']:.0f}%")
    print()
    print(f"Clean Event Accuracy: {summary['clean_event_accuracy']:.0f}%")
    print(f"Noisy Event Accuracy: {summary['noisy_event_accuracy']:.0f}%")
    print()
    print(f"Comfort Detection Accuracy: {summary['comfort_detection_accuracy']:.0f}%")
    print()
    print(f"Average Extraction Time: {summary['average_extraction_time_sec']:.4f} sec")
    print(f"Average Retrieval Time: {summary['average_retrieval_time_sec']:.4f} sec")
    print()
    print(f"Total Failures: {len(report['failed_cases'])}")
    print()
    print("=================================")
    print("Saved detailed results to evaluation_results.json")


if __name__ == "__main__":
    main()
