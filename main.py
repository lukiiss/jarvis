import os
import sys

import sounddevice
import vlc

from dotenv import load_dotenv
from google import genai
from audio import tts, stt
from errors import NoAPIKeyError, WrongEnvironmentSettingError, NoNetworkConnectionError, NoPlayerError, AudioError

#Loading env file
load_dotenv()

#Declaring constant parameters
AI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite","gemini-3.8-flash","gemini-4-hydrogen"]
ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "Boss")
INSTRUCTIONS = os.getenv("INSTRUCTIONS")
EXIT_MESSAGE = os.getenv("EXIT_MESSAGE", "Goodbye!")
AI_ERROR_RESPONSE = os.getenv("AI_ERROR_RESPONSE", "I've got some troubles with creating a response, try to ask me later.")
SPEECH_ERROR_RESPONSE = os.getenv("SPEECH_ERROR_RESPONSE", "I've got some troubles with speak mode. Switching to text mode")
NO_NETWORK_CONNECTION_ERROR = os.getenv('NETWORK_ERROR_RESPONSE', "I wasn't able to connect to the network. Try again later.")
VLC_INSTANCE = vlc.Instance()
VLC_PLAYER = VLC_INSTANCE.media_player_new()

try:
    GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
except KeyError:
    raise NoAPIKeyError("GEMINI_API_KEY not set")

#Connection with API
CLIENT = genai.Client(api_key=GEMINI_API_KEY)

speak_mode = True
interaction_id = None
error_count = 0
output = ""

print("="*20)
print("Jarvis text model")
print("="*20)

while True:
    try:
        if speak_mode:
            try:
                input_text = stt()
            except (NoAPIKeyError, sounddevice.PortAudioError, WrongEnvironmentSettingError) as e:
                speak_mode = False
                print(f"{ASSISTANT_NAME}: {e}")
                continue
            except NoNetworkConnectionError:
                print(f"{ASSISTANT_NAME}: {NO_NETWORK_CONNECTION_ERROR}")
                continue

            if input_text: print(input_text)

            if input_text is None or input_text == "":
                 input_text = ""
            else:
                input_text = input_text.strip()
        else:
            input_text = input("Input text: ").strip()

        if input_text == "":
            continue
        elif input_text.lower().strip("., ") in ["exit","quit","wyjdź","koniec","papa"]:
            print(f"{ASSISTANT_NAME}: {EXIT_MESSAGE}")
            try: tts(EXIT_MESSAGE, VLC_INSTANCE, VLC_PLAYER)
            except Exception: pass
            sys.exit(0)
        elif input_text.lower().strip(",. ") in ["jarvis enable speak mode", "jarvis włącz tryb mowy"]:
            speak_mode = True
            continue
        elif input_text.lower().strip(",. ") in ["jarvis disable speak mode", "jarvis wyłącz tryb mowy"]:
            speak_mode = False
            continue

        #Tries to send question to API, in case the message can't be sent in one model it tries another one
        for model in AI_MODELS:
            try:
                interaction = CLIENT.interactions.create(
                    model=model,
                    input=input_text,
                    previous_interaction_id=interaction_id,
                    system_instruction=INSTRUCTIONS
                )
                output = interaction.output_text
                interaction_id = interaction.id
                break
            except genai.APIError as e:
                print(f"{ASSISTANT_NAME}: {e}")
                continue
            except Exception as e:
                if model == AI_MODELS[-1]:
                    if input_text.lower() == "get_exception_from_api":
                        print(f"{ASSISTANT_NAME}: {e}")
                    else:
                        print(f"{ASSISTANT_NAME}: {AI_ERROR_RESPONSE}")

                        speak_info = tts(AI_ERROR_RESPONSE, VLC_INSTANCE, VLC_PLAYER)
                        if speak_info is not None:
                            print(f"{ASSISTANT_NAME}: {speak_info}")

                    continue

        if output != "":
            print(f"{ASSISTANT_NAME}: {output}")
            tts(output, VLC_INSTANCE, VLC_PLAYER)
            output = ""

    except NoNetworkConnectionError:
        print(f"{ASSISTANT_NAME}: {NO_NETWORK_CONNECTION_ERROR}")
        continue
    except (NoPlayerError, AudioError):
        print(f"{ASSISTANT_NAME}: {SPEECH_ERROR_RESPONSE}")
    except KeyboardInterrupt:
        sys.exit(0)
    except Exception as e:
        print(f"{ASSISTANT_NAME}: {e}")
        if speak_mode:
            try: tts(str(e), VLC_INSTANCE, VLC_PLAYER)
            except Exception: pass
        error_count += 1
        if error_count >= 5:
            print(f"{ASSISTANT_NAME}: {EXIT_MESSAGE}")
            if speak_mode:
                try: tts(f"{ASSISTANT_NAME}: {EXIT_MESSAGE}", VLC_INSTANCE, VLC_PLAYER)
                except Exception: pass
            break
        continue