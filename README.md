\# DUHUZE

\## AI-Powered Agricultural Services Connection Platform



Duhuze is a proposed AI-powered agricultural services platform designed to connect farmers with relevant agricultural service providers.



The project aims to help farmers access agricultural services through ordinary mobile phones, including feature phones, using voice-based interaction in Kinyarwanda.



\### Main Features



\- AI-powered farmer conversation

\- Kinyarwanda voice interaction

\- Agricultural service identification

\- Location-based provider matching

\- Agricultural weather information

\- Soil information

\- Provider recommendations with reasons for selection



\### Pilot Location



Gatsibo District, Rwanda.



\### Technology Stack



\- Python

\- FastAPI

\- SQLite

\- Google Gemini API

\- Faster Whisper

\- DeepKIN for Kinyarwanda text-to-speech



\### Project Setup



1\. Clone this repository.

2\. Create and activate a Python virtual environment.

3\. Install the dependencies:



&#x20;  `pip install -r requirements.txt`



4\. Create a `.env` file in the project root.

5\. Add the required environment variables:



&#x20;  - `GEMINI\_API\_KEY`

&#x20;  - `DUHUZE\_ASR\_BACKEND`

&#x20;  - `DUHUZE\_ASR\_MODEL`

&#x20;  - `DUHUZE\_TTS\_CHECKPOINT`

&#x20;  - `DUHUZE\_MODE`

&#x20;  - `DUHUZE\_SPEAKER\_ID`



6\. Ensure the required AI models, model checkpoints, and DeepKIN dependencies are installed separately.



\### Run the Application



From the project root, run:



`uvicorn app.main:app --reload`



Open the local application at:



`http://127.0.0.1:8000`



API documentation:



`http://127.0.0.1:8000/docs`



\### Important Notes



\- Never commit `.env` files, API keys, local databases, audio recordings, or model weights.

\- DeepKIN and other excluded third-party model files are not included in this repository.

\- This repository contains a development prototype. Some features require external API access and separately installed AI models.



\### Project Status



Development prototype.
