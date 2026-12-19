"""Creates LiveKit access tokens so a patient's browser can join a call room."""

from livekit import api

from core.config import get_settings


class LiveKitNotConfiguredError(RuntimeError):
    """Raised when LIVEKIT_URL / LIVEKIT_API_KEY / LIVEKIT_API_SECRET are missing."""


def create_access_token(room: str, identity: str) -> str:
    """Return a signed token that lets `identity` join `room`, speak and listen."""
    settings = get_settings()
    if not settings.livekit_configured:
        raise LiveKitNotConfiguredError(
            "Missing LIVEKIT_URL, LIVEKIT_API_KEY, or LIVEKIT_API_SECRET in backend/.env"
        )

    token = (
        api.AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
        .with_identity(identity)
        .with_name(identity)
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room,
                can_publish=True,
                can_subscribe=True,
            )
        )
    )
    return token.to_jwt()
