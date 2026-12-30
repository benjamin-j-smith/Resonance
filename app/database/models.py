
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)
from sqlalchemy import Table, Column


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


# Connects tracks with their artists.
track_artists = Table(
    "track_artists",
    Base.metadata,
    Column("track_id", ForeignKey("tracks.id"), primary_key=True),
    Column("artist_id", ForeignKey("artists.id"), primary_key=True),
)


# Connects tracks with their Spotify playlists.
playlist_tracks = Table(
    "playlist_tracks",
    Base.metadata,
    Column(
        "playlist_id",
        ForeignKey("playlists.id"),
        primary_key=True,
    ),
    Column(
        "position",
        Integer,
        primary_key=True,
    ),
    Column(
        "track_id",
        ForeignKey("tracks.id"),
        nullable=False,
    ),
    Column("added_at", DateTime(timezone=True)),
)


class Track(Base):
    __tablename__ = "tracks"

    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    album_name: Mapped[str | None] = mapped_column(String(300))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    explicit: Mapped[bool] = mapped_column(Boolean, default=False)
    added_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    artists: Mapped[list["Artist"]] = relationship(
        secondary=track_artists,
        back_populates="tracks",
    )

    genres: Mapped[list["TrackGenre"]] = relationship(
        back_populates="track",
        cascade="all, delete-orphan",
    )

    playlists: Mapped[list["Playlist"]] = relationship(
        secondary=playlist_tracks,
        back_populates="tracks",
    )


class Artist(Base):
    __tablename__ = "artists"

    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[str | None] = mapped_column(
        String(100), unique=True
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False)

    tracks: Mapped[list["Track"]] = relationship(
        secondary=track_artists,
        back_populates="artists",
    )


class Genre(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        String(150), unique=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text)

    # Allows genres to have subgenres.
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("genres.id")
    )

    parent: Mapped["Genre | None"] = relationship(
        back_populates="subgenres",
        remote_side="Genre.id",
    )

    subgenres: Mapped[list["Genre"]] = relationship(
        back_populates="parent",
    )

    track_links: Mapped[list["TrackGenre"]] = relationship(
        back_populates="genre",
        cascade="all, delete-orphan",
    )


class TrackGenre(Base):
    __tablename__ = "track_genres"

    __table_args__ = (
        UniqueConstraint("track_id", "genre_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    track_id: Mapped[int] = mapped_column(
        ForeignKey("tracks.id"), nullable=False
    )
    genre_id: Mapped[int] = mapped_column(
        ForeignKey("genres.id"), nullable=False
    )

    confidence: Mapped[float | None] = mapped_column(Float)
    source: Mapped[str] = mapped_column(
        String(50), default="manual"
    )
    status: Mapped[str] = mapped_column(
        String(30), default="pending"
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    track: Mapped["Track"] = relationship(
        back_populates="genres"
    )
    genre: Mapped["Genre"] = relationship(
        back_populates="track_links"
    )

class Playlist(Base):
    __tablename__ = "playlists"

    id: Mapped[int] = mapped_column(primary_key=True)

    spotify_id: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(300), nullable=False
    )

    description: Mapped[str | None] = mapped_column(Text)

    owner_id: Mapped[str | None] = mapped_column(String(100))
    owner_name: Mapped[str | None] = mapped_column(String(300))

    image_url: Mapped[str | None] = mapped_column(Text)

    track_count: Mapped[int] = mapped_column(
        Integer, default=0
    )

    is_public: Mapped[bool | None] = mapped_column(Boolean)
    is_collaborative: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    snapshot_id: Mapped[str | None] = mapped_column(String(200))

    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    tracks: Mapped[list["Track"]] = relationship(
        secondary=playlist_tracks,
        back_populates="playlists",
    )
