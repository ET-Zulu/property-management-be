import os
import logging
from dotenv import load_dotenv
from authlib.integrations.starlette_client import OAuth

logger = logging.getLogger(__name__)

oauth = OAuth()

# Validate environment variables
load_dotenv()

google_client_id = os.getenv("GOOGLE_CLIENT_ID")
google_secret = os.getenv("GOOGLE_SECRET")

if not google_client_id or not google_secret:
    logger.warning("GOOGLE_CLIENT_ID or GOOGLE_SECRET not configured. OAuth will not work.")

oauth.register(
    name="google",
    client_id=google_client_id,
    client_secret=google_secret,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
    authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
    access_token_url="https://oauth2.googleapis.com/token",
)
