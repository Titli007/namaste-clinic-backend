"""The receptionist agent: its instructions and behaviour."""

from livekit.agents import Agent

from voice_agent.prompts import RECEPTIONIST_INSTRUCTIONS


class Receptionist(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=RECEPTIONIST_INSTRUCTIONS)
