from app.database.database import get_session
from app.database.models import Track, Genre, TrackGenre


class DiscogsMetadataProcessor:
    """Process Discogs release metadata into Resonance suggestions."""

    GENRE_ALIASES = {
        "hip-hop": "Hip Hop",
        "hip hop": "Hip Hop",
        "r&b": "R&B",
        "rhythm and blues": "R&B",
        "drum n bass": "Drum & Bass",
        "drum and bass": "Drum & Bass",
        "dnb": "Drum & Bass",
    }

    @classmethod
    def normalize_label(cls, label: str):
        """Normalize a genre or style label."""

        if not label or not isinstance(label, str):
            return None

        label = " ".join(label.strip().split())

        if not label:
            return None

        return cls.GENRE_ALIASES.get(
            label.casefold(),
            label,
        )

    @classmethod
    def process_release(cls, release: dict):
        """Extract useful metadata from a Discogs release."""

        genres = []
        styles = []

        for label in release.get("genres") or []:
            normalized = cls.normalize_label(label)

            if normalized:
                genres.append(normalized)

        for label in release.get("styles") or []:
            normalized = cls.normalize_label(label)

            if normalized:
                styles.append(normalized)

        return {
            "release_id": release.get("id"),
            "title": release.get("title"),
            "year": release.get("year"),
            "artists": [
                artist.get("name")
                for artist in release.get("artists", [])
                if artist.get("name")
            ],
            "genres": cls.unique_labels(genres),
            "styles": cls.unique_labels(styles),
            "track_titles": [
                track.get("title")
                for track in release.get("tracklist", [])
                if track.get("type_") == "track"
                and track.get("title")
            ],
        }

    @staticmethod
    def unique_labels(labels):
        """Remove duplicate labels without changing their order."""

        result = []
        seen = set()

        for label in labels:
            key = label.casefold()

            if key not in seen:
                seen.add(key)
                result.append(label)

        return result

    @staticmethod
    def normalize_track_title(title: str):
        """Normalize titles for basic track matching."""

        return "".join(
            character.casefold()
            for character in title
            if character.isalnum()
        )

    @classmethod
    def save_track_suggestions(cls, track_id: int, metadata: dict):
        """Save Discogs genre suggestions for a verified track."""

        session = get_session()

        try:
            track = session.get(Track, track_id)

            if track is None:
                raise ValueError(
                    f"Track with ID {track_id} was not found."
                )

            target_title = cls.normalize_track_title(track.title)

            release_tracks = [
                cls.normalize_track_title(title)
                for title in metadata.get("track_titles", [])
            ]

            if target_title not in release_tracks:
                raise ValueError(
                    "The track title was not found in this Discogs release. "
                    "No suggestions were saved."
                )

            labels = cls.unique_labels(
                metadata.get("genres", [])
                + metadata.get("styles", [])
            )

            created = 0
            existing = 0

            for label in labels:
                genre = session.query(Genre).filter_by(
                    name=label
                ).first()

                if genre is None:
                    genre = Genre(name=label)
                    session.add(genre)
                    session.flush()

                assignment = session.query(TrackGenre).filter_by(
                    track_id=track.id,
                    genre_id=genre.id,
                ).first()

                if assignment is not None:
                    existing += 1
                    continue

                assignment = TrackGenre(
                    track_id=track.id,
                    genre_id=genre.id,
                    confidence=None,
                    source="discogs",
                    status="pending",
                    is_primary=False,
                )

                session.add(assignment)
                created += 1

            session.commit()

            return {
                "track": track.title,
                "created": created,
                "existing": existing,
                "genres": labels,
            }

        except Exception:
            session.rollback()
            raise

        finally:
            session.close()
