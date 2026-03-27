import logging
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config.settings import (
    YOUTUBE_CLIENT_SECRET_FILE,
    YOUTUBE_TOKEN_FILE,
    YOUTUBE_SCOPES,
)

logger = logging.getLogger(__name__)


class YouTubeAuth:

    def get_authenticated_service(self):
        credentials = self._load_or_create_credentials()
        service = build("youtube", "v3", credentials=credentials)
        logger.info("YouTube API service built successfully")
        return service

    def _load_or_create_credentials(self):
        credentials = None

        # Try loading saved token
        if YOUTUBE_TOKEN_FILE.exists():
            try:
                credentials = Credentials.from_authorized_user_file(
                    str(YOUTUBE_TOKEN_FILE), YOUTUBE_SCOPES
                )
                logger.info("Loaded saved YouTube credentials")
            except Exception as exc:
                logger.warning(
                    "Could not load saved credentials: %s", exc
                )
                credentials = None

        # Refresh if expired
        if credentials and credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
                self._save_credentials(credentials)
                logger.info("YouTube credentials refreshed")
                return credentials
            except Exception as exc:
                logger.warning("Could not refresh credentials: %s", exc)
                credentials = None

        # Need new credentials
        if not credentials or not credentials.valid:
            credentials = self._run_auth_flow()
            self._save_credentials(credentials)

        return credentials

    def _run_auth_flow(self):
        secret_path = Path(YOUTUBE_CLIENT_SECRET_FILE)

        if not secret_path.exists():
            raise FileNotFoundError(
                f"YouTube client secret file not found: {secret_path}\n\n"
                f"To set this up:\n"
                f"  1. Go to https://console.cloud.google.com\n"
                f"  2. Enable 'YouTube Data API v3'\n"
                f"  3. Create OAuth 2.0 credentials (Desktop app)\n"
                f"  4. Download the JSON file\n"
                f"  5. Save it as '{YOUTUBE_CLIENT_SECRET_FILE}' in project root\n"
            )

        logger.info("Starting YouTube OAuth flow (browser will open)...")
        print("\n" + "=" * 60)
        print("  YOUTUBE AUTHENTICATION")
        print("  A browser window will open.")
        print("  Sign in with your YouTube channel account.")
        print("  This is a one-time setup.")
        print("=" * 60 + "\n")

        flow = InstalledAppFlow.from_client_secrets_file(
            str(secret_path), YOUTUBE_SCOPES
        )
        credentials = flow.run_local_server(
            port=8090,
            prompt="consent",
            authorization_prompt_message="Opening browser for YouTube auth...",
            success_message="Authentication complete! You can close this tab.",
        )

        logger.info("YouTube authentication successful")
        return credentials

    def _save_credentials(self, credentials):
        with open(YOUTUBE_TOKEN_FILE, "w") as f:
            f.write(credentials.to_json())
        logger.info("YouTube credentials saved | path=%s", YOUTUBE_TOKEN_FILE)

    def verify_channel(self, service):
        try:
            request = service.channels().list(
                part="snippet,statistics",
                mine=True,
            )
            response = request.execute()

            if not response.get("items"):
                logger.error("No YouTube channel found for this account")
                raise RuntimeError(
                    "No YouTube channel found. "
                    "Make sure the Google account has a YouTube channel."
                )

            channel = response["items"][0]
            channel_id = channel["id"]
            channel_title = channel["snippet"]["title"]
            sub_count = channel["statistics"].get("subscriberCount", "0")

            logger.info(
                "YouTube channel verified | name='%s' | id=%s | subscribers=%s",
                channel_title, channel_id, sub_count,
            )

            return {
                "channel_id": channel_id,
                "channel_title": channel_title,
                "subscriber_count": sub_count,
            }

        except Exception as exc:
            logger.error("Channel verification failed: %s", exc)
            raise