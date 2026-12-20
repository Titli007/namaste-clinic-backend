# Namaste Clinic: backend

The API and the AI voice agent for Namaste Clinic, a voice receptionist for a multi-doctor clinic.

**Demo video:** https://drive.google.com/file/d/1caD5fhoc_DalF9dnuG0sf9zcIWd24b7p/view?usp=sharing

Frontend (patient call page and staff dashboard): https://github.com/Titli007/namaste-clinic-frontend

## How a call works

1. **LiveKit** carries the patient's audio between the browser and the agent in real time (WebRTC).
2. **Silero VAD** detects speech, and **LiveKit's end-of-turn model** decides when the patient has finished their sentence.
3. **Deepgram Nova-3** turns speech into text live, in multilingual mode.
4. **GPT-4.1** decides the reply and uses tools that read and write the clinic database.
5. **Cartesia Sonic-3** speaks the reply, switching between an English and a Hindi voice for each reply.

All the models run through LiveKit Inference, so the LiveKit API key is the only credential needed.

## Business rules

- **Availability:** free slots come from each doctor's weekly schedule, minus leave days and booked slots. Double-booking is impossible.
- **Finding a time:** the receptionist narrows it down step by step (day, then part of day, then at most 3 times).
- **Confirmation:** it reads back the name, doctor, date and time, and acts only after the patient says yes.
- **Ownership:** a patient can only cancel or reschedule appointments that match their own phone number.
- **Records:** each appointment has a status (booked, cancelled, completed, no-show) and a source (voice or dashboard). Follow-ups are linked to the original visit.
- **Safety:** no medical advice. Emergencies are directed to 112.

## Project layout

| Path | Contents |
|---|---|
| `main.py` | FastAPI app |
| `api/` | Health check and the `/token` endpoint for LiveKit room tokens |
| `dashboard/` | Database models, seed data, business logic, `/dashboard/*` routes |
| `services/` | Setup for speech-to-text, the LLM, turn detection, text-to-speech and LiveKit tokens |
| `voice_agent/` | Agent entry point, receptionist, prompts, booking tools, logging |
| `run_agent.py` | Starts the voice agent worker |

## Tech

Python, FastAPI, SQLModel and SQLite, LiveKit Agents.

## Run locally

Create `.env` with your LiveKit Cloud project details:

```
LIVEKIT_URL=wss://<your-project>.livekit.cloud
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
```

Then, in two terminals:

```bash
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt

uvicorn main:app --reload        # API on http://localhost:8000
python run_agent.py dev          # voice agent
```

The SQLite database is created and filled with sample doctors in `data/clinic.db` on first run.
