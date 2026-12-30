
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QComboBox,
    QFrame,
    QMessageBox,
)

from app.database.database import get_session
from app.database.models import TrackGenre, Genre


class ClassificationReviewPage(QWidget):
    def __init__(self):
        super().__init__()

        self.setup_ui()
        self.load_queue()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        # Page heading
        title = QLabel("Classification Review")
        title.setObjectName("page_title")

        description = QLabel(
            "Review suggested genres and manage your music classifications."
        )
        description.setObjectName("muted")

        layout.addWidget(title)
        layout.addWidget(description)

        # Summary statistics
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(12)

        self.pending_label = QLabel("0")
        self.approved_label = QLabel("0")
        self.rejected_label = QLabel("0")

        self.pending_card = self.create_stat_card(
            "PENDING", self.pending_label
        )
        self.approved_card = self.create_stat_card(
            "APPROVED", self.approved_label
        )
        self.rejected_card = self.create_stat_card(
            "REJECTED", self.rejected_label
        )

        stats_layout.addWidget(self.pending_card)
        stats_layout.addWidget(self.approved_card)
        stats_layout.addWidget(self.rejected_card)

        layout.addLayout(stats_layout)

        # Queue heading and refresh button
        queue_header = QHBoxLayout()

        queue_title = QLabel("Pending Classifications")
        queue_title.setStyleSheet(
            "font-size: 18px; font-weight: 600; color: #FFFFFF;"
        )

        refresh_button = QPushButton("Refresh")
        refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_button.clicked.connect(self.load_queue)

        queue_header.addWidget(queue_title)
        queue_header.addStretch()
        queue_header.addWidget(refresh_button)

        layout.addLayout(queue_header)

        # Review table
        self.review_table = QTableWidget()
        self.review_table.setColumnCount(6)
        self.review_table.setHorizontalHeaderLabels([
            "TRACK",
            "ARTIST",
            "ALBUM",
            "SUGGESTED GENRE",
            "CONFIDENCE",
            "SOURCE",
        ])

        self.review_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.review_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.review_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.review_table.verticalHeader().setVisible(False)

        self.review_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.review_table.setStyleSheet("""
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

        self.review_table.itemSelectionChanged.connect(
            self.update_selection_details
        )

        layout.addWidget(self.review_table)

        # Selected classification controls
        details_card = QFrame()
        details_card.setObjectName("content_card")

        details_layout = QVBoxLayout(details_card)
        details_layout.setContentsMargins(20, 18, 20, 18)
        details_layout.setSpacing(12)

        details_title = QLabel("Review Selected Classification")
        details_title.setStyleSheet(
            "font-size: 16px; font-weight: 600; color: #FFFFFF;"
        )

        details_layout.addWidget(details_title)

        genre_layout = QHBoxLayout()

        genre_label = QLabel("Change suggested genre:")
        genre_label.setObjectName("muted")

        self.genre_combo = QComboBox()
        self.genre_combo.setMinimumHeight(38)
        self.genre_combo.setMinimumWidth(220)

        self.genre_combo.setStyleSheet("""
            QComboBox {
                background-color: #111318;
                border: 1px solid #2A2F39;
                border-radius: 6px;
                padding: 6px 10px;
                color: #FFFFFF;
            }
        """)

        genre_layout.addWidget(genre_label)
        genre_layout.addWidget(self.genre_combo)
        genre_layout.addStretch()

        details_layout.addLayout(genre_layout)

        button_layout = QHBoxLayout()

        self.change_button = QPushButton("Update Genre")
        self.approve_button = QPushButton("Approve")
        self.reject_button = QPushButton("Reject")

        self.change_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.approve_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.reject_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.change_button.clicked.connect(self.change_genre)
        self.approve_button.clicked.connect(
            lambda: self.update_status("approved")
        )
        self.reject_button.clicked.connect(
            lambda: self.update_status("rejected")
        )

        self.approve_button.setStyleSheet("""
            QPushButton {
                background-color: #235C3E;
                color: #FFFFFF;
                border: none;
                border-radius: 7px;
                padding: 10px 20px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #2D7650;
            }
        """)

        self.reject_button.setStyleSheet("""
            QPushButton {
                background-color: #572B32;
                color: #FFFFFF;
                border: none;
                border-radius: 7px;
                padding: 10px 20px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #753640;
            }
        """)

        self.change_button.setStyleSheet("""
            QPushButton {
                background-color: #303744;
                color: #FFFFFF;
                border: none;
                border-radius: 7px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #414B5C;
            }
        """)

        button_layout.addWidget(self.change_button)
        button_layout.addStretch()
        button_layout.addWidget(self.reject_button)
        button_layout.addWidget(self.approve_button)

        details_layout.addLayout(button_layout)

        layout.addWidget(details_card)

        self.selection_label = QLabel(
            "Select a classification above to review it."
        )
        self.selection_label.setObjectName("muted")

        layout.addWidget(self.selection_label)

        self.set_selection_controls_enabled(False)

    def create_stat_card(self, label, value_label):
        card = QFrame()
        card.setObjectName("stat_card")
        card.setMinimumHeight(90)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(5)

        title = QLabel(label)
        title.setObjectName("subtitle")

        value_label.setStyleSheet(
            "font-size: 26px; font-weight: 700; color: #FFFFFF;"
        )

        layout.addWidget(title)
        layout.addWidget(value_label)

        return card

    def set_selection_controls_enabled(self, enabled):
        self.genre_combo.setEnabled(enabled)
        self.change_button.setEnabled(enabled)
        self.approve_button.setEnabled(enabled)
        self.reject_button.setEnabled(enabled)

    def load_queue(self):
        self.review_table.setRowCount(0)

        with get_session() as session:
            pending_count = session.query(
                TrackGenre
            ).filter(
                TrackGenre.status == "pending"
            ).count()

            approved_count = session.query(
                TrackGenre
            ).filter(
                TrackGenre.status == "approved"
            ).count()

            rejected_count = session.query(
                TrackGenre
            ).filter(
                TrackGenre.status == "rejected"
            ).count()

            pending_items = session.query(
                TrackGenre
            ).filter(
                TrackGenre.status == "pending"
            ).all()

            for assignment in pending_items:
                track = assignment.track

                artists = ", ".join(
                    artist.name for artist in track.artists
                ) or "Unknown Artist"

                confidence = (
                    f"{assignment.confidence:.0%}"
                    if assignment.confidence is not None
                    else "Unknown"
                )

                values = [
                    track.title,
                    artists,
                    track.album_name or "Unknown Album",
                    assignment.genre.name,
                    confidence,
                    assignment.source or "Unknown",
                ]

                row = self.review_table.rowCount()
                self.review_table.insertRow(row)

                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    item.setFlags(
                        item.flags()
                        & ~Qt.ItemFlag.ItemIsEditable
                    )

                    if column == 0:
                        item.setData(
                            Qt.ItemDataRole.UserRole,
                            assignment.id,
                        )

                    self.review_table.setItem(row, column, item)

            genres = session.query(Genre).order_by(
                Genre.name
            ).all()

            genre_options = [
                (genre.id, genre.name) for genre in genres
            ]

        self.pending_label.setText(str(pending_count))
        self.approved_label.setText(str(approved_count))
        self.rejected_label.setText(str(rejected_count))

        self.genre_combo.clear()

        for genre_id, genre_name in genre_options:
            self.genre_combo.addItem(genre_name, genre_id)

        self.set_selection_controls_enabled(False)

        if self.review_table.rowCount() == 0:
            self.selection_label.setText(
                "No pending classifications. Your review queue is clear."
            )
        else:
            self.selection_label.setText(
                f"{self.review_table.rowCount()} classifications awaiting review."
            )

    def get_selected_assignment_id(self):
        row = self.review_table.currentRow()

        if row < 0:
            return None

        item = self.review_table.item(row, 0)

        if item is None:
            return None

        return item.data(Qt.ItemDataRole.UserRole)

    def update_selection_details(self):
        assignment_id = self.get_selected_assignment_id()

        if assignment_id is None:
            self.set_selection_controls_enabled(False)
            return

        self.set_selection_controls_enabled(True)

        with get_session() as session:
            assignment = session.get(
                TrackGenre, assignment_id
            )

            if assignment is None:
                return

            current_genre_id = assignment.genre_id

        index = self.genre_combo.findData(current_genre_id)

        if index >= 0:
            self.genre_combo.setCurrentIndex(index)

        self.selection_label.setText(
            "Review the suggested genre, then approve, reject, or change it."
        )

    def change_genre(self):
        assignment_id = self.get_selected_assignment_id()

        if assignment_id is None:
            return

        new_genre_id = self.genre_combo.currentData()

        if new_genre_id is None:
            return

        with get_session() as session:
            assignment = session.get(
                TrackGenre, assignment_id
            )

            if assignment is None:
                return

            duplicate = session.query(
                TrackGenre
            ).filter(
                TrackGenre.track_id == assignment.track_id,
                TrackGenre.genre_id == new_genre_id,
                TrackGenre.id != assignment.id,
            ).first()

            if duplicate:
                QMessageBox.warning(
                    self,
                    "Duplicate Genre",
                    "This track already has an assignment for that genre.",
                )
                return

            assignment.genre_id = new_genre_id
            session.commit()

        self.load_queue()

    def update_status(self, new_status):
        assignment_id = self.get_selected_assignment_id()

        if assignment_id is None:
            return

        with get_session() as session:
            assignment = session.get(
                TrackGenre, assignment_id
            )

            if assignment is None:
                return

            assignment.status = new_status
            session.commit()

        self.load_queue()
