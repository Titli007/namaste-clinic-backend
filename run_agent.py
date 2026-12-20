"""Voice agent entry point.

Run:  python run_agent.py dev
(The "dev mode is deprecated" warning is harmless; "start" works too but prints JSON logs.)

LiveKit sends this worker into every new call room. It listens to the patient
(speech-to-text), waits until they finish their turn, sends the whole turn to
the LLM, and speaks the reply back with TTS (see voice_agent/entrypoint.py).
"""

import os

# Performance settings (set before LiveKit loads). Override in .env if needed.
# - INFO logs: DEBUG logging + stall sampling adds overhead to every audio frame
os.environ.setdefault("LIVEKIT_LOG_LEVEL", "info")
# - Don't preload the ~450 MB local fallback turn-detector model; we use the
#   cloud turn detector (local_fallback=False in services/turn_detection.py)
os.environ.setdefault("LIVEKIT_AGENTS_PRELOAD_LOCAL_INFERENCE", "0")

from livekit.agents import JobExecutorType, WorkerOptions, cli  # noqa: E402

import core.config  # noqa: E402,F401  (loads .env before the worker starts)
from dashboard.database import init_db  # noqa: E402
from voice_agent.entrypoint import entrypoint  # noqa: E402

if __name__ == "__main__":
    init_db()  # the agent's tools read and write the clinic database
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            # Run each call in its own process (Windows defaults to a thread), so
            # speech detection and audio for the call don't compete with the
            # worker's connection to LiveKit for the same Python thread
            job_executor_type=JobExecutorType.PROCESS,
            num_idle_processes=1,  # one process kept warm, so calls start fast
            # Loading the models in a new process can take 10+ s on a busy
            # machine; the default 10 s limit kills it and retries
            initialize_process_timeout=60.0,
        )
    )
#https://titli007.github.io