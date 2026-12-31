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
    QMessageBox,
)

from app.database.database import get_session
from app.database.models import Track, TrackMetadataLookup
from app.services.discogs import DiscogsService
from app.services.discogs_enrichment import DiscogsEnrichmentService
from app.services.discogs_processor import DiscogsMetadataProcessor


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

        # Track actions
        action_layout = QHBoxLayout()

        self.enrich_button = QPushButton("Enrich Selected Track")
        self.enrich_button.setMinimumHeight(38)
        self.enrich_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.enrich_button.clicked.connect(self.enrich_selected_track)

        self.clear_selection_button = QPushButton("Clear Selection")
        self.clear_selection_button.setMinimumHeight(38)
        self.clear_selection_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.clear_selection_button.clicked.connect(
            self.clear_track_selection
        )

        self.enrichment_status_label = QLabel(
            "Select a track to enrich its metadata."
        )
        self.enrichment_status_label.setObjectName("muted")

        action_layout.addWidget(self.enrich_button)
        action_layout.addWidget(self.clear_selection_button)
        action_layout.addWidget(self.enrichment_status_label)
        action_layout.addStretch()

        layout.addLayout(action_layout)

        # Track count
        self.track_count_label = QLabel("0 tracks")
        self.track_count_label.setObjectName("muted")
        layout.addWidget(self.track_count_label)

        # Music table
        self.track_table = QTableWidget()

        self.track_table.setColumnCount(6)
        self.track_table.setHorizontalHeaderLabels([
            "TRACK",
            "ARTIST",
            "ALBUM",
            "GENRE",
            "CLASSIFICATION",
            "METADATA",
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

        self.track_table.itemSelectionChanged.connect(
            self.update_enrich_button_state
        )

        self.enrich_button.setEnabled(False)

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

                metadata = track.metadata_lookup

                if metadata is None:
                    metadata_status = "Not Searched"
                else:
                    metadata_status = metadata.status.replace(
                        "_", " "
                    ).title()

                row = self.track_table.rowCount()
                self.track_table.insertRow(row)

                values = [
                    track.title,
                    artists,
                    track.album_name or "Unknown Album",
                    genres,
                    statuses,
                    metadata_status,
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    item.setFlags(
                        item.flags()
                        & ~Qt.ItemFlag.ItemIsEditable
                    )

                    if column == 0:
                        item.setData(
                            Qt.ItemDataRole.UserRole,
                            track.id,
                        )

                    self.track_table.setItem(row, column, item)

        self.track_count_label.setText(
            f"{self.track_table.rowCount()} tracks"
        )

        self.update_enrich_button_state()

    def update_enrich_button_state(self):
        has_selection = bool(self.track_table.selectedItems())

        self.enrich_button.setEnabled(has_selection)

        if has_selection:
            self.enrichment_status_label.setText(
                "Ready to enrich selected track."
            )
        else:
            self.enrichment_status_label.setText(
                "Select a track to enrich its metadata."
            )

    def clear_track_selection(self):
        self.track_table.clearSelection()
        self.track_table.setCurrentCell(-1, -1)
        self.update_enrich_button_state()

    def enrich_selected_track(self):
        row = self.track_table.currentRow()

        if row < 0:
            QMessageBox.warning(
                self,
                "No Track Selected",
                "Please select a track first.",
            )
            return

        item = self.track_table.item(row, 0)

        if item is None:
            return

        track_id = item.data(Qt.ItemDataRole.UserRole)

        session = get_session()
        discogs = None

        try:
            metadata = session.query(
                TrackMetadataLookup
            ).filter_by(track_id=track_id).first()

            if metadata and metadata.status == "matched":
                QMessageBox.information(
                    self,
                    "Already Enriched",
                    "This track has already been successfully "
                    "matched with Discogs.",
                )
                return

            self.enrich_button.setEnabled(False)
            self.enrichment_status_label.setText(
                "Searching Discogs..."
            )

            session.close()
            session = None

            discogs = DiscogsService()
            enrichment = DiscogsEnrichmentService(discogs)

            result = enrichment.enrich_track(track_id)

            if result["status"] == "matched":
                saved = DiscogsMetadataProcessor.save_track_suggestions(
                    track_id,
                    result["metadata"],
                )

                QMessageBox.information(
                    self,
                    "Enrichment Complete",
                    f"Track: {result['track']}\n"
                    f"Release: {result['release']}\n"
                    f"Match confidence: {result['score']:.0%}\n\n"
                    f"Suggestions created: {saved['created']}\n"
                    f"Already existing: {saved['existing']}",
                )

            else:
                QMessageBox.information(
                    self,
                    "Enrichment Result",
                    f"Track: {result['track']}\n"
                    f"Status: {result['status']}",
                )

            self.load_tracks()

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Enrichment Error",
                str(exc),
            )

        finally:
            if session is not None:
                session.close()

            if discogs is not None:
                discogs.close()

            self.update_enrich_button_state()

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