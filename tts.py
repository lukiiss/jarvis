import asyncio
import os
import subprocess
import tempfile
import time

import edge_tts
import vlc


async def generate_audio(text, voice, rate, output_file):
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await  communicate.save(output_file)

def speak(text, instance, player):
    with (tempfile.TemporaryDirectory() as tmpdir):
        filepath = os.path.join(tmpdir, "tts.mp3")
        a = time.monotonic()
#        subprocess.run([
#              "edge-tts",
#            "--text", str(text),
#            "--write-media", filepath,
#            "-v", "pl-PL-MarekNeural",
#            "--rate", "+5%"
#        ])
        asyncio.run(generate_audio(text, "pl-PL-MarekNeural","+5%", filepath))
        print(time.monotonic() - a)
        if not os.path.exists(filepath):
            return "I was not able to speak."
        try:
            media = instance.media_new(filepath)  # path to any short mp3 file
            player.set_media(media)
            player.play()
            start = time.monotonic()
            while not player.is_playing():
                time.sleep(0.05)
                if time.monotonic() - start > 5:
                    break
            while player.is_playing():
                time.sleep(0.2)
            player.stop()
            player.release()
        except Exception as e:
            print(e)
