import os
from dotenv import load_dotenv

load_dotenv(override=True)

APP_NAME = "Resonance"
APP_VERSION = "0.1.0"

# MusicBrainz configuration
MUSICBRAINZ_BASE_URL = "https://musicbrainz.org/ws/2/"

MUSICBRAINZ_USER_AGENT = (
    f"{APP_NAME}/{APP_VERSION} "
    "(https://github.com/benjamin-j-smith/Resonance)"
)

# Discogs configuration
DISCOGS_BASE_URL = "https://api.discogs.com/"

DISCOGS_USER_AGENT = (
    f"{APP_NAME}/{APP_VERSION} "
    "(https://github.com/benjamin-j-smith/Resonance)"
)

DISCOGS_TOKEN = os.getenv("DISCOGS_TOKEN", "")

# Spotify configuration
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "")

SPOTIFY_REDIRECT_URI = "http://127.0.0.1:8888/callback"

SPOTIFY_SCOPES = [
    "playlist-read-private",
    "playlist-read-collaborative",
    "user-library-read",
]

# HTTP configuration
HTTP_TIMEOUT = 15.0