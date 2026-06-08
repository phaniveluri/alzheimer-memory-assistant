import json
import re
import time

import sounddevice as sd
import whisper
from scipy.io.wavfile import write

import assistant


SAMPLE_RATE = 16000
SECONDS = 6
AUDIO_FILE = "voice_eval_audio.wav"
RESULTS_FILE = "voice_evaluation_results.json"


VOICE_CASES = [
    {
        "category": "object",
        "setup_memory": "My glasses are on the nightstand.",
        "spoken_prompt": "Where are my glasses?",
        "expected_answer": "Your glasses are on the nightstand.",
    },
    {
        "category": "object",
        "setup_memory": "My backpack is in the closet.",
        "spoken_prompt": "Where is my backpack?",
        "expected_answer": "Your backpack is in the closet.",
    },
    {
        "category": "object",
        "setup_memory": "My coffee cup is on the table.",
        "spoken_prompt": "Where is my coffee cup?",
        "expected_answer": "Your coffee cup is on the table.",
    },
    {
        "category": "object",
        "setup_memory": "My car key is in the car.",
        "spoken_prompt": "Where is my car key?",
        "expected_answer": "Your car key is in the car.",
    },
    {
        "category": "object",
        "setup_memory": "My pills are in the drawer.",
        "spoken_prompt": "Where are my pills?",
        "expected_answer": "Your pills are in the drawer.",
    },
    {
        "category": "object",
        "setup_memory": "My phone is on the kitchen counter.",
        "spoken_prompt": "Where is my phone?",
        "expected_answer": "Your phone is on the kitchen counter.",
    },
    {
        "category": "relationship",
        "setup_memory": "Emma is my granddaughter.",
        "spoken_prompt": "Who is Emma?",
        "expected_answer": "Emma is your granddaughter.",
    },
    {
        "category": "relationship",
        "setup_memory": "John is my neighbor.",
        "spoken_prompt": "Who is John?",
        "expected_answer": "John is your neighbor.",
    },
    {
        "category": "relationship",
        "setup_memory": "Sarah is my daughter.",
        "spoken_prompt": "Who is Sarah?",
        "expected_answer": "Sarah is your daughter.",
    },
    {
        "category": "relationship",
        "setup_memory": "Liam is my grandson.",
        "spoken_prompt": "Who is Liam?",
        "expected_answer": "Liam is your grandson.",
    },
    {
        "category": "relationship",
        "setup_memory": "Grace is my sister.",
        "spoken_prompt": "Who is Grace?",
        "expected_answer": "Grace is your sister.",
    },
    {
        "category": "event",
        "setup_memory": "Emma is visiting Saturday.",
        "spoken_prompt": "When is Emma visiting?",
        "expected_answer": "Emma is visiting Saturday.",
    },
    {
        "category": "event",
        "setup_memory": "Doctor appointment Tuesday at 2 PM.",
        "spoken_prompt": "When is my doctor appointment?",
        "expected_answer": "Your doctor appointment is Tuesday at 2 PM.",
    },
    {
        "category": "event",
        "setup_memory": "Dentist appointment Friday at 10 AM.",
        "spoken_prompt": "When is my dentist appointment?",
        "expected_answer": "Your dentist appointment is Friday at 10 AM.",
    },
    {
        "category": "event",
        "setup_memory": "Lunch meeting Friday at 12 PM.",
        "spoken_prompt": "When is my lunch meeting?",
        "expected_answer": "Your lunch meeting is Friday at 12 PM.",
    },
    {
        "category": "event",
        "setup_memory": "Medication reminder Monday at 8 AM.",
        "spoken_prompt": "When is my medication reminder?",
        "expected_answer": "Your medication reminder is Monday at 8 AM.",
    },
    {
        "category": "comfort",
        "spoken_prompt": "I am confused.",
        "expected_answer": "It's okay. Take your time. I'm here with you.",
    },
    {
        "category": "comfort",
        "spoken_prompt": "I am scared.",
        "expected_answer": "You are safe. Let's figure things out together.",
    },
    {
        "category": "comfort",
        "spoken_prompt": "Where am I?",
        "expected_answer": "You are safe. I am here to help.",
    },
    {
        "category": "comfort",
        "spoken_prompt": "Who are you?",
        "expected_answer": "I am your assistant. I'm here to help you remember things.",
    },
]


def normalize_for_compare(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def answer_from_text(text):
    if assistant.detect_confusion(text):
        return assistant.generate_comfort_response(text)

    if assistant.is_summary_request(text):
        return assistant.generate_daily_summary(assistant.load_memories())

    lower = text.lower()
    if (
        text.strip().endswith("?")
        or "who" in lower
        or "where" in lower
        or "when" in lower
    ):
        return assistant.answer_question(text)

    memory = assistant.extract_memory_with_ai(text)
    if assistant.is_useful_memory(memory, text):
        return assistant.save_or_update(memory)

    return "Ignored."


def seed_memory(case, saved_memories):
    saved_memories.clear()
    setup_memory = case.get("setup_memory", "")
    if setup_memory:
        saved_memories.append(assistant.extract_memory(setup_memory))


def record_audio():
    audio = sd.rec(int(SECONDS * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1)
    sd.wait()
    write(AUDIO_FILE, SAMPLE_RATE, audio)


def run_case(index, total, case, whisper_model, saved_memories):
    seed_memory(case, saved_memories)

    print()
    print(f"Case {index}/{total} [{case['category']}]")
    print(f"Please say: {case['spoken_prompt']}")
    input("Press Enter to record...")

    record_audio()

    whisper_start = time.perf_counter()
    transcription = whisper_model.transcribe(
        AUDIO_FILE,
        fp16=False,
        language="en"
    )["text"].strip()
    whisper_time = time.perf_counter() - whisper_start

    answer_start = time.perf_counter()
    actual_answer = answer_from_text(transcription)
    answer_time = time.perf_counter() - answer_start

    transcript_ok = (
        normalize_for_compare(transcription)
        == normalize_for_compare(case["spoken_prompt"])
    )
    answer_ok = (
        actual_answer.strip().lower()
        == case["expected_answer"].lower()
    )

    print(f"Transcript: {transcription}")
    print(f"Expected answer: {case['expected_answer']}")
    print(f"Actual answer: {actual_answer}")
    print(f"Pass: {'yes' if answer_ok else 'no'}")

    return {
        "category": case["category"],
        "setup_memory": case.get("setup_memory", ""),
        "expected_phrase": case["spoken_prompt"],
        "transcript": transcription,
        "expected_answer": case["expected_answer"],
        "actual_answer": actual_answer,
        "transcript_ok": transcript_ok,
        "answer_ok": answer_ok,
        "whisper_time_sec": whisper_time,
        "answer_time_sec": answer_time,
    }


def accuracy(results, field):
    if not results:
        return 0.0

    return sum(1 for result in results if result[field]) / len(results) * 100


def average_time(results, field):
    if not results:
        return 0.0

    return sum(result[field] for result in results) / len(results)


def main():
    print("Loading Whisper...")
    whisper_model = whisper.load_model("tiny")

    saved_memories = []
    assistant.load_memories = lambda: list(saved_memories)
    assistant.save_memories = lambda memories: saved_memories.__setitem__(slice(None), memories)

    results = []
    for index, case in enumerate(VOICE_CASES, start=1):
        results.append(run_case(index, len(VOICE_CASES), case, whisper_model, saved_memories))

    failed_cases = [
        {
            "category": result["category"],
            "expected_phrase": result["expected_phrase"],
            "transcript": result["transcript"],
            "expected_answer": result["expected_answer"],
            "actual_answer": result["actual_answer"],
        }
        for result in results
        if not result["transcript_ok"] or not result["answer_ok"]
    ]

    report = {
        "summary": {
            "total_cases": len(results),
            "voice_transcript_accuracy": accuracy(results, "transcript_ok"),
            "voice_answer_accuracy": accuracy(results, "answer_ok"),
            "average_whisper_time_sec": average_time(results, "whisper_time_sec"),
            "average_answer_time_sec": average_time(results, "answer_time_sec"),
            "failed_cases": len(failed_cases),
        },
        "failed_cases": failed_cases,
        "results": results,
    }

    with open(RESULTS_FILE, "w") as file:
        json.dump(report, file, indent=2)

    print()
    print("VOICE EVALUATION REPORT")
    print("=======================")
    print(f"Voice Transcript Accuracy: {report['summary']['voice_transcript_accuracy']:.0f}%")
    print(f"Voice Answer Accuracy: {report['summary']['voice_answer_accuracy']:.0f}%")
    print(f"Average Whisper Time: {report['summary']['average_whisper_time_sec']:.2f} sec")
    print(f"Average Answer Time: {report['summary']['average_answer_time_sec']:.2f} sec")
    print(f"Failed Cases: {len(failed_cases)}")
    print(f"Saved detailed results to {RESULTS_FILE}")


if __name__ == "__main__":
    main()
