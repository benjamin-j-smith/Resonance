import time

import httpx

from app.config import (
    DISCOGS_BASE_URL,
    DISCOGS_USER_AGENT,
    DISCOGS_TOKEN,
    HTTP_TIMEOUT,
)


class DiscogsService:
    """Retrieve music metadata from Discogs."""

    MAX_RETRIES = 3
    REQUEST_INTERVAL = 1.05

    def __init__(self):
        if not DISCOGS_TOKEN:
            raise RuntimeError(
                "Discogs API token is missing. "
                "Set the DISCOGS_TOKEN environment variable."
            )

        self.client = httpx.Client(
            base_url=DISCOGS_BASE_URL,
            headers={
                "User-Agent": DISCOGS_USER_AGENT,
                "Authorization": f"Discogs token={DISCOGS_TOKEN}",
                "Accept": "application/json",
            },
            timeout=HTTP_TIMEOUT,
        )

        self.last_request_time = 0.0

    def _wait_for_rate_limit(self):
        """Keep requests within Discogs rate limits."""

        elapsed = time.monotonic() - self.last_request_time
        remaining = self.REQUEST_INTERVAL - elapsed

        if remaining > 0:
            time.sleep(remaining)

    def _request(self, endpoint: str, params=None):
        """Perform an API request with retry handling."""

        for attempt in range(self.MAX_RETRIES + 1):
            self._wait_for_rate_limit()

            try:
                response = self.client.get(
                    endpoint,
                    params=params,
                )

                self.last_request_time = time.monotonic()

                if response.status_code in (429, 500, 502, 503, 504):
                    if attempt == self.MAX_RETRIES:
                        response.raise_for_status()

                    retry_after = response.headers.get("Retry-After")

                    try:
                        delay = float(retry_after)
                    except (TypeError, ValueError):
                        delay = 2 ** attempt

                    time.sleep(min(delay, 60))
                    continue

                response.raise_for_status()
                return response.json()

            except httpx.TimeoutException:
                if attempt == self.MAX_RETRIES:
                    raise RuntimeError(
                        "Discogs request timed out after several attempts."
                    )

                time.sleep(2 ** attempt)

        raise RuntimeError("Discogs request failed.")

    def search_artists(self, artist_name: str, per_page: int = 5):
        """Search Discogs for artists."""

        return self._request(
            "database/search",
            params={
                "type": "artist",
                "q": artist_name,
                "per_page": min(per_page, 10),
                "page": 1,
            },
        )

    def search_releases(
        self,
        artist_name: str,
        track_name: str = None,
        per_page: int = 5,
    ):
        """Search for releases matching an artist and track."""

        query = artist_name

        if track_name:
            query = f"{artist_name} {track_name}"

        return self._request(
            "database/search",
            params={
                "type": "release",
                "artist": artist_name,
                "track": track_name,
                "q": query,
                "per_page": min(per_page, 10),
                "page": 1,
            },
        )

    def get_release(self, release_id: int):
        """Retrieve detailed information about a release."""

        return self._request(
            f"releases/{release_id}"
        )

    def close(self):
        """Close the HTTP client."""

        self.client.close()