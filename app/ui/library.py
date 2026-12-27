
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
)

from app.database.database import get_session
from app.database.models import Track


class LibraryPage(QWidget):
    def __init__(self):
        super().__init__()

        self.setup_ui()
        self.load_tracks()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        # Page heading
        title = QLabel("My Library")
        title.setObjectName("page_title")

        description = QLabel(
            "Browse and search your imported music collection."
        )
        description.setObjectName("muted")

        layout.addWidget(title)
        layout.addWidget(description)

        # Search bar
        search_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search tracks, artists, albums, or genres..."
        )
        self.search_input.setMinimumHeight(42)
        self.search_input.textChanged.connect(self.filter_tracks)

        self.search_input.setStyleSheet("""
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
        """)

        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)

        # Track count
        self.track_count_label = QLabel("0 tracks")
        self.track_count_label.setObjectName("muted")

        layout.addWidget(self.track_count_label)

        # Music table
        self.track_table = QTableWidget()

        self.track_table.setColumnCount(5)
        self.track_table.setHorizontalHeaderLabels([
            "TRACK",
            "ARTIST",
            "ALBUM",
            "GENRE",
            "STATUS",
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

        self.track_table.setAlternatingRowColors(False)
        self.track_table.verticalHeader().setVisible(False)

        self.track_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.track_table.setStyleSheet("""
            QTableWidget {
                background-color: #1B1F27;
                alternate-background-color: #20242D;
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

        layout.addWidget(self.track_table)

    def load_tracks(self):
        self.track_table.setRowCount(0)

        with get_session() as session:
            tracks = session.query(Track).order_by(
                Track.title
            ).all()

            for track in tracks:
                artists = ", ".join(
                    artist.name for artist in track.artists
                ) or "Unknown Artist"

                genres = ", ".join(
                    link.genre.name for link in track.genres
                ) or "Unclassified"

                statuses = ", ".join(sorted({
                    link.status.title() for link in track.genres
                })) or "Unclassified"

                row = self.track_table.rowCount()
                self.track_table.insertRow(row)

                values = [
                    track.title,
                    artists,
                    track.album_name or "Unknown Album",
                    genres,
                    statuses,
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    item.setFlags(
                        item.flags()
                        & ~Qt.ItemFlag.ItemIsEditable
                    )

                    self.track_table.setItem(
                        row, column, item
                    )

        self.track_count_label.setText(
            f"{self.track_table.rowCount()} tracks"
        )

    def filter_tracks(self, search_text):
        search_text = search_text.casefold().strip()

        visible_count = 0

        for row in range(self.track_table.rowCount()):
            row_matches = False

            for column in range(self.track_table.columnCount()):
                item = self.track_table.item(row, column)

                if item and search_text in item.text().casefold():
                    row_matches = True
                    break

            self.track_table.setRowHidden(
                row, not row_matches
            )

            if row_matches:
                visible_count += 1

        self.track_count_label.setText(
            f"{visible_count} tracks"
        )
