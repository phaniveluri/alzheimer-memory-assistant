import requests
import json
import re

def extract_json(text):
    match = re.search(r"\{.*\}", text, re.DOTALL)

    if not match:
        return None

    json_text = match.group(0)

    if not json_text.strip().endswith("}"):
        json_text += "}"

    try:
        return json.loads(json_text)
    except:
        return None


sentence = "Emma is visiting this Saturday afternoon."

prompt = f"""
You are extracting memory for an Alzheimer's assistant.

Return ONLY valid JSON.
No explanation.
No markdown.
Always include all fields.
Use empty string "" if unknown.
Never use null.

Sentence: {sentence}

Return exactly this JSON format:
{{
  "type": "",
  "person": "",
  "relationship": "",
  "event": "",
  "item": "",
  "location": "",
  "time": "",
  "date": ""
}}
"""

response = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "llama3.2:3b",
        "prompt": prompt,
        "stream": False
    }
)

raw = response.json()["response"]
print("RAW:")
print(raw)

memory = extract_json(raw)

print("\nPARSED:")
print(memory)