from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import winsound
from TTS.api import TTS

print("Loading XTTS once...")

tts = TTS(
    model_name="tts_models/multilingual/multi-dataset/xtts_v2",
    progress_bar=False
)

print("XTTS server ready.")

speaker_wav = "voices/loved_one.wav"
output_file = "cloned_voice/server_response.wav"

os.makedirs("cloned_voice", exist_ok=True)

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        try:
            data = json.loads(body)
            text = data.get("text", "Hello. Everything is okay.")

            print("Speaking:", text)

            tts.tts_to_file(
                text=text,
                speaker_wav=speaker_wav,
                language="en",
                file_path=output_file
            )

            # Play audio directly, without opening media player
            winsound.PlaySound(output_file, winsound.SND_FILENAME)

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")

        except Exception as e:
            print("Error:", e)
            self.send_response(500)
            self.end_headers()
            self.wfile.write(str(e).encode())

server = HTTPServer(("127.0.0.1", 5050), Handler)
server.serve_forever()