"""Voice agent entry point.

Run:  python run_agent.py dev
(The "dev mode is deprecated" warning is harmless; "start" works too but prints JSON logs.)

LiveKit sends this worker into every new call room. It receives the patient's
live audio and prints it as text (see voice_agent/listener.py).
"""

from livekit.agents import WorkerOptions, cli

import core.config  # noqa: F401  (loads .env before the worker starts)
from voice_agent.entrypoint import entrypoint

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
