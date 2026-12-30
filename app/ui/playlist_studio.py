from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QSplitter,
)

from sqlalchemy import select

from app.database.database import get_session
from app.database.models import Playlist, Track, playlist_tracks


class PlaylistStudioPage(QWidget):
    def __init__(self):
        super().__init__()

        self.playlists = []
        self.setup_ui()
        self.load_playlists()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        # Page heading
        heading = QHBoxLayout()

        heading_left = QVBoxLayout()

        title = QLabel("Playlist Studio")
        title.setObjectName("page_title")

        description = QLabel(
            "Browse your Spotify playlists and explore their tracks."
        )
        description.setObjectName("muted")

        heading_left.addWidget(title)
        heading_left.addWidget(description)

        heading.addLayout(heading_left)
        heading.addStretch()

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_button.clicked.connect(self.load_playlists)
        self.refresh_button.setMinimumHeight(38)

        heading.addWidget(self.refresh_button)

        layout.addLayout(heading)

        # Search
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search your playlists...")
        self.search_input.setMinimumHeight(42)
        self.search_input.textChanged.connect(self.filter_playlists)

        layout.addWidget(self.search_input)

        # Summary
        self.summary_label = QLabel("Loading playlists...")
        self.summary_label.setObjectName("muted")

        layout.addWidget(self.summary_label)

        # Splitter: playlists on the left, tracks on the right
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Playlist table
        self.playlist_table = QTableWidget()
        self.playlist_table.setColumnCount(3)
        self.playlist_table.setHorizontalHeaderLabels([
            "PLAYLIST",
            "OWNER",
            "TRACKS",
        ])

        self.playlist_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.playlist_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.playlist_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.playlist_table.verticalHeader().setVisible(False)
        self.playlist_table.verticalHeader().setDefaultSectionSize(48)
        self.playlist_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.playlist_table.itemSelectionChanged.connect(
            self.load_selected_playlist
        )

        splitter.addWidget(self.playlist_table)

        # Selected playlist details
        details = QWidget()
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(12, 0, 0, 0)
        details_layout.setSpacing(12)

        self.selected_playlist_label = QLabel("Select a playlist")
        self.selected_playlist_label.setStyleSheet(
            "font-size: 19px; font-weight: 600; color: #FFFFFF;"
        )

        self.selected_playlist_info = QLabel(
            "Choose a playlist to explore its tracks."
        )
        self.selected_playlist_info.setObjectName("muted")

        details_layout.addWidget(self.selected_playlist_label)
        details_layout.addWidget(self.selected_playlist_info)

        self.track_table = QTableWidget()
        self.track_table.setColumnCount(3)
        self.track_table.verticalHeader().setDefaultSectionSize(42)
        self.track_table.setHorizontalHeaderLabels([
            "TRACK",
            "ARTIST",
            "ALBUM",
        ])

        self.track_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.track_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.track_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.track_table.verticalHeader().setVisible(False)
        self.track_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        details_layout.addWidget(self.track_table)

        splitter.addWidget(details)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([500, 900])

        layout.addWidget(splitter)

        self.setStyleSheet("""
            QLineEdit {
                background-color: #1B1F27;
                border: 1px solid #2A2F39;
                border-radius: 8px;
                padding: 10px 14px;
                color: #FFFFFF;
            }

            QLineEdit:focus {
                border: 1px solid #58D68D;
            }

            QPushButton {
                background-color: #233D32;
                color: #58D68D;
                border: 1px solid #315744;
                border-radius: 7px;
                padding: 8px 16px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #2D4D3D;
            }

            QTableWidget {
                background-color: #1B1F27;
                border: 1px solid #2A2F39;
                border-radius: 10px;
                gridline-color: #2A2F39;
                selection-background-color: #233D32;
                selection-color: #FFFFFF;
            }

            QHeaderView::section {
                background-color: #191C23;
                color: #858B98;
                border: none;
                border-bottom: 1px solid #2A2F39;
                padding: 12px;
                font-size: 11px;
                font-weight: 600;
            }

            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #2A2F39;
            }
        """)

    def load_playlists(self):
        self.playlist_table.setRowCount(0)
        self.track_table.setRowCount(0)

        self.selected_playlist_label.setText("Select a playlist")
        self.selected_playlist_info.setText(
            "Choose a playlist to explore its tracks."
        )

        with get_session() as session:
            self.playlists = session.scalars(
                select(Playlist).order_by(Playlist.name)
            ).all()

            playlist_data = [
                {
                    "id": playlist.id,
                    "name": playlist.name,
                    "owner": playlist.owner_name or "Spotify",
                    "track_count": playlist.track_count,
                }
                for playlist in self.playlists
            ]

        self.playlists = playlist_data

        for playlist in self.playlists:
            row = self.playlist_table.rowCount()
            self.playlist_table.insertRow(row)

            values = [
                playlist["name"],
                playlist["owner"],
                str(playlist["track_count"]),
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, playlist["id"])
                self.playlist_table.setItem(row, column, item)

        self.summary_label.setText(
            f"{len(self.playlists)} playlists in your collection"
        )

        if self.playlists:
            self.playlist_table.selectRow(0)

    def filter_playlists(self, search_text):
        search_text = search_text.casefold().strip()

        visible_count = 0

        for row in range(self.playlist_table.rowCount()):
            item = self.playlist_table.item(row, 0)

            matches = (
                search_text in item.text().casefold()
                if item else False
            )

            self.playlist_table.setRowHidden(row, not matches)

            if matches:
                visible_count += 1

        self.summary_label.setText(
            f"Showing {visible_count} of {len(self.playlists)} playlists"
        )

    def load_selected_playlist(self):
        selected_items = self.playlist_table.selectedItems()

        if not selected_items:
            return

        playlist_id = selected_items[0].data(
            Qt.ItemDataRole.UserRole
        )

        playlist = next(
            (
                item for item in self.playlists
                if item["id"] == playlist_id
            ),
            None,
        )

        if not playlist:
            return

        self.selected_playlist_label.setText(playlist["name"])
        self.selected_playlist_info.setText(
            f"{playlist['track_count']} tracks · {playlist['owner']}"
        )

        self.track_table.setRowCount(0)

        with get_session() as session:
            results = session.execute(
                select(
                    Track.title,
                    Track.id,
                    playlist_tracks.c.position,
                )
                .join(
                    playlist_tracks,
                    Track.id == playlist_tracks.c.track_id,
                )
                .where(
                    playlist_tracks.c.playlist_id == playlist_id
                )
                .order_by(playlist_tracks.c.position)
            ).all()

            track_data = []

            for title, track_id, position in results:
                track = session.get(Track, track_id)

                artists = ", ".join(
                    artist.name for artist in track.artists
                ) or "Unknown Artist"

                track_data.append({
                    "title": title,
                    "artists": artists,
                    "album": track.album_name or "Unknown Album",
                    "position": position,
                })

        for track in track_data:
            row = self.track_table.rowCount()
            self.track_table.insertRow(row)

            values = [
                track["title"],
                track["artists"],
                track["album"],
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                self.track_table.setItem(row, column, item)
