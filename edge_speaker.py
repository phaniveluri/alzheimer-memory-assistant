import asyncio
import edge_tts
import os
import sys
import playsound

text = " ".join(sys.argv[1:])

if text.strip() == "":
    text = "Hello. Everything is okay."

output_file = "edge_response.mp3"

async def main():
    communicate = edge_tts.Communicate(
        text,
        voice="en-US-JennyNeural",
        rate="-10%",
        volume="+0%"
    )
    await communicate.save(output_file)

asyncio.run(main())

playsound.playsound(output_file)