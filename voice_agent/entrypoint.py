"""What the agent does when LiveKit sends it into a new call."""

import asyncio

from livekit import rtc
from livekit.agents import AutoSubscribe, JobContext

from core.log import get_logger
from voice_agent.listener import listen

logger = get_logger("voice_agent")


async def entrypoint(ctx: JobContext) -> None:
    logger.info("New call -> joining room '%s'", ctx.room.name)

    @ctx.room.on("track_subscribed")
    def on_track_subscribed(
        track: rtc.Track,
        publication: rtc.RemoteTrackPublication,
        participant: rtc.RemoteParticipant,
    ) -> None:
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            asyncio.create_task(listen(ctx.room, track, participant.identity))

    @ctx.room.on("participant_disconnected")
    def on_participant_disconnected(participant: rtc.RemoteParticipant) -> None:
        logger.info("%s left the call", participant.identity)

    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)

    # Tell the frontend we're listening, so its screen shows "Listening… go ahead"
    await ctx.room.local_participant.set_attributes({"lk.agent.state": "listening"})
    logger.info("Joined. Waiting for the patient to speak ...")
