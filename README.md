
# Resonance

**A cross-platform desktop application for organizing, exploring, and classifying Spotify music libraries.**

Resonance is a personal music library management project built with Python and PySide6. It provides tools for importing Spotify playlists, exploring music collections, organizing tracks by genre, and managing metadata from external music databases.

The goal is to make large music libraries easier to understand, organize, and turn into meaningful playlists.

## Features

### Spotify Integration
- Connect to a Spotify account through OAuth 2.0 with PKCE.
- Securely store refresh tokens using the operating system's credential manager.
- Automatically restore saved Spotify sessions.
- Import playlists and their associated tracks.
- Preserve playlist membership and track ordering.
- Support multiple playlist placements for individual tracks.

### Music Library
- Browse imported tracks in a centralized library.
- Store track, artist, album, and playlist information locally.
- Use SQLite for persistent local storage.

### Genre Explorer
- Browse genres through a hierarchical structure.
- Explore parent and child genre relationships.
- View tracks assigned to individual genres.
- See direct and family-wide track counts.

### Classification Review
- Review genre classification assignments.
- Manage the classification workflow.
- Support manual review of metadata-derived genre assignments.

### Playlist Studio
- Browse imported Spotify playlists.
- View tracks within individual playlists.
- Search and explore playlist contents.

### Metadata Services
- Discogs integration for music release and genre metadata.
- MusicBrainz integration is under development and currently disabled while its API experiences service interruptions.
- Manual classification remains part of the planned metadata workflow.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| PySide6 | Desktop graphical interface |
| SQLite | Local database |
| SQLAlchemy | Database ORM |
| HTTPX | HTTP and API communication |
| Pydantic | Data validation |
| Spotify Web API | Playlist and music library integration |
| Discogs API | Music metadata enrichment |
| Keyring | Secure credential storage |
| python-dotenv | Local environment configuration |
| Pytest | Automated testing |

## Application Structure

```text
Resonance/
├── app/
│   ├── core/
│   ├── database/
│   │   ├── database.py
│   │   └── models.py
│   ├── services/
│   │   ├── discogs.py
│   │   ├── discogs_processor.py
│   │   ├── musicbrainz.py
│   │   ├── spotify.py
│   │   └── spotify_importer.py
│   ├── ui/
│   │   ├── classification_review.py
│   │   ├── genre_explorer.py
│   │   ├── library.py
│   │   ├── main_window.py
│   │   └── playlist_studio.py
│   ├── config.py
│   └── main.py
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

### Requirements

- Python 3.11 or newer
- Git
- A Spotify account
- A Spotify Developer application

### 1. Clone the repository

```bash
git clone https://github.com/benjamin-j-smith/Resonance.git
cd Resonance
```

### 2. Create a virtual environment

Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and add your API credentials.

Windows:

```powershell
Copy-Item .env.example .env
```

Linux:

```bash
cp .env.example .env
```

### 5. Configure Spotify

Create an application through the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).

Add the following redirect URI to your Spotify application:

```text
http://127.0.0.1:8888/callback
```

The application currently requests these permissions:

- `playlist-read-private`
- `playlist-read-collaborative`
- `user-library-read`

Add your Spotify Client ID to the `.env` file.

### 6. Configure Discogs (optional)

Create a personal access token through [Discogs](https://www.discogs.com/settings/developers) and add it to `.env`.

### 7. Launch Resonance

```bash
python -m app.main
```

The application initializes its local database automatically.

## Data and Privacy

- Music library data is stored locally in a SQLite database.
- The database is created under the user's home directory in `.resonance/`.
- Spotify refresh tokens are stored through the operating system's credential manager using Python Keyring.
- API credentials are loaded from a local `.env` file.
- Local credentials and databases are excluded from version control.

## Supported Platforms

- Windows
- Linux

The application is designed as a native desktop experience rather than a hosted web application.

## Project Roadmap

- [x] Desktop application foundation
- [x] Local SQLite database
- [x] Spotify OAuth integration
- [x] Spotify playlist importing
- [x] Persistent Spotify authentication
- [x] Music library interface
- [x] Hierarchical Genre Explorer
- [x] Classification Review interface
- [x] Playlist Studio
- [x] Discogs API integration
- [ ] Complete automated metadata enrichment workflow
- [ ] Improve genre and subgenre classification
- [ ] MusicBrainz API integration when service stability permits
- [ ] Spotify playlist creation and editing
- [ ] Album artwork and additional UI refinements
- [ ] Expanded automated test coverage

## License

No license has been selected yet. All rights are reserved unless otherwise specified.