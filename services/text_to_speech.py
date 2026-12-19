"""Text-to-speech: turns the LLM's reply into the receptionist's voice.

Uses LiveKit Inference (same gateway as STT and the LLM), so it is billed to
the LiveKit project and needs no separate provider account. Audio is streamed:
speaking starts as soon as the first words of the reply are ready.

Language: with TTS_LANGUAGE=auto (default) the voice language is chosen per
reply: Hindi when the reply contains Devanagari, English otherwise.
"""

import re

from livekit.agents import inference

from core.config import get_settings

DEVANAGARI = re.compile(r"[\u0900-\u097F]")


def auto_language_enabled() -> bool:
    return get_settings().tts_language == "auto"


def language_for(text: str) -> str:
    """'hi' if the text contains Hindi (Devanagari) characters, else 'en'."""
    return "hi" if DEVANAGARI.search(text) else "en"


def create_tts() -> inference.TTS:
    settings = get_settings()
    language = "en" if auto_language_enabled() else settings.tts_language
    options = {"model": settings.tts_model, "language": language}
    if settings.tts_voice:
        options["voice"] = settings.tts_voice
    return inference.TTS(**options)
