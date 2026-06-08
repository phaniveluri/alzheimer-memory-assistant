import whisper

print("Loading model...")

model = whisper.load_model("base")

result = model.transcribe("sample.wav.m4a")

print("\nYou said:")
print(result["text"])
