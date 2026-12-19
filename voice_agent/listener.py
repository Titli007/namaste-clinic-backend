"""Streams the patient's live audio into speech-to-text and prints what they say."""

import asyncio
import contextlib

from livekit import rtc
from livekit.agents.stt import SpeechEventType

from core.config import get_settings
from core.log import get_logger
from services.speech_to_text import create_stt
from voice_agent.transcript import publish_transcript

logger = get_logger("voice_agent.listener")


async def listen(room: rtc.Room, track: rtc.Track, who: str) -> None:
    settings = get_settings()
    stt = create_stt()
    stt_stream = stt.stream()
    audio_stream = rtc.AudioStream(track)

    async def push_audio() -> None:
        # Each 10 ms audio chunk goes straight to the STT model (streaming)
        async for event in audio_stream:
            stt_stream.push_frame(event.frame)
        stt_stream.end_input()

    push_task = asyncio.create_task(push_audio())
    segment_number = 1
    logger.info("Listening to %s (STT: %s, language=%s)", who, settings.stt_model, settings.stt_language)

    try:
        async for event in stt_stream:
            segment_id = f"{track.sid}-{segment_number}"

            if event.type == SpeechEventType.INTERIM_TRANSCRIPT and event.alternatives:
                text = event.alternatives[0].text
                if text:
                    logger.info("[%s] ...  %s", who, text)
                    await publish_transcript(room, track, segment_id, text, final=False)

            elif event.type == SpeechEventType.FINAL_TRANSCRIPT and event.alternatives:
                best = event.alternatives[0]
                if best.text:
                    logger.info(
                        "[%s] FINAL: %s   (language=%s, confidence=%.2f)",
                        who,
                        best.text,
                        best.language,
                        best.confidence,
                    )
                    await publish_transcript(room, track, segment_id, best.text, final=True)
                    segment_number += 1
    finally:
        await audio_stream.aclose()
        with contextlib.suppress(Exception):
            await push_task
        await stt_stream.aclose()
        await stt.aclose()
        logger.info("Stopped listening to %s", who)
