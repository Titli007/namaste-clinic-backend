"""Text-to-speech: turns the LLM's reply into the receptionist's voice.

Uses LiveKit Inference (same gateway as STT and the LLM), so it is billed to
the LiveKit project and needs no separate provider account. Audio is streamed:
speaking starts as soon as the first words of the reply are ready.
"""

from livekit.agents import inference

from core.config import get_settings


def create_tts() -> inference.TTS:
    settings = get_settings()
    options = {"model": settings.tts_model, "language": settings.tts_language}
    if settings.tts_voice:
        options["voice"] = settings.tts_voice
    return inference.TTS(**options)
