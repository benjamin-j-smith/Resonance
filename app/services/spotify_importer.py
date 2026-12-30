from datetime import datetime

from sqlalchemy import delete, select

from app.database.database import get_session
from app.database.models import (
    Artist,
    Playlist,
    Track,
    playlist_tracks,
)


class SpotifyImporter:
    """Imports Spotify playlists and tracks into the Resonance database."""

    def __init__(self, spotify_service):
        self.spotify = spotify_service

    @staticmethod
    def parse_datetime(value):
        """Convert a Spotify timestamp into a Python datetime."""
        if not value:
            return None

        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            return None

    def import_playlists(self, playlists):
        """Import a collection of Spotify playlists."""

        session = get_session()

        stats = {
            "playlists": 0,
            "tracks": 0,
            "artists": 0,
            "memberships": 0,
            "skipped": 0,
        }

        try:
            for playlist_data in playlists:
                spotify_playlist_id = playlist_data.get("id")

                if not spotify_playlist_id:
                    continue

                # Find or create the playlist.
                playlist = session.scalar(
                    select(Playlist).where(
                        Playlist.spotify_id == spotify_playlist_id
                    )
                )

                if playlist is None:
                    playlist = Playlist(
                        spotify_id=spotify_playlist_id,
                        name=playlist_data.get("name") or "Untitled Playlist",
                    )
                    session.add(playlist)

                # Update playlist metadata.
                owner = playlist_data.get("owner") or {}
                images = playlist_data.get("images") or []

                playlist.name = (
                    playlist_data.get("name") or "Untitled Playlist"
                )
                playlist.description = playlist_data.get("description")
                playlist.owner_id = owner.get("id")
                playlist.owner_name = owner.get("display_name")
                playlist.image_url = (
                    images[0].get("url") if images else None
                )
                playlist.is_public = playlist_data.get("public")
                playlist.is_collaborative = bool(
                    playlist_data.get("collaborative", False)
                )
                playlist.snapshot_id = playlist_data.get("snapshot_id")

                playlist_items = self.spotify.get_playlist_items(
                    spotify_playlist_id
                )

                # Flush so a newly created playlist has a database ID.
                session.flush()

                # Replace this playlist's old memberships.
                session.execute(
                    delete(playlist_tracks).where(
                        playlist_tracks.c.playlist_id == playlist.id
                    )
                )

                artist_cache = {}
                track_cache = {}

                for position, entry in enumerate(playlist_items):
                    item = entry.get("item")

                    # Skip unavailable entries, episodes, and local files.
                    if (
                        not item
                        or entry.get("is_local")
                        or item.get("type") != "track"
                        or not item.get("id")
                    ):
                        stats["skipped"] += 1
                        continue

                    spotify_track_id = item["id"]

                    # Find or create the unique track.
                    track = track_cache.get(spotify_track_id)

                    if track is None:
                        track = session.scalar(
                            select(Track).where(
                                Track.spotify_id == spotify_track_id
                            )
                        )

                        if track is None:
                            track = Track(
                                spotify_id=spotify_track_id,
                                title=item.get("name") or "Unknown Track",
                            )
                            session.add(track)
                            stats["tracks"] += 1

                        track_cache[spotify_track_id] = track

                    # Refresh track metadata.
                    album = item.get("album") or {}

                    track.title = item.get("name") or "Unknown Track"
                    track.album_name = album.get("name")
                    track.duration_ms = item.get("duration_ms")
                    track.explicit = bool(item.get("explicit", False))

                    # Associate artists without creating duplicates.
                    for artist_data in item.get("artists") or []:
                        spotify_artist_id = artist_data.get("id")

                        if not spotify_artist_id:
                            continue

                        artist = artist_cache.get(spotify_artist_id)

                        if artist is None:
                            artist = session.scalar(
                                select(Artist).where(
                                    Artist.spotify_id == spotify_artist_id
                                )
                            )

                            if artist is None:
                                artist = Artist(
                                    spotify_id=spotify_artist_id,
                                    name=artist_data.get("name")
                                    or "Unknown Artist",
                                )
                                session.add(artist)
                                stats["artists"] += 1

                            artist_cache[spotify_artist_id] = artist

                        if artist not in track.artists:
                            track.artists.append(artist)

                    # Ensure the track has a database ID.
                    session.flush()

                    # Preserve its original playlist position and added date.
                    session.execute(
                        playlist_tracks.insert().values(
                            playlist_id=playlist.id,
                            position=position,
                            track_id=track.id,
                            added_at=self.parse_datetime(
                                entry.get("added_at")
                            ),
                        )
                    )

                    stats["memberships"] += 1

                # Update the number of imported entries.
                playlist.track_count = stats["memberships"]
                playlist.last_synced_at = datetime.now().astimezone()

                stats["playlists"] += 1

                # Commit each playlist so progress is retained.
                session.commit()

                print(
                    f"Imported: {playlist.name} "
                    f"({len(playlist_items)} entries)"
                )

            return stats

        except Exception:
            session.rollback()
            raise

        finally:
            session.close()
