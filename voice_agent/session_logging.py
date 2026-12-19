"""Prints what happens in a call so you can follow the pipeline in the terminal."""

from livekit.agents import AgentSession
from livekit.agents.llm import ChatMessage
from livekit.agents.metrics import EOUMetrics, LLMMetrics
from livekit.agents.voice.events import (
    AgentStateChangedEvent,
    ConversationItemAddedEvent,
    MetricsCollectedEvent,
    UserInputTranscribedEvent,
)

from core.log import get_logger

logger = get_logger("voice_agent")


def attach_session_logging(session: AgentSession) -> None:
    @session.on("user_input_transcribed")
    def _on_transcribed(event: UserInputTranscribedEvent) -> None:
        # Pieces of speech as they are recognised (not yet sent to the LLM)
        if event.is_final:
            logger.info("STT  final piece  : %s   (language=%s)", event.transcript, event.language)

    @session.on("conversation_item_added")
    def _on_item(event: ConversationItemAddedEvent) -> None:
        item = event.item
        if not isinstance(item, ChatMessage):
            return
        if item.role == "user":
            # The whole turn, sent to the LLM as one message
            logger.info("─" * 60)
            logger.info("TO LLM (patient)  : %s", item.text_content)
        elif item.role == "assistant":
            logger.info("FROM LLM (reply)  : %s", item.text_content)
            logger.info("─" * 60)

    @session.on("agent_state_changed")
    def _on_state(event: AgentStateChangedEvent) -> None:
        logger.info("agent state       : %s -> %s", event.old_state, event.new_state)

    @session.on("metrics_collected")
    def _on_metrics(event: MetricsCollectedEvent) -> None:
        metrics = event.metrics
        if isinstance(metrics, EOUMetrics):
            logger.info(
                "latency           : turn end detected %.2fs after patient stopped",
                metrics.end_of_utterance_delay,
            )
        elif isinstance(metrics, LLMMetrics):
            logger.info(
                "latency           : LLM first word %.2fs, full reply %.2fs",
                metrics.ttft,
                metrics.duration,
            )
