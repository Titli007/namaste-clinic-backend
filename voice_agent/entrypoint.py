"""What the agent does when LiveKit sends it into a new call."""

from livekit.agents import AgentSession, JobContext

from core.log import get_logger
from services.llm import create_llm
from services.speech_to_text import create_stt
from services.text_to_speech import create_tts
from services.turn_detection import create_turn_detector, create_vad
from voice_agent.prompts import GREETING_INSTRUCTIONS
from voice_agent.receptionist import Receptionist
from voice_agent.session_logging import attach_session_logging

logger = get_logger("voice_agent")


async def entrypoint(ctx: JobContext) -> None:
    logger.info("New call -> joining room '%s'", ctx.room.name)
    await ctx.connect()

    # The full voice pipeline:
    # VAD + STT + turn detection -> LLM -> TTS (spoken back to the patient)
    session = AgentSession(
        vad=create_vad(),
        stt=create_stt(),
        llm=create_llm(),
        tts=create_tts(),
        turn_handling={"turn_detection": create_turn_detector()},
    )
    attach_session_logging(session)

    await session.start(agent=Receptionist(), room=ctx.room)

    # Say hello first, like a receptionist picking up the phone
    session.generate_reply(instructions=GREETING_INSTRUCTIONS)
