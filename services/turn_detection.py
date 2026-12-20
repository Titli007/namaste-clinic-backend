"""Deciding when the patient has finished speaking.

Two pieces work together:
- VAD (voice activity detection): the Silero model, run locally on this
  machine. It tells, every few milliseconds, whether someone is talking.
- Turn detector: LiveKit's end-of-turn model (via LiveKit Inference). It reads
  the transcript so far and judges whether the sentence sounds finished, so a
  short pause in the middle of a sentence doesn't trigger a reply.
"""

from livekit.agents import inference


def create_vad() -> inference.VAD:
    return inference.VAD()


def create_turn_detector() -> inference.TurnDetector:
    # Cloud model only: the local fallback loads a ~450 MB model into the call
    # process and slows the machine; without it, turns end on the silence timer
    # if the cloud detector is ever unreachable.
    return inference.TurnDetector(local_fallback=False)
