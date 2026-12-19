from fastapi import APIRouter, HTTPException

from core.config import get_settings
from core.log import get_logger
from services.livekit_token import LiveKitNotConfiguredError, create_access_token

router = APIRouter(tags=["livekit"])
logger = get_logger("api.token")


@router.get("/token")
def get_livekit_token(room: str = "clinic-room", username: str = "patient") -> dict[str, str]:
    """Give the frontend what it needs to join a voice call room."""
    logger.info("Token requested -> room='%s', username='%s'", room, username)

    try:
        jwt_token = create_access_token(room=room, identity=username)
    except LiveKitNotConfiguredError as error:
        logger.error("%s", error)
        raise HTTPException(status_code=500, detail=str(error)) from error

    return {
        "token": jwt_token,
        "url": get_settings().livekit_url,
        "room": room,
        "username": username,
    }
