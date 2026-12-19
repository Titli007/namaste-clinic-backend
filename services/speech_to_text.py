"""Speech-to-text model used by the voice agent.

Uses LiveKit Inference: a LiveKit Cloud gateway that forwards audio to the
provider (Deepgram by default) and bills the LiveKit project. It logs in with
LIVEKIT_API_KEY / LIVEKIT_API_SECRET, so no separate provider key is needed.
"""

from livekit.agents import inference

from core.config import get_settings


def create_stt() -> inference.STT:
    settings = get_settings()
    return inference.STT(model=settings.stt_model, language=settings.stt_language)
