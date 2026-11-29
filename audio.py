import asyncio
import os
import sys
import tempfile
import time
import wave
import numpy as np
import edge_tts
import groq
import sounddevice
import sounddevice as sd
from dotenv import load_dotenv
from google.auth.transport import grpc
from tenacity import sleep

from errors import PathNotFoundError, NoAPIKeyError, WrongEnvironmentSettingError


async def generate_audio(text, voice, rate, output_file):
    """Generate audio from text
        :param text: The text to be played into the voice.
        :type text: str
        :param voice: The voice to be played into
        :type voice: str
        :param rate: The audio rate to be played into (e.g. +10%)
        :type rate: str
        :param output_file: The file to be saved into
    """
    try:
        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    except edge_tts.exceptions.EdgeTTSException:
        pass
    await communicate.save(output_file)

def tts(text, instance, player):
    """Converts text to speech
    :param text: The text to be played into the voice.
    :type text: str
    :param instance: The instance of the player.
    :param player: The player to be played into.
    :return:
    """
    # Creating temporary directory
    with (tempfile.TemporaryDirectory() as tmpdir):
        filepath = os.path.join(tmpdir, "tts.mp3")
        if not os.path.exists(filepath):
            raise PathNotFoundError(f"The path {filepath} does not exist")

        # Generating audio
        asyncio.run(generate_audio(text, "pl-PL-MarekNeural","+5%", filepath))

        try:
            media = instance.media_new(filepath)
            player.set_media(media)

            # Runs audio
            player.play()
            start = time.monotonic()

            while not player.is_playing():
                time.sleep(0.05)
                if time.monotonic() - start > 5:
                    break

            while player.is_playing():
                time.sleep(0.2)

            player.stop()
            return None

        except Exception as e:
            print(e)

def stt(filename="stt.wav", samplerate=16000, channels=1, dtype="int16", max_duration=30):
    """Records audio and converts speech into text
    :param filename: name of the audio file
    :type filename: str
    :param samplerate: sampling rate
    :type samplerate: int
    :param channels: number of channels
    :type channels: int
    :param dtype: type of the audio file coding
    :type dtype: str
    :param max_duration: max duration of the audio in seconds
    :type max_duration: int
    :return:
    """

    load_dotenv()

    try:
        groq_api_key = os.environ["GROQ_API_KEY"]
    except KeyError:
        raise NoAPIKeyError("You need to set the GROQ_API_KEY environment variable to be able to speak")

    client = groq.Groq(api_key=groq_api_key)
    print("Speak:")

    try:
        block_size = int(samplerate * 0.1)
        silence_duration = float(os.getenv("SILENCE_DURATION", 1))
        background_sound_volume = int(os.getenv("BACKGROUND_SOUND_VOLUME", 55))
    except ValueError:
        raise WrongEnvironmentSettingError("Some of the environment variables are invalid")

    blocks = []

    volume_try = 0
    quiet_time = 0
    record_time = 0.0
    ignore_quiet_time = True

    try:
        # Records audio from your mic until you'll be quiet for a while
        with sd.InputStream(samplerate=samplerate,channels=channels,dtype=dtype,) as stream:
            while True:
                record_time += 0.1
                block, _ = stream.read(block_size)
                rms = np.sqrt(np.mean(block.astype(np.float32)**2))
                sound_volume = rms

                # If user haven't spoked even for a while
                if record_time >= max_duration and ignore_quiet_time is True:
                    return 0
                # If record hit max duration
                elif record_time >= max_duration:
                    break

                # Stores last audio block before user spoken
                if ignore_quiet_time:
                    last_block = block
                else:
                    blocks.append(block)

                # Stops recording when user is gonna be quiet
                if sound_volume <= background_sound_volume and ignore_quiet_time is False:
                    quiet_time += 1
                    volume_try = 0
                elif sound_volume > background_sound_volume and ignore_quiet_time is True:
                    ignore_quiet_time = False
                    blocks.append(last_block)
                    blocks.append(block)
                else:
                    volume_try += 1
                    if volume_try >= 2:
                        quiet_time = 0

                if quiet_time > int(silence_duration*10):
                    break

    except sounddevice.PortAudioError as e:
        raise e
    except Exception as e:
        print(e)
        sys.exit(1)

    # Saves audio to the file
    with wave.open (filename, "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(2)
        f.setframerate(samplerate)
        f.writeframes(np.concatenate(blocks).tobytes())

    # Generates transcription from audio
    for model in ["whisper-large-v3","whisper-large-v3-turbo"]:
        try:
            with open (filename, "rb") as f:
                transcption = client.audio.transcriptions.create(
                    file=f,
                    model=model,
                    response_format="json",
                    prompt=os.getenv("GROQ_PROMPT"),
                    language=os.getenv("GROQ_LANGUAGE"),
                )
                break
        except groq.APIConnectionError:
            break
        except groq.APIError:
            pass

    return transcption.text