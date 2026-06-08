from TTS.api import TTS
import os

tts = TTS(
    model_name="tts_models/multilingual/multi-dataset/xtts_v2",
    progress_bar=True
)

text = "Hello. Everything is okay. Emma is visiting this weekend."

speaker_wav = "voices/loved_one_short.wav"
output_file = "cloned_voice/test_output.wav"

os.makedirs("cloned_voice", exist_ok=True)

tts.tts_to_file(
    text=text,
    speaker_wav=speaker_wav,
    language="en",
    file_path=output_file
)

print("Saved cloned voice to:", output_file)