"""The receptionist agent: its instructions and the tools it can use."""

from livekit.agents import Agent

from voice_agent.prompts import build_instructions
from voice_agent.tools import RECEPTIONIST_TOOLS


class Receptionist(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=build_instructions(), tools=RECEPTIONIST_TOOLS)
