
import time

import httpx

from app.config import (
    MUSICBRAINZ_BASE_URL,
    MUSICBRAINZ_USER_AGENT,
    HTTP_TIMEOUT,
)


class MusicBrainzService:
    """Retrieve music metadata from MusicBrainz."""

    MAX_RETRIES = 3
    RETRY_DELAY = 2.0

    def __init__(self):
        self.client = httpx.Client(
            base_url=MUSICBRAINZ_BASE_URL,
            headers={
                "User-Agent": MUSICBRAINZ_USER_AGENT,
                "Accept": "application/json",
            },
            timeout=HTTP_TIMEOUT,
        )

        self.last_request_time = 0.0

    def _wait_for_rate_limit(self):
        """Ensure at least one second between requests."""

        elapsed = time.monotonic() - self.last_request_time
        remaining = 1.0 - elapsed

        if remaining > 0:
            time.sleep(remaining)

    def _get(self, endpoint: str, params: dict):
        """Send a request with rate limiting and retry handling."""

        for attempt in range(self.MAX_RETRIES + 1):
            self._wait_for_rate_limit()

            try:
                response = self.client.get(
                    endpoint,
                    params=params,
                )

                self.last_request_time = time.monotonic()

                if response.status_code == 503:
                    if attempt == self.MAX_RETRIES:
                        raise RuntimeError(
                            "MusicBrainz is currently unavailable. "
                            "Please try again later."
                        )

                    retry_after = response.headers.get("Retry-After")

                    try:
                        delay = float(retry_after)
                    except (TypeError, ValueError):
                        delay = self.RETRY_DELAY * (2 ** attempt)

                    time.sleep(min(delay, 30))
                    continue

                response.raise_for_status()
                return response.json()

            except httpx.TimeoutException:
                if attempt == self.MAX_RETRIES:
                    raise RuntimeError(
                        "MusicBrainz request timed out after several attempts."
                    )

                time.sleep(self.RETRY_DELAY * (2 ** attempt))

            except httpx.HTTPStatusError:
                raise

        raise RuntimeError("MusicBrainz request failed.")

    def search_artist(self, artist_name: str):
        """Search MusicBrainz for an artist."""

        return self._get(
            "artist/",
            params={
                "query": artist_name,
                "fmt": "json",
                "limit": 5,
            },
        )

    def close(self):
        self.client.close()