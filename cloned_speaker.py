import sys
import os
from TTS.api import TTS

text = " ".join(sys.argv[1:])

if text.strip() == "":
    text = "Hello. Everything is okay."

print("Text to speak:")
print(text)

os.makedirs("cloned_voice", exist_ok=True)

output_file = "cloned_voice/assistant_response.wav"

print("Loading XTTS...")
tts = TTS(
    model_name="tts_models/multilingual/multi-dataset/xtts_v2",
    progress_bar=False
)

print("Generating cloned voice...")
tts.tts_to_file(
    text=text,
    speaker_wav="voices/loved_one.wav",
    language="en",
    file_path=output_file
)

print("Saved:", output_file)
os.startfile(os.path.abspath(output_file))