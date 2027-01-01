
import threading

from PySide6.QtCore import Qt, QThread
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
    QProgressBar,
)

from app.database.database import get_session
from app.database.models import Track, TrackMetadataLookup
from app.services.discogs import DiscogsService
from app.services.discogs_enrichment import DiscogsEnrichmentService
from app.services.discogs_processor import DiscogsMetadataProcessor
from app.services.batch_enrichment_worker import BatchEnrichmentWorker


class LibraryPage(QWidget):
    def __init__(self):
        super().__init__()

        self.batch_thread = None
        self.batch_worker = None
        self.batch_cancel_event = None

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

        # Individual track actions
        action_layout = QHBoxLayout()

        self.enrich_button = QPushButton("Enrich Selected Track")
        self.enrich_button.setMinimumHeight(38)
        self.enrich_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.enrich_button.clicked.connect(
            self.enrich_selected_track
        )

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

        # Batch enrichment controls
        batch_title = QLabel("Library Metadata Enrichment")
        batch_title.setStyleSheet(
            "font-size: 15px; font-weight: 600; color: #FFFFFF;"
        )
        layout.addWidget(batch_title)

        batch_layout = QHBoxLayout()

        self.batch_enrich_button = QPushButton(
            "Enrich Entire Library"
        )
        self.batch_enrich_button.setMinimumHeight(40)
        self.batch_enrich_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.batch_enrich_button.clicked.connect(
            self.start_batch_enrichment
        )

        self.batch_stop_button = QPushButton("Stop")
        self.batch_stop_button.setMinimumHeight(40)
        self.batch_stop_button.setEnabled(False)
        self.batch_stop_button.clicked.connect(
            self.stop_batch_enrichment
        )

        batch_layout.addWidget(self.batch_enrich_button)
        batch_layout.addWidget(self.batch_stop_button)
        batch_layout.addStretch()

        layout.addLayout(batch_layout)

        # Batch progress
        self.batch_status_label = QLabel(
            "Ready to enrich your library."
        )
        self.batch_status_label.setObjectName("muted")
        layout.addWidget(self.batch_status_label)

        self.batch_progress = QProgressBar()
        self.batch_progress.setMinimum(0)
        self.batch_progress.setMaximum(100)
        self.batch_progress.setValue(0)
        self.batch_progress.setTextVisible(True)
        self.batch_progress.setFormat("%p%")
        self.batch_progress.setMinimumHeight(18)

        self.batch_progress.setStyleSheet("""
            QProgressBar {
                background-color: #1B1F27;
                border: 1px solid #2A2F39;
                border-radius: 7px;
                text-align: center;
                color: #FFFFFF;
            }

            QProgressBar::chunk {
                background-color: #58D68D;
                border-radius: 6px;
            }
        """)

        layout.addWidget(self.batch_progress)

        # Live batch statistics
        stats_layout = QHBoxLayout()

        self.batch_matched_label = QLabel("Matched: 0")
        self.batch_review_label = QLabel("Needs Review: 0")
        self.batch_no_match_label = QLabel("No Match: 0")
        self.batch_failed_label = QLabel("Failed: 0")
        self.batch_suggestions_label = QLabel("Suggestions: 0")

        self.batch_stat_labels = [
            self.batch_matched_label,
            self.batch_review_label,
            self.batch_no_match_label,
            self.batch_failed_label,
            self.batch_suggestions_label,
        ]

        for label in self.batch_stat_labels:
            label.setObjectName("muted")
            stats_layout.addWidget(label)

        stats_layout.addStretch()
        layout.addLayout(stats_layout)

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

    # ---------------------------------------------------------
    # LIBRARY LOADING
    # ---------------------------------------------------------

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

        self.filter_tracks(self.search_input.text())

        self.update_enrich_button_state()

    # ---------------------------------------------------------
    # INDIVIDUAL TRACK ENRICHMENT
    # ---------------------------------------------------------

    def update_enrich_button_state(self):
        has_selection = bool(self.track_table.selectedItems())

        batch_running = self.batch_thread is not None

        self.enrich_button.setEnabled(
            has_selection and not batch_running
        )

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
        if self.batch_thread is not None:
            return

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

    # ---------------------------------------------------------
    # BATCH ENRICHMENT
    # ---------------------------------------------------------

    def start_batch_enrichment(self):
        if self.batch_thread is not None:
            return

        answer = QMessageBox.question(
            self,
            "Enrich Entire Library",
            "This will search Discogs for every eligible track "
            "in your library.\n\n"
            "Previously matched, needs-review, and no-match tracks "
            "will be skipped.\n\n"
            "This process may take a considerable amount of time. "
            "You can stop it at any time.\n\n"
            "Start batch enrichment?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.batch_cancel_event = threading.Event()
        self.batch_thread = QThread(self)

        self.batch_worker = BatchEnrichmentWorker(
            self.batch_cancel_event
        )
        self.batch_worker.moveToThread(self.batch_thread)

        self.batch_thread.started.connect(
            self.batch_worker.run
        )

        self.batch_worker.progress.connect(
            self.update_batch_progress
        )

        self.batch_worker.completed.connect(
            self.batch_completed
        )

        self.batch_worker.failed.connect(
            self.batch_failed
        )

        self.batch_worker.completed.connect(
            self.batch_thread.quit
        )

        self.batch_worker.failed.connect(
            self.batch_thread.quit
        )

        self.batch_thread.finished.connect(
            self.batch_worker.deleteLater
        )

        self.batch_thread.finished.connect(
            self.batch_thread_finished
        )

        self.batch_thread.finished.connect(
            self.batch_thread.deleteLater
        )

        # Reset the progress display.
        self.batch_progress.setValue(0)

        for label in self.batch_stat_labels:
            label.setText(label.text().split(":")[0] + ": 0")

        self.batch_status_label.setText(
            "Starting batch enrichment..."
        )

        self.batch_enrich_button.setEnabled(False)
        self.batch_stop_button.setEnabled(True)
        self.enrich_button.setEnabled(False)

        self.batch_thread.start()

    def update_batch_progress(
        self,
        processed,
        total,
        results,
    ):
        if total > 0:
            percentage = int((processed / total) * 100)
        else:
            percentage = 100

        self.batch_progress.setValue(percentage)

        self.batch_status_label.setText(
            f"Processing track {processed:,} of {total:,}"
        )

        self.batch_matched_label.setText(
            f"Matched: {results['matched']}"
        )

        self.batch_review_label.setText(
            f"Needs Review: {results['needs_review']}"
        )

        self.batch_no_match_label.setText(
            f"No Match: {results['no_match']}"
        )

        self.batch_failed_label.setText(
            f"Failed: {results['failed']}"
        )

        self.batch_suggestions_label.setText(
            f"Suggestions: {results['suggestions_created']}"
        )

    def stop_batch_enrichment(self):
        if self.batch_cancel_event is None:
            return

        self.batch_cancel_event.set()

        self.batch_stop_button.setEnabled(False)

        self.batch_status_label.setText(
            "Stopping after the current track..."
        )

    def batch_completed(self, results):
        if results.get("cancelled"):
            heading = "Batch Enrichment Stopped"
            status = (
                "The batch was stopped safely after the current track."
            )
        else:
            heading = "Batch Enrichment Complete"
            status = "All eligible tracks have been processed."

        self.batch_progress.setValue(
            int(
                results["processed"] / results["total"] * 100
            ) if results["total"] else 100
        )

        self.batch_status_label.setText(
            f"{status} "
            f"{results['processed']:,} of "
            f"{results['total']:,} processed."
        )

        self.update_batch_progress(
            results["processed"],
            results["total"],
            results,
        )

        summary = (
            f"Processed: {results['processed']:,} / "
            f"{results['total']:,}\n\n"
            f"Matched: {results['matched']}\n"
            f"Needs Review: {results['needs_review']}\n"
            f"No Match: {results['no_match']}\n"
            f"Failed: {results['failed']}\n"
            f"Suggestions created: "
            f"{results['suggestions_created']}\n"
            f"Suggestion errors: {results['suggestion_errors']}"
        )

        QMessageBox.information(
            self,
            heading,
            summary,
        )

        self.load_tracks()

    def batch_failed(self, error_message):
        self.batch_status_label.setText(
            "Batch enrichment encountered an unexpected error."
        )

        QMessageBox.critical(
            self,
            "Batch Enrichment Error",
            error_message,
        )

        self.load_tracks()

    def batch_thread_finished(self):
        self.batch_thread = None
        self.batch_worker = None
        self.batch_cancel_event = None

        self.batch_enrich_button.setEnabled(True)
        self.batch_stop_button.setEnabled(False)

        self.update_enrich_button_state()

    # ---------------------------------------------------------
    # SEARCH / FILTER
    # ---------------------------------------------------------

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