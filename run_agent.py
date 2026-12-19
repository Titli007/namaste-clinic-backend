"""Voice agent entry point.

Run:  python run_agent.py dev
(The "dev mode is deprecated" warning is harmless; "start" works too but prints JSON logs.)

LiveKit sends this worker into every new call room. It listens to the patient
(speech-to-text), waits until they finish their turn, sends the whole turn to
the LLM, and speaks the reply back with TTS (see voice_agent/entrypoint.py).
"""

from livekit.agents import WorkerOptions, cli

import core.config  # noqa: F401  (loads .env before the worker starts)
from dashboard.database import init_db
from voice_agent.entrypoint import entrypoint

if __name__ == "__main__":
    init_db()  # the agent's tools read and write the clinic database
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
