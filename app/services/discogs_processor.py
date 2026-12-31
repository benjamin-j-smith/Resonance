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
        if not label or not isinstance(label, str):
            return None

        label = " ".join(label.strip().split())

        if not label:
            return None

        return cls.GENRE_ALIASES.get(label.casefold(), label)

    @classmethod
    def unique_labels(cls, labels):
        result = []
        seen = set()

        for label in labels:
            if not label:
                continue

            key = label.casefold()

            if key not in seen:
                seen.add(key)
                result.append(label)

        return result

    @classmethod
    def process_release(cls, release: dict):
        genres = [
            cls.normalize_label(label)
            for label in release.get("genres") or []
        ]

        styles = [
            cls.normalize_label(label)
            for label in release.get("styles") or []
        ]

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
    def normalize_track_title(title: str):
        return "".join(
            character.casefold()
            for character in title
            if character.isalnum()
        )

    @classmethod
    def get_or_create_genre(cls, session, name, parent=None):
        """Find or create a genre without changing existing hierarchy."""

        genre = session.query(Genre).filter_by(name=name).first()

        if genre is None:
            genre = Genre(
                name=name,
                parent=parent,
            )
            session.add(genre)
            session.flush()

        return genre

    @classmethod
    def save_track_suggestions(cls, track_id: int, metadata: dict):
        """Save verified Discogs genres and styles as pending suggestions."""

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

            created = 0
            existing = 0
            suggestions = []

            for genre_name in cls.unique_labels(
                metadata.get("genres", [])
            ):
                parent = cls.get_or_create_genre(
                    session,
                    genre_name,
                )

                if parent.parent_id is not None:
                    # Existing subgenres are preserved as they are.
                    pass

                suggestions.append(parent)

                for style_name in cls.unique_labels(
                    metadata.get("styles", [])
                ):
                    child = cls.get_or_create_genre(
                        session,
                        style_name,
                        parent=parent,
                    )

                    # Do not attach an existing genre to a new parent.
                    if child.parent_id is not None and child.parent_id != parent.id:
                        continue

                    suggestions.append(child)

            # Remove duplicate genre IDs across multiple parent categories.
            unique_suggestions = {
                genre.id: genre
                for genre in suggestions
            }

            for genre in unique_suggestions.values():
                assignment = session.query(TrackGenre).filter_by(
                    track_id=track.id,
                    genre_id=genre.id,
                ).first()

                if assignment is not None:
                    existing += 1
                    continue

                session.add(
                    TrackGenre(
                        track_id=track.id,
                        genre_id=genre.id,
                        confidence=None,
                        source="discogs",
                        status="pending",
                        is_primary=False,
                    )
                )

                created += 1

            session.commit()

            return {
                "track": track.title,
                "created": created,
                "existing": existing,
                "genres": [
                    genre.name
                    for genre in unique_suggestions.values()
                ],
            }

        except Exception:
            session.rollback()
            raise

        finally:
            session.close()