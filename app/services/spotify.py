import base64
import hashlib
import secrets
import threading
import time
import webbrowser

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlencode, urlparse, parse_qs
from urllib.parse import urlparse

import httpx

from app.config import (
    SPOTIFY_CLIENT_ID,
    SPOTIFY_REDIRECT_URI,
    SPOTIFY_SCOPES,
    HTTP_TIMEOUT,
)


class SpotifyService:
    """Handle Spotify authentication and Web API requests."""

    AUTH_URL = "https://accounts.spotify.com/authorize"
    TOKEN_URL = "https://accounts.spotify.com/api/token"
    API_BASE_URL = "https://api.spotify.com/v1"

    def __init__(self):
        if not SPOTIFY_CLIENT_ID:
            raise RuntimeError("Spotify Client ID is missing.")

        self.client = httpx.Client(timeout=HTTP_TIMEOUT)

        self.access_token = None
        self.refresh_token = None
        self.token_expires_at = 0

        self.code_verifier = None
        self.state = None

    def create_pkce_pair(self):
        """Generate PKCE verifier and challenge."""

        self.code_verifier = secrets.token_urlsafe(64)

        digest = hashlib.sha256(
            self.code_verifier.encode("ascii")
        ).digest()

        challenge = base64.urlsafe_b64encode(
            digest
        ).decode("ascii").rstrip("=")

        return challenge

    def create_authorization_url(self):
        """Create the Spotify authorization URL."""

        challenge = self.create_pkce_pair()
        self.state = secrets.token_urlsafe(32)

        params = {
            "client_id": SPOTIFY_CLIENT_ID,
            "response_type": "code",
            "redirect_uri": SPOTIFY_REDIRECT_URI,
            "scope": " ".join(SPOTIFY_SCOPES),
            "state": self.state,
            "code_challenge_method": "S256",
            "code_challenge": challenge,
        }

        return f"{self.AUTH_URL}?{urlencode(params)}"

    def exchange_code(self, code):
        """Exchange an authorization code for tokens."""

        response = self.client.post(
            self.TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": SPOTIFY_REDIRECT_URI,
                "client_id": SPOTIFY_CLIENT_ID,
                "code_verifier": self.code_verifier,
            },
        )

        response.raise_for_status()

        return self._store_tokens(response.json())

    def _store_tokens(self, data):
        """Store token information in memory."""

        self.access_token = data["access_token"]

        if data.get("refresh_token"):
            self.refresh_token = data["refresh_token"]

        self.token_expires_at = (
            time.time() + data["expires_in"]
        )

        return True

    def refresh_access_token(self):
        """Refresh an expired access token."""

        if not self.refresh_token:
            raise RuntimeError(
                "No Spotify refresh token is available."
            )

        response = self.client.post(
            self.TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": self.refresh_token,
                "client_id": SPOTIFY_CLIENT_ID,
            },
        )

        response.raise_for_status()

        return self._store_tokens(response.json())

    def ensure_token(self):
        """Ensure a valid access token is available."""

        if not self.access_token:
            raise RuntimeError(
                "Spotify authentication is required."
            )

        if time.time() >= self.token_expires_at - 60:
            self.refresh_access_token()

    def api_request(self, endpoint, params=None):
        """Make an authenticated Spotify API request."""

        self.ensure_token()

        response = self.client.get(
            f"{self.API_BASE_URL}/{endpoint.lstrip('/')}",
            headers={
                "Authorization": f"Bearer {self.access_token}"
            },
            params=params,
        )

        if response.status_code == 401:
            self.refresh_access_token()

            response = self.client.get(
                f"{self.API_BASE_URL}/{endpoint.lstrip('/')}",
                headers={
                    "Authorization": f"Bearer {self.access_token}"
                },
                params=params,
            )

        response.raise_for_status()

        return response.json()

    def authenticate(self, timeout=180):
        """Open Spotify login and receive the authorization callback."""

        redirect = urlparse(SPOTIFY_REDIRECT_URI)

        if redirect.hostname != "127.0.0.1":
            raise RuntimeError("Spotify redirect must use 127.0.0.1.")

        callback_received = threading.Event()
        callback_data = {}

        service = self

        

        class CallbackHandler(BaseHTTPRequestHandler):

            def do_GET(self):
                request = urlparse(self.path)

                if request.path != redirect.path:
                    self.send_error(404)
                    return

                params = parse_qs(request.query)

                callback_data["code"] = params.get("code", [None])[0]
                callback_data["state"] = params.get("state", [None])[0]
                callback_data["error"] = params.get("error", [None])[0]

                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()

                if callback_data["code"]:
                    message = (
                        "<h2>Spotify connected</h2>"
                        "<p>You can return to Resonance.</p>"
                    )
                else:
                    message = (
                        "<h2>Spotify authorization unsuccessful</h2>"
                        "<p>You can close this window.</p>"
                    )

                self.wfile.write(
                    f"<html><body>{message}</body></html>".encode()
                )

                callback_received.set()

            def log_message(self, format, *args):
                pass

        server = HTTPServer(
            (redirect.hostname, redirect.port),
            CallbackHandler,
        )
        server.timeout = 1

        try:
            authorization_url = self.create_authorization_url()

            server_thread = threading.Thread(
                target=lambda: self._serve_callback(
                    server,
                    callback_received,
                    timeout,
                ),
                daemon=True,
            )
            server_thread.start()

            webbrowser.open(authorization_url)

            if not callback_received.wait(timeout):
                raise TimeoutError(
                    "Spotify login timed out. Please try again."
                )

            if callback_data.get("state") != self.state:
                raise RuntimeError(
                    "Spotify authorization state did not match."
                )

            if callback_data.get("error"):
                raise RuntimeError(
                    f"Spotify authorization failed: "
                    f"{callback_data['error']}"
                )

            code = callback_data.get("code")

            if not code:
                raise RuntimeError(
                    "Spotify did not return an authorization code."
                )

            self.exchange_code(code)

            return self.get_current_user()

        finally:
            server.server_close()

    @staticmethod
    def _serve_callback(server, callback_received, timeout):
        """Listen for Spotify's local authorization callback."""

        deadline = time.monotonic() + timeout

        while (
            not callback_received.is_set()
            and time.monotonic() < deadline
        ):
            server.handle_request()


    def get_playlists(self):
        """Retrieve all playlists belonging to the current user."""

        playlists = []
        offset = 0
        limit = 50

        while True:
            response = self.api_request(
                "me/playlists",
                params={
                    "limit": limit,
                    "offset": offset,
                },
            )

            items = response.get("items", [])
            playlists.extend(items)

            if not response.get("next"):
                break

            offset += limit

        return playlists

    def get_playlist_items(self, playlist_id):
        """Retrieve every item in a Spotify playlist."""

        items = []
        offset = 0
        limit = 100

        while True:
            response = self.api_request(
                f"playlists/{playlist_id}/items",
                params={
                    "limit": limit,
                    "offset": offset,
                },
            )

            page_items = response.get("items", [])
            items.extend(page_items)

            if not response.get("next"):
                break

            offset += limit

        return items


    def get_current_user(self):
        """Retrieve the authenticated Spotify user."""

        return self.api_request("me")

    def close(self):
        """Close the HTTP client."""

        self.client.close()
