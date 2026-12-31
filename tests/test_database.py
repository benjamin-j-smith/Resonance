from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.models import Base, Artist, Track, Genre, TrackGenre


def test_database():
    """Test database relationships using an isolated temporary database."""

    engine = create_engine("sqlite:///:memory:")

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    Base.metadata.create_all(bind=engine)

    try:
        with TestingSession() as session:
            artist = Artist(
                spotify_id="sample_artist_001",
                name="Example Artist",
            )

            track = Track(
                spotify_id="sample_track_001",
                title="Midnight Drive",
                album_name="After Hours",
                duration_ms=210000,
            )

            genre = Genre(name="Synthwave")

            track.artists.append(artist)

            classification = TrackGenre(
                genre=genre,
                confidence=0.95,
                source="manual",
                status="approved",
                is_primary=True,
            )

            track.genres.append(classification)

            session.add(track)
            session.commit()

            saved_track = session.query(Track).filter_by(
                spotify_id="sample_track_001"
            ).one()

            assert saved_track.title == "Midnight Drive"
            assert saved_track.artists[0].name == "Example Artist"
            assert saved_track.genres[0].genre.name == "Synthwave"
            assert saved_track.genres[0].status == "approved"

    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()