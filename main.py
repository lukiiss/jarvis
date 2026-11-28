import os
import sys

from dotenv import load_dotenv
from google import genai

#Loading env file
load_dotenv()

#Declaring constant parameters
AI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite","gemini-3.8-flash","gemini-4-hydrogen"]
ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "Boss")
INSTRUCTIONS = os.getenv("INSTRUCTIONS")
EXIT_MESSAGE = os.getenv("EXIT_MESSAGE", "Goodbye!")
AI_ERROR_RESPONSE = os.getenv("AI_ERROR_RESPONSE", "I've got some troubles with creating a response, try to ask me later.")
try:
    API_KEY = os.environ["GEMINI_API_KEY"]
except KeyError:
    raise ValueError("GEMINI_API_KEY not set")
#Connection with API
CLIENT = genai.Client(api_key=API_KEY)

interaction_id = None
output = ""

print("="*20)
print("Jarvis text model")
print("="*20)

while True:
    try:
        input_text = input("Input text: ").strip()
        if input_text.lower() in ["exit","quit","wyjdź","koniec"]:
            print(f"{ASSISTANT_NAME}: {EXIT_MESSAGE}")
            sys.exit(0)
        elif input_text == "":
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
            except Exception as e:
                if model == AI_MODELS[-1]:
                    if input_text.lower() == "get_exception_from_api":
                        print(f"{ASSISTANT_NAME}: {e}")
                    else:
                        print(f"{ASSISTANT_NAME}: {AI_ERROR_RESPONSE}")
        if output != "":
            print(f"{ASSISTANT_NAME}: {output}")
            output = ""
    except KeyboardInterrupt:
        print(f"{ASSISTANT_NAME}: {EXIT_MESSAGE}")
        sys.exit(0)
    except Exception as e:
        print(f"{ASSISTANT_NAME}: {e}")
        sys.exit(1)