import unittest

import assistant

def load_assistant_functions():
    return assistant.__dict__


class PeopleRelationshipMemoryTests(unittest.TestCase):
    def setUp(self):
        self.assistant = load_assistant_functions()

    def test_extracts_person_relationship_generically(self):
        for relationship in [
            "granddaughter", "grandson", "daughter", "son", "wife", "husband",
            "mother", "father", "sister", "brother", "friend", "neighbor"
        ]:
            memory = self.assistant["extract_memory"](f"Emma is my {relationship}.")

            self.assertEqual(memory["person"], "Emma")
            self.assertEqual(memory["relationship"], relationship)

    def test_answers_who_is_person(self):
        memory = self.assistant["extract_memory"]("Emma is my granddaughter.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("Who is Emma?")

        self.assertEqual(answer, "Emma is your granddaughter.")

    def test_answers_who_is_relationship(self):
        memory = self.assistant["extract_memory"]("Emma is my granddaughter.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("Who is my granddaughter?")

        self.assertEqual(answer, "Your granddaughter is Emma.")

    def test_preserves_object_location_answer(self):
        memory = self.assistant["extract_memory"]("My glasses are on the nightstand.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("Where are my glasses?")

        self.assertEqual(answer, "Your glasses are on the nightstand.")

    def test_regex_object_extraction_avoids_invented_fields(self):
        memory = self.assistant["extract_memory_with_ai"]("My glasses are on the nightstand.")

        self.assertEqual(memory["item"], "glasses")
        self.assertEqual(memory["location"], "nightstand")
        self.assertEqual(memory["location_preposition"], "on")
        self.assertEqual(memory["person"], "")
        self.assertEqual(memory["relationship"], "")
        self.assertEqual(memory["event"], "")
        self.assertEqual(memory["source"], "regex")
        self.assertEqual(memory["confidence"], 1.0)

    def test_regex_relationship_extraction_source(self):
        memory = self.assistant["extract_memory_with_ai"]("Emma is my granddaughter.")

        self.assertEqual(memory["person"], "Emma")
        self.assertEqual(memory["relationship"], "granddaughter")
        self.assertEqual(memory["source"], "regex")
        self.assertEqual(memory["confidence"], 1.0)

    def test_regex_appointment_extraction_source(self):
        memory = self.assistant["extract_memory_with_ai"]("Doctor appointment Tuesday at 2 PM.")

        self.assertEqual(memory["event"], "doctor appointment")
        self.assertEqual(memory["date"], "Tuesday")
        self.assertEqual(memory["time"], "2 PM")
        self.assertEqual(memory["source"], "regex")
        self.assertEqual(memory["confidence"], 1.0)

    def test_answers_person_visit_date(self):
        memory = self.assistant["extract_memory"]("Emma is visiting Saturday.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("When is Emma visiting?")

        self.assertEqual(memory["person"], "Emma")
        self.assertEqual(memory["event"], "visiting")
        self.assertEqual(memory["date"], "Saturday")
        self.assertEqual(answer, "Emma is visiting Saturday.")

    def test_answers_doctor_appointment_date_time(self):
        memory = self.assistant["extract_memory"]("Doctor appointment Tuesday at 2 PM.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("When is my doctor appointment?")

        self.assertEqual(memory["event"], "doctor appointment")
        self.assertEqual(memory["date"], "Tuesday")
        self.assertEqual(memory["time"], "2 PM")
        self.assertEqual(answer, "Your doctor appointment is Tuesday at 2 PM.")

    def test_answers_dentist_appointment_date_time(self):
        memory = self.assistant["extract_memory"]("Dentist appointment Friday at 10 AM.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("When is my dentist appointment?")

        self.assertEqual(memory["event"], "dentist appointment")
        self.assertEqual(memory["date"], "Friday")
        self.assertEqual(memory["time"], "10 AM")
        self.assertEqual(answer, "Your dentist appointment is Friday at 10 AM.")

    def test_generates_daily_summary(self):
        memories = [
            self.assistant["extract_memory"]("My glasses are on the nightstand."),
            self.assistant["extract_memory"]("Emma is my granddaughter."),
            self.assistant["extract_memory"]("Emma is visiting Saturday."),
            self.assistant["extract_memory"]("Doctor appointment Tuesday at 2 PM."),
        ]

        summary = self.assistant["generate_daily_summary"](memories)

        self.assertIn("* Emma is visiting Saturday.", summary)
        self.assertIn("* Your doctor appointment is Tuesday at 2 PM.", summary)
        self.assertIn("* Emma is your granddaughter.", summary)
        self.assertIn("* Your glasses are on the nightstand.", summary)

    def test_generates_empty_daily_summary(self):
        summary = self.assistant["generate_daily_summary"]([])

        self.assertEqual(summary, "I do not have anything saved yet.")

    def test_daily_summary_deduplicates_latest_memory(self):
        memories = [
            self.assistant["extract_memory"]("My glasses are on the table."),
            self.assistant["extract_memory"]("My glasses are on the nightstand."),
        ]

        summary = self.assistant["generate_daily_summary"](memories)

        self.assertNotIn("table", summary)
        self.assertIn("* Your glasses are on the nightstand.", summary)

    def test_noisy_object_retrieval(self):
        memory = self.assistant["extract_memory"]("Coffee cup table.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("Where coffee cup?")

        self.assertEqual(memory["item"], "coffee cup")
        self.assertEqual(memory["location"], "table")
        self.assertEqual(answer, "Your coffee cup is on the table.")

    def test_noisy_relationship_retrieval(self):
        memory = self.assistant["extract_memory"]("Emma my granddaughter.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("Who Emma?")

        self.assertEqual(memory["person"], "Emma")
        self.assertEqual(memory["relationship"], "granddaughter")
        self.assertEqual(answer, "Emma is your granddaughter.")

    def test_noisy_event_retrieval(self):
        memory = self.assistant["extract_memory"]("Doctor Tuesday two pm.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("When doctor appointment?")

        self.assertEqual(memory["event"], "doctor")
        self.assertEqual(memory["date"], "Tuesday")
        self.assertEqual(memory["time"], "2 PM")
        self.assertEqual(answer, "Your doctor is Tuesday at 2 PM.")

    def test_comfort_detection(self):
        self.assertTrue(self.assistant["detect_confusion"]("I confused."))
        self.assertEqual(
            self.assistant["generate_comfort_response"]("I scared."),
            "You are safe. Let's figure things out together."
        )

    def test_reminder_extraction(self):
        memory = self.assistant["extract_memory"]("Remind me to call Emma Saturday at 5 PM.")

        self.assertEqual(memory["type"], "reminder")
        self.assertEqual(memory["task"], "call Emma")
        self.assertEqual(memory["person"], "Emma")
        self.assertEqual(memory["date"], "Saturday")
        self.assertEqual(memory["time"], "5 PM")

    def test_reminder_recall(self):
        memory = self.assistant["extract_memory"]("Remind me to take pills at 8 PM.")
        self.assistant["load_memories"] = lambda: [memory]

        answer = self.assistant["answer_question"]("When do I take pills?")

        self.assertEqual(answer, "You have a reminder to take pills at 8 PM.")

    def test_daily_summary_includes_reminders(self):
        memories = [
            self.assistant["extract_memory"]("My glasses are on the nightstand."),
            self.assistant["extract_memory"]("Remind me to take pills at 8 PM."),
        ]

        summary = self.assistant["generate_daily_summary"](memories)

        self.assertIn("* You have a reminder to take pills at 8 PM.", summary)

    def test_caregiver_auth_api(self):
        import app

        ok = app.auth_caregiver(app.CaregiverAuthRequest(pin="1234"))
        bad = app.auth_caregiver(app.CaregiverAuthRequest(pin="0000"))

        self.assertEqual(ok, {"ok": True})
        self.assertEqual(bad, {"ok": False, "error": "Invalid PIN"})


if __name__ == "__main__":
    unittest.main()
