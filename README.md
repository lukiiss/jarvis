# Jarvis – Live Personal AI Assistant

A live personal AI assistant inspired by Tony Stark's Jarvis, built to run on a DIY pair of smart glasses powered by a Raspberry Pi. Jarvis is designed to listen, see what you see, and respond by voice to help with everyday life as well as hands-on, non-computer projects—suggesting ideas and checking whether you are doing things correctly.

## Key Features

- **On-demand voice conversation:** Triggered by a button or wake word (such as "Hey Jarvis") to save battery and API costs, flowing from microphone to speech-to-text (STT), an LLM, and text-to-speech (TTS) played through an earpiece or speaker.
- **On-demand and live vision:** Starts with single-frame analysis on command (e.g., asking what Jarvis sees) and evolves into live video (e.g., via Gemini Live).
- **5-second rolling video buffer:** Continuously keeps roughly the last 5 seconds of video in memory so Jarvis also sees what happened right before you spoke.
- **Privacy by default:** Faces are blurred locally before any frame is sent to the cloud, with a special trigger phrase to reveal all faces or a specific person, and camera data is sent only after activation.

## Demo

> *Coming soon: short demo clip or screenshots of the text chat, voice loop, and smart glasses prototype.*

## Tech Stack & Hardware

- **Software:** Python on Raspberry Pi (and desktop PC during early prototyping), cloud LLM APIs (starting with free-tier Groq or Gemini, later Gemini Live for live vision, with potential to swap in a local model later), and local processing for wake-word detection, face blurring (OpenCV or MediaPipe), and the 5-second video buffer.
- **Hardware:** Raspberry Pi (Zero 2 W or Pi 5) carried in a pocket or backpack, paired with a small camera, microphone, and speaker on smart glasses (plus an optional small display in the future), custom enclosures and mounts 3D-printed at home, starting wired and upgrading to wireless later.

## Tech Choices

- **Groq-whisper - High free usage limits and good transcription in different languages**
- **Edge-TTS - Temporary choice, mostly because it's free and ready to use. Probably gonna be changed to paid TTS in the next stages**

## Setup & Usage

1. Clone the repository:
   ```bash
   git clone [https://github.com/YOUR_USERNAME/jarvis.git](https://github.com/lukiiss/Jarvis-DIY.git)
   cd jarvis
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux / macOS:
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment variables:
   - Copy `.env.example` to `.env` and add your API key(s). `.env` is ignored by Git and stays local.

5. Run the script:
   ```bash
   python main.py
   ```

## Privacy & Security

- Jarvis runs on demand (button or wake word) rather than streaming everything continuously.
- Faces are blurred locally by default before images are sent to the cloud, unless revealed via a special phrase.
- API keys are stored locally in `.env` and are never committed to GitHub.

## Roadmap

- [x] **Stage 1:** Text version – Python script sending a message to an API and printing the response
- [x] **Stage 2:** Voice version – microphone, speech recognition, and speech synthesis (target: by the end of December 2026)
- [ ] **Stage 3:** Wake word ("Hey Jarvis") / button activation and on-demand standby flow
- [ ] **Stage 4:** Camera – analyzing single frames on command
- [ ] **Stage 5:** local face blurring and other security camera features
- [ ] **Stage 6:** Porting to Raspberry Pi (Zero 2 W or Pi 5)
- [ ] **Stage 7:** DIY smart glasses – wired version with 3D-printed mounts
- [ ] **Stage 8:** Wireless upgrade
