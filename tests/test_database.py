
from app.database.database import initialize_database, get_session
from app.database.models import Track, Artist, Genre, TrackGenre


def test_database():
    initialize_database()

    with get_session() as session:
        # Create a sample artist.
        artist = Artist(
            spotify_id="sample_artist_001",
            name="Example Artist",
        )

        # Create a sample track.
        track = Track(
            spotify_id="sample_track_001",
            title="Midnight Drive",
            album_name="After Hours",
            duration_ms=210000,
        )

        # Connect the artist to the track.
        track.artists.append(artist)

        # Create a sample genre.
        genre = Genre(name="Synthwave")

        # Connect the track to its genre.
        classification = TrackGenre(
            genre=genre,
            confidence=0.95,
            source="manual",
            status="approved",
            is_primary=True,
        )

        track.genres.append(classification)

        # Save everything.
        session.add(track)
        session.commit()

        print("Sample track saved successfully!")

        # Retrieve the track.
        saved_track = session.query(Track).filter_by(
            spotify_id="sample_track_001"
        ).first()

        print(f"Track: {saved_track.title}")
        print(f"Artist: {saved_track.artists[0].name}")
        print(f"Genre: {saved_track.genres[0].genre.name}")
        print(
            f"Classification confidence: "
            f"{saved_track.genres[0].confidence}"
        )


if __name__ == "__main__":
    test_database()
