from sqlalchemy import func

from app.database.database import get_session
from app.database.models import Track, Genre, TrackGenre

from app.ui.library import LibraryPage
from app.ui.genre_explorer import GenreExplorerPage
from app.ui.classification_review import ClassificationReviewPage
from app.ui.playlist_studio import PlaylistStudioPage

from PySide6.QtCore import Qt, QThread, Signal

from app.services.spotify import SpotifyService
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QStackedWidget,
)

class SpotifyAuthWorker(QThread):
    """Handle Spotify authentication without freezing the UI."""

    connected = Signal(str)
    failed = Signal(str)
    not_connected = Signal()

    def __init__(self, restore_only=False):
        super().__init__()
        self.restore_only = restore_only

    def run(self):
        service = None

        try:
            service = SpotifyService()

            if self.restore_only:
                if not service.refresh_token:
                    self.not_connected.emit()
                    return

                service.refresh_access_token()
                user = service.get_current_user()

            else:
                user = service.authenticate()

            self.connected.emit(
                user.get("display_name", "Spotify user")
            )

        except Exception as error:
            self.failed.emit(str(error))

        finally:
            if service:
                service.close()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Resonance")
        self.resize(1200, 760)
        self.setMinimumSize(1000, 650)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #111318;
            }

            QWidget {
                color: #F1F3F5;
                font-family: "Inter", "Segoe UI", sans-serif;
                font-size: 14px;
            }

            QLabel#brand {
                font-size: 24px;
                font-weight: 700;
                color: #FFFFFF;
            }

            QLabel#subtitle {
                color: #858B98;
                font-size: 12px;
            }

            QLabel#page_title {
                font-size: 28px;
                font-weight: 700;
                color: #FFFFFF;
            }

            QLabel#muted {
                color: #858B98;
            }

            QFrame#sidebar {
                background-color: #191C23;
                border-right: 1px solid #292D36;
            }

            QPushButton#nav_button {
                background-color: transparent;
                color: #A5AAB5;
                text-align: left;
                border: none;
                border-radius: 8px;
                padding: 12px 14px;
                font-size: 14px;
            }

            QPushButton#nav_button:hover {
                background-color: #252A34;
                color: #FFFFFF;
            }

            QPushButton#nav_button:checked {
                background-color: #233D32;
                color: #58D68D;
                font-weight: 600;
            }

            QFrame#stat_card {
                background-color: #1B1F27;
                border: 1px solid #2A2F39;
                border-radius: 12px;
            }

            QLabel#stat_value {
                font-size: 28px;
                font-weight: 700;
                color: #FFFFFF;
            }

            QFrame#content_card {
                background-color: #1B1F27;
                border: 1px solid #2A2F39;
                border-radius: 12px;
            }
        """)

        self.setup_ui()
        
        self.spotify_worker = None

        self.check_spotify_connection()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.create_sidebar(main_layout)
        self.create_content(main_layout)

    def create_sidebar(self, parent_layout):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 28, 18, 20)
        sidebar_layout.setSpacing(10)

        brand = QLabel("♫ Resonance")
        brand.setObjectName("brand")

        subtitle = QLabel("YOUR MUSIC, ORGANIZED")
        subtitle.setObjectName("subtitle")

        sidebar_layout.addWidget(brand)
        sidebar_layout.addWidget(subtitle)
        sidebar_layout.addSpacing(30)

        self.navigation = QStackedWidget()
        self.navigation.setObjectName("navigation")

        self.nav_buttons = []

        pages = [
            ("▦   Dashboard", self.create_dashboard),
            ("♫   My Library", LibraryPage),
            ("◈   Genre Explorer", GenreExplorerPage),
            ("☷   Classification Review", ClassificationReviewPage),
            ("▤   Playlist Studio", PlaylistStudioPage),
        ]

        for index, (label, page_creator) in enumerate(pages):
            button = QPushButton(label)
            button.setObjectName("nav_button")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)

            button.clicked.connect(
                lambda checked=False, i=index: self.change_page(i)
            )

            sidebar_layout.addWidget(button)
            self.nav_buttons.append(button)

            page = page_creator()
            self.navigation.addWidget(page)

        sidebar_layout.addStretch()

        footer = QLabel("RESONANCE  •  EARLY DEVELOPMENT")
        footer.setObjectName("subtitle")
        footer.setWordWrap(True)

        sidebar_layout.addWidget(footer)

        parent_layout.addWidget(sidebar)

        self.nav_buttons[0].setChecked(True)

    def create_content(self, parent_layout):
        content_container = QWidget()

        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(36, 32, 36, 28)

        self.navigation.setParent(content_container)
        content_layout.addWidget(self.navigation)

        parent_layout.addWidget(content_container, 1)

    def change_page(self, index):
        self.navigation.setCurrentIndex(index)

        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)

        if index == 0:
            self.refresh_dashboard_stats()

        elif index == 3:
            self.navigation.widget(3).load_queue()

        elif index == 4:
            self.navigation.widget(4).load_playlists()


    def create_dashboard(self):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(24)

        title = QLabel("Dashboard")
        title.setObjectName("page_title")

        description = QLabel(
            "An overview of your music library and classification progress."
        )
        description.setObjectName("muted")

        layout.addWidget(title)
        layout.addWidget(description)

        # Dashboard statistics
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)

        self.stat_values = {}

        stats = [
            ("tracks", "TOTAL TRACKS", "0"),
            ("genres", "GENRES FOUND", "0"),
            ("classified", "CLASSIFIED", "0%"),
            ("review", "NEEDS REVIEW", "0"),
        ]

        for key, label, value in stats:
            card = self.create_stat_card(label, value, key)
            stats_layout.addWidget(card)

        layout.addLayout(stats_layout)

        # Library overview card
        activity_card = QFrame()
        activity_card.setObjectName("content_card")

        activity_layout = QVBoxLayout(activity_card)
        activity_layout.setContentsMargins(24, 24, 24, 24)
        activity_layout.setSpacing(12)

        activity_title = QLabel("Your Music Library")
        activity_title.setStyleSheet(
            "font-size: 18px; font-weight: 600; color: #FFFFFF;"
        )

        activity_description = QLabel(
            "Your Spotify playlists have been imported into Resonance. "
            "Explore your collection in My Library, browse your genre "
            "hierarchy in Genre Explorer, and manage your playlists in "
            "Playlist Studio. As metadata is enriched, you can review "
            "and approve genre classifications in Classification Review."
        )
        activity_description.setObjectName("muted")
        activity_description.setWordWrap(True)

        activity_layout.addWidget(activity_title)
        activity_layout.addWidget(activity_description)

        layout.addWidget(activity_card)

        # Spotify connection card
        spotify_card = QFrame()
        spotify_card.setObjectName("content_card")

        spotify_layout = QVBoxLayout(spotify_card)
        spotify_layout.setContentsMargins(24, 24, 24, 24)
        spotify_layout.setSpacing(14)

        spotify_title = QLabel("Spotify Connection")
        spotify_title.setStyleSheet(
            "font-size: 18px; font-weight: 600; color: #FFFFFF;"
        )

        self.spotify_status = QLabel("Checking Spotify connection...")
        self.spotify_status.setObjectName("muted")

        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)

        self.spotify_connect_button = QPushButton("Connect Spotify")
        self.spotify_connect_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.spotify_connect_button.clicked.connect(
            self.connect_spotify
        )

        self.spotify_disconnect_button = QPushButton("Disconnect")
        self.spotify_disconnect_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.spotify_disconnect_button.clicked.connect(
            self.disconnect_spotify
        )
        self.spotify_disconnect_button.setEnabled(False)

        button_layout.addWidget(self.spotify_connect_button)
        button_layout.addWidget(self.spotify_disconnect_button)
        button_layout.addStretch()

        spotify_layout.addWidget(spotify_title)
        spotify_layout.addWidget(self.spotify_status)
        spotify_layout.addLayout(button_layout)

        layout.addWidget(spotify_card)
        layout.addStretch()

        # Load actual statistics from the database
        self.refresh_dashboard_stats()

        return page


    def create_stat_card(self, label, value, key):
        card = QFrame()
        card.setObjectName("stat_card")
        card.setMinimumHeight(115)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)

        title = QLabel(label)
        title.setObjectName("subtitle")

        number = QLabel(value)
        number.setObjectName("stat_value")

        self.stat_values[key] = number

        layout.addWidget(title)
        layout.addWidget(number)

        return card

    def refresh_dashboard_stats(self):
        with get_session() as session:
            total_tracks = session.query(
                func.count(Track.id)
            ).scalar() or 0

            total_genres = session.query(
                func.count(Genre.id)
            ).scalar() or 0

            classified_tracks = session.query(
                func.count(func.distinct(TrackGenre.track_id))
            ).filter(
                TrackGenre.status == "approved"
            ).scalar() or 0

            needs_review = total_tracks - classified_tracks

            percentage = (
                round((classified_tracks / total_tracks) * 100)
                if total_tracks else 0
            )

        self.stat_values["tracks"].setText(str(total_tracks))
        self.stat_values["genres"].setText(str(total_genres))
        self.stat_values["classified"].setText(f"{percentage}%")
        self.stat_values["review"].setText(str(needs_review))

    def create_placeholder_page(self):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("Coming Soon")
        title.setObjectName("page_title")

        description = QLabel(
            "This section is currently under development."
        )
        description.setObjectName("muted")

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addStretch()

        return page


    def check_spotify_connection(self):
        """Check whether a saved Spotify connection can be restored."""

        self.spotify_status.setText(
            "Checking saved Spotify connection..."
        )

        self.start_spotify_worker(restore_only=True)

    def start_spotify_worker(self, restore_only=False):
        """Start Spotify authentication in the background."""

        if (
            self.spotify_worker is not None
            and self.spotify_worker.isRunning()
        ):
            return

        self.spotify_connect_button.setEnabled(False)
        self.spotify_disconnect_button.setEnabled(False)

        self.spotify_worker = SpotifyAuthWorker(
            restore_only=restore_only
        )

        self.spotify_worker.connected.connect(
            self.spotify_connected
        )

        self.spotify_worker.failed.connect(
            self.spotify_connection_failed
        )

        self.spotify_worker.not_connected.connect(
            self.spotify_not_connected
        )

        self.spotify_worker.finished.connect(
            self.spotify_worker_finished
        )

        self.spotify_worker.start()

    def connect_spotify(self):
        """Connect or reauthorize the Spotify account."""

        self.spotify_status.setText(
            "Connecting to Spotify..."
        )

        self.start_spotify_worker(restore_only=False)

    def spotify_connected(self, username):
        """Update the Dashboard after successful authentication."""

        self.spotify_status.setText(
            f"Connected to Spotify as {username}"
        )

        self.spotify_connect_button.setText(
            "Reconnect Spotify"
        )

        self.spotify_disconnect_button.setEnabled(True)

    def spotify_connection_failed(self, error):
        """Display Spotify connection errors."""

        self.spotify_status.setText(
            f"Connection failed: {error}"
        )

        self.spotify_connect_button.setText(
            "Connect Spotify"
        )

        self.spotify_connect_button.setEnabled(True)
        self.spotify_disconnect_button.setEnabled(True)

    def spotify_not_connected(self):
        """Display the disconnected state."""

        self.spotify_status.setText(
            "Spotify is not connected."
        )

        self.spotify_connect_button.setText(
            "Connect Spotify"
        )

        self.spotify_connect_button.setEnabled(True)
        self.spotify_disconnect_button.setEnabled(False)

    def spotify_worker_finished(self):
        """Release the completed worker."""

        self.spotify_worker = None

        self.spotify_connect_button.setEnabled(True)

    def disconnect_spotify(self):
        """Remove saved Spotify credentials."""

        if (
            self.spotify_worker is not None
            and self.spotify_worker.isRunning()
        ):
            return

        service = None

        try:
            service = SpotifyService()
            service.disconnect()

            self.spotify_status.setText(
                "Spotify has been disconnected."
            )

            self.spotify_connect_button.setText(
                "Connect Spotify"
            )

            self.spotify_connect_button.setEnabled(True)
            self.spotify_disconnect_button.setEnabled(False)

        except Exception as error:
            self.spotify_status.setText(
                f"Disconnect failed: {error}"
            )

        finally:
            if service:
                service.close()
