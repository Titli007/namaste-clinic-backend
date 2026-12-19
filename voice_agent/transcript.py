"""Sends transcript text to the browser's Conversation panel."""

from livekit import rtc

TRANSCRIPTION_TOPIC = "lk.transcription"


async def publish_transcript(
    room: rtc.Room,
    track: rtc.Track,
    segment_id: str,
    text: str,
    final: bool,
) -> None:
    """Publish text in the same format LiveKit agents use, so the frontend shows it."""
    await room.local_participant.send_text(
        text,
        topic=TRANSCRIPTION_TOPIC,
        attributes={
            "lk.segment_id": segment_id,
            "lk.transcription_final": "true" if final else "false",
            # Tells the frontend whose speech this is (the patient's mic track)
            "lk.transcribed_track_id": track.sid,
        },
    )
