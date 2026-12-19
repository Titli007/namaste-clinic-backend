"""App settings, loaded once from backend/.env."""

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    # LiveKit project credentials (from cloud.livekit.io → Settings → API Keys)
    livekit_url: str = field(default_factory=lambda: os.getenv("LIVEKIT_URL", ""))
    livekit_api_key: str = field(default_factory=lambda: os.getenv("LIVEKIT_API_KEY", ""))
    livekit_api_secret: str = field(default_factory=lambda: os.getenv("LIVEKIT_API_SECRET", ""))

    # Frontend origins allowed to call the API
    cors_origins: tuple[str, ...] = ("http://localhost:3000", "http://127.0.0.1:3000")

    # Speech-to-text (via LiveKit Inference, billed to the LiveKit project)
    stt_model: str = field(default_factory=lambda: os.getenv("STT_MODEL", "deepgram/nova-3"))
    # "multi" auto-detects English / Hindi / mixed; use "en" or "hi" to force one
    stt_language: str = field(default_factory=lambda: os.getenv("STT_LANGUAGE", "multi"))

    # LLM that writes the receptionist's replies (via LiveKit Inference)
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "openai/gpt-4.1"))

    # Text-to-speech: the receptionist's voice (via LiveKit Inference)
    tts_model: str = field(default_factory=lambda: os.getenv("TTS_MODEL", "cartesia/sonic-3"))
    # Empty = the model's default voice; set a voice ID from the provider to change it
    tts_voice: str = field(default_factory=lambda: os.getenv("TTS_VOICE", ""))
    # "auto": Hindi voice for replies with Devanagari, English voice otherwise.
    # Or force one: "en" / "hi".
    tts_language: str = field(default_factory=lambda: os.getenv("TTS_LANGUAGE", "auto"))

    @property
    def livekit_configured(self) -> bool:
        return bool(self.livekit_url and self.livekit_api_key and self.livekit_api_secret)


@lru_cache
def get_settings() -> Settings:
    return Settings()
