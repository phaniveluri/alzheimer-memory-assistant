import whisper
import joblib

print("Loading Whisper...")
whisper_model = whisper.load_model("base")

print("Loading memory AI...")
memory_model = joblib.load("memory_classifier.pkl")

result = whisper_model.transcribe("sample.wav.m4a")
text = result["text"].strip()

print("\nYou said:")
print(text)

decision = memory_model.predict([text])[0]
print("Decision:", decision)

if decision == "store":
    with open("memories.txt", "a") as file:
        file.write(text + "\n")
    print("Saved to memories.txt")
else:
    print("Not saved")