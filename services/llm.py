"""The LLM that writes the receptionist's replies.

Uses LiveKit Inference (same gateway as speech-to-text): it forwards the
request to the model provider (OpenAI by default) and bills the LiveKit
project, using LIVEKIT_API_KEY / LIVEKIT_API_SECRET. Replies are streamed
back token by token.
"""

from livekit.agents import inference

from core.config import get_settings


def create_llm() -> inference.LLM:
    return inference.LLM(model=get_settings().llm_model)
