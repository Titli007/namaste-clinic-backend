"""The receptionist agent: its instructions, tools, and voice-language switching."""

from collections.abc import AsyncIterable, AsyncIterator

from livekit import rtc
from livekit.agents import Agent, ModelSettings

from core.log import get_logger
from services.text_to_speech import auto_language_enabled, language_for
from voice_agent.prompts import build_instructions
from voice_agent.tools import RECEPTIONIST_TOOLS

logger = get_logger("voice_agent")
LANGUAGE_PEEK_CHARS = 40  # how much of the reply to read before choosing the voice language


class Receptionist(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=build_instructions(), tools=RECEPTIONIST_TOOLS)

    async def tts_node(
        self, text: AsyncIterable[str], model_settings: ModelSettings
    ) -> AsyncIterator[rtc.AudioFrame]:
        """Speak each reply in its own language: Hindi voice for Devanagari, else English."""
        if not auto_language_enabled() or self.session.tts is None:
            async for frame in Agent.default.tts_node(self, text, model_settings):
                yield frame
            return

        # Read the first words of the reply (the LLM streams it) to choose the language
        chunks = aiter(text)
        head: list[str] = []
        async for chunk in chunks:
            head.append(chunk)
            if len("".join(head)) >= LANGUAGE_PEEK_CHARS:
                break

        language = language_for("".join(head))
        self.session.tts.update_options(language=language)
        logger.info("voice language    : %s", language)

        async def whole_reply() -> AsyncIterator[str]:
            for chunk in head:
                yield chunk
            async for chunk in chunks:
                yield chunk

        async for frame in Agent.default.tts_node(self, whole_reply(), model_settings):
            yield frame
