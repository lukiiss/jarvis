import asyncio
import os
import tempfile
import time
import wave
from collections import deque

import aiohttp
import numpy as np
import edge_tts
import groq
import sounddevice as sd
from dotenv import load_dotenv
from openwakeword import Model, utils

from errors import PathNotFoundError, NoAPIKeyError, WrongEnvironmentSettingError, NoNetworkConnectionError, \
    NoPlayerError, AudioError

load_dotenv()
model = Model(wakeword_models=["hey jarvis"], inference_framework="onnx")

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
        await communicate.save(output_file)
    except edge_tts.exceptions.EdgeTTSException:
        raise AudioError
    except aiohttp.ClientConnectionError:
        raise NoNetworkConnectionError
    except KeyboardInterrupt:
        raise KeyboardInterrupt

def generate_text(filepath, client):
    # Generates transcription from audio
    model_count = 0
    for model in ["whisper-large-v3", "whisper-large-v3-turbo"]:
        model_count += 1
        try:
            with open(filepath, "rb") as f:
                transcription = client.audio.transcriptions.create(
                    file=f,
                    model=model,
                    response_format="json",
                    prompt=os.getenv("GROQ_PROMPT"),
                    language=os.getenv("GROQ_LANGUAGE"),
                )
                return transcription.text
        except (groq.APIConnectionError, groq.APITimeoutError):
            if model_count == 2:
                raise NoNetworkConnectionError
        except groq.APIError as e:
            if model_count == 2:
                print(e)
                return None

def record_audio(samplerate, channels, dtype, block_size, background_sound_volume, silence_duration, max_duration = None,  events = None, debug = False):
    """ Records audio from your mic until you'll be quiet for a while
    :param samplerate: sampling rate
    :type samplerate: int
    :param channels: number of channels
    :type channels: int
    :param dtype: type of the audio file coding
    :param block_size: size of the block in bytes
    :type block_size: int
    :param background_sound_volume: background sound volume
    :type background_sound_volume: int
    :param silence_duration: silence duration
    :type silence_duration: float
    :param max_duration: max duration of the audio in seconds
    :type max_duration: int
    :param events: list of events
    :type events: list
    :param debug: Shows how loud every block was if value is True
    :type debug: bool
    """

    blocks = []

    last_blocks = deque(maxlen=6)
    volume_try = 0
    quiet_time = 0
    speech_blocks = 0
    ignore_quiet_time = True
    start_time = time.monotonic()

    try:
        with sd.InputStream(samplerate=samplerate,channels=channels,dtype=dtype,) as stream:
            while True:
                #if events:
                 #   if events[1].is_set():
                 #       return None, speech_blocks
                record_time = time.monotonic() - start_time
                block, _ = stream.read(block_size)
                rms = np.sqrt(np.mean(block.astype(np.float32)**2))
                if debug and rms > background_sound_volume: print(rms)
                sound_volume = rms

                # If user haven't spoked even for a while
                if max_duration is not None:
                    if record_time >= max_duration and ignore_quiet_time is True:
                        return None, speech_blocks
                    # If record hit max duration
                    elif record_time >= max_duration:
                        break

                if sound_volume > background_sound_volume:
                    speech_blocks +=1

                # Stops recording when user is gonna be quiet
                if sound_volume <= background_sound_volume and ignore_quiet_time is False:
                    quiet_time += 1
                    volume_try = 0
                elif sound_volume > background_sound_volume and ignore_quiet_time is True:
                    ignore_quiet_time = False

                    if last_blocks is None:
                        pass
                    elif len(last_blocks) <= 5:
                        for last_block in last_blocks:
                            blocks.append(last_block)
                    else:
                        for block_index in range(-6,0):
                            blocks.append(last_blocks[block_index])
                    blocks.append(block)
                    continue
                else:
                   volume_try += 1
                   if volume_try >= 2:
                        quiet_time = 0

                # Stores last audio block before user spoken
                if ignore_quiet_time:
                    last_blocks.append(block)
                else:
                    blocks.append(block)

                if quiet_time > int(silence_duration*10):
                    break
        return blocks, speech_blocks

    except sd.PortAudioError as e:
        raise e
    except Exception as e:
        print(e)
        return None, speech_blocks

def tts(text, instance, player, voice="pl-PL-MarekNeural"):
    """Converts text to speech
    :param text: The text to be played into the voice.
    :type text: str
    :param instance: The instance of the player.
    :param player: The player to be played into.
    :param voice: voice of stt
    :type voice: str
    :return:
    """

    if not instance or not player:
        raise NoPlayerError

    # Creating temporary directory
    with (tempfile.TemporaryDirectory() as tmpdir):
        filepath = os.path.join(tmpdir, "tts.mp3")
        if not os.path.exists(tmpdir):
            raise PathNotFoundError(f"The path {tmpdir} does not exist")

        # Generating audio
        try:

            asyncio.run(generate_audio(text, voice,"+5%", filepath))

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

        except NoNetworkConnectionError:
            raise NoNetworkConnectionError
        except AudioError:
            raise AudioError
        except KeyboardInterrupt:
            raise KeyboardInterrupt
        except Exception as e:
            print(e)

def stt(events, audio_file_path = None, samplerate=16000, channels=1, max_duration=30):
    """Records audio and converts speech into text
    :param events: list of events
    :type events: list
    :param audio_file_path: path of audio file
    :param samplerate: sampling rate
    :type samplerate: int
    :param channels: number of channels
    :type channels: int
    :param max_duration: max duration of the audio in seconds
    :type max_duration: int
    :return:
    """

    try:
        groq_api_key = os.environ["GROQ_API_KEY"]
    except KeyError:
        raise NoAPIKeyError("You need to set the GROQ_API_KEY environment variable to be able to speak")

    client = groq.Groq(api_key=groq_api_key)
    # If audio_file_path is not provided
    if audio_file_path is None:

        try:
            block_size = int(samplerate * 0.1)
            silence_duration = float(os.getenv("SILENCE_DURATION", 1))
            if silence_duration <= 0:
                silence_duration = 0.5
            background_sound_volume = int(os.getenv("BACKGROUND_SOUND_VOLUME", 55))
        except ValueError:
            raise WrongEnvironmentSettingError("Some of the environment variables are invalid")

        blocks, speech_blocks = record_audio(samplerate=samplerate, channels=channels, dtype="int16",
                                             max_duration=max_duration, background_sound_volume=background_sound_volume,
                                             block_size=block_size, silence_duration=silence_duration, events=events)
        if speech_blocks > 2:
            # Saves audio to the file
            with tempfile.TemporaryDirectory() as tmpdir:
                filepath = os.path.join(tmpdir, "stt.wav")
                with wave.open (filepath, "wb") as f:
                    f.setnchannels(channels)
                    f.setsampwidth(2)
                    f.setframerate(samplerate)
                    if events[0].is_set or events[1].is_set():
                        f.writeframes(np.concatenate(blocks).tobytes())

                    transcription_text = generate_text(filepath, client)
                    return transcription_text
        else:
            return None
    else:
        filepath = audio_file_path
        transcription_text = generate_text(filepath, client)

        return transcription_text
    #else:
    #    return None

def wait_for_wakeup(samplerate, channels, events):
    try:
        block_size = int(samplerate * 0.1)
        silence_duration = float(os.getenv("SILENCE_DURATION", 1))
        if silence_duration <= 0:
            silence_duration = 0.5
        background_sound_volume = int(os.getenv("BACKGROUND_SOUND_VOLUME", 55))
    except ValueError:
        raise WrongEnvironmentSettingError("Some of the environment variables are invalid")
    blocks, speech_blocks = record_audio(samplerate=samplerate, channels=channels, dtype="int16",
                                         background_sound_volume=background_sound_volume, block_size=block_size,
                                         silence_duration=silence_duration, events=events)
    if speech_blocks > 2:
        # Saves audio to the file
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "stt.wav")
            with wave.open (filepath, "wb") as f:
                f.setnchannels(channels)
                f.setsampwidth(2)
                f.setframerate(samplerate)
                if not events[0].is_set() or events[1].is_set():
                    f.writeframes(np.concatenate(blocks).tobytes())

                result = model.predict_clip(filepath)

                wakeup_detect_count = 0
                wakeup_detect_count_reset = 0
                for r in result:
                    if r["hey jarvis"] > 0.2:
                        wakeup_detect_count += 1
                        wakeup_detect_count_reset = 0
                        if wakeup_detect_count >= 3:
                            events[0].set()
                            return stt(events=events, audio_file_path=filepath)
                    else:
                        wakeup_detect_count_reset += 1

                    if wakeup_detect_count_reset >= 3:
                        wakeup_detect_count = 0
    return False