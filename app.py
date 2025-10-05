import os
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
# from livekit.protocol import Room # Removed unused import
# from livekit.access_token import AccessToken, VideoGrant # Incorrect import based on docs
from livekit import api # Correct import based on docs

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("fastapi_server")

# Load environment variables from .env file
load_dotenv()

LIVEKIT_URL = os.environ.get("LIVEKIT_URL")
LIVEKIT_API_KEY = os.environ.get("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.environ.get("LIVEKIT_API_SECRET")

if not all([LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET]):
    raise EnvironmentError(
        "LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET must be set in the environment or a .env file."
    )

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins for development, restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TokenRequest(BaseModel):
    room_name: str
    identity: str

@app.post("/get-token")
async def get_token(request: TokenRequest):
    """
    Generates a LiveKit access token for a participant using livekit.api.
    The agent requires the 'agent' permission set to True.
    """
    logger.info(f"Received token request for room '{request.room_name}' and identity '{request.identity}'")
    try:
        # Create VideoGrants according to livekit.api structure
        # Agent permission might need specific handling if not part of standard grants
        # Assuming agent=True can be passed here for now.
        video_grant = api.VideoGrants(
            room=request.room_name,
            room_join=True,
            can_publish=True,
            can_subscribe=True,
            # agent=True # Let's add agent permissions directly to the token builder if needed
        )

        # Use api.AccessToken() which reads keys from env vars
        # Build the token using chainable methods from docs
        access_token = (api.AccessToken()
            .with_identity(request.identity)
            .with_name(request.identity) # Optional: Add a display name
            .with_grants(video_grant)
            .with_metadata('{"agent": true}') # Set agent permission via metadata
            )

        token = access_token.to_jwt()

        logger.info(f"Generated token for identity '{request.identity}'")
        return {"token": token, "livekit_url": LIVEKIT_URL}

    except Exception as e:
        logger.error(f"Error generating token: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Could not generate token: {e}")

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting FastAPI server with uvicorn")
    # Use reload=True for development to auto-reload on code changes
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
