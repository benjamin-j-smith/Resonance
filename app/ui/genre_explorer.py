
from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QHeaderView,
    QPushButton,
)

from app.database.database import get_session
from app.database.models import Genre


class GenreExplorerPage(QWidget):
    def __init__(self):
        super().__init__()

        self.setup_ui()
        self.load_genres()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        # Page heading
        title = QLabel("Genre Explorer")
        title.setObjectName("page_title")

        description = QLabel(
            "Explore your music library through genres and subgenres."
        )
        description.setObjectName("muted")

        layout.addWidget(title)
        layout.addWidget(description)

        # Search field
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search genres and subgenres..."
        )
        self.search_input.setMinimumHeight(42)
        self.search_input.textChanged.connect(self.filter_genres)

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

        layout.addWidget(self.search_input)

        # Genre count and refresh controls
        header_layout = QHBoxLayout()

        self.genre_count_label = QLabel("0 genres")
        self.genre_count_label.setObjectName("muted")

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.load_genres)
        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        header_layout.addWidget(self.genre_count_label)
        header_layout.addStretch()
        header_layout.addWidget(self.refresh_button)

        layout.addLayout(header_layout)

        # Main browser layout
        browser_layout = QHBoxLayout()
        browser_layout.setSpacing(16)

        # Genre hierarchy
        self.genre_tree = QTreeWidget()
        self.genre_tree.setColumnCount(2)
        self.genre_tree.setHeaderLabels([
            "GENRE",
            "TRACKS",
        ])

        self.genre_tree.setAlternatingRowColors(False)
        self.genre_tree.setRootIsDecorated(True)
        self.genre_tree.setAnimated(True)

        self.genre_tree.header().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )

        self.genre_tree.header().setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )

        self.genre_tree.setStyleSheet("""
            QTreeWidget {
                background-color: #1B1F27;
                border: 1px solid #2A2F39;
                border-radius: 10px;
                color: #F1F3F5;
                outline: none;
            }

            QTreeWidget::item {
                padding: 10px 6px;
                border-bottom: 1px solid #2A2F39;
            }

            QTreeWidget::item:selected {
                background-color: #233D32;
                color: #FFFFFF;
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
        """)

        self.genre_tree.itemSelectionChanged.connect(
            self.show_genre_details
        )

        browser_layout.addWidget(self.genre_tree, 2)

        # Genre details panel
        details_panel = QWidget()
        details_layout = QVBoxLayout(details_panel)
        details_layout.setContentsMargins(16, 12, 16, 12)
        details_layout.setSpacing(14)

        details_panel.setStyleSheet("""
            QWidget {
                background-color: #1B1F27;
                border: 1px solid #2A2F39;
                border-radius: 10px;
            }
        """)

        details_title = QLabel("GENRE DETAILS")
        details_title.setStyleSheet("""
            color: #858B98;
            font-size: 11px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)

        self.detail_name = QLabel("Select a genre")
        self.detail_name.setStyleSheet("""
            color: #FFFFFF;
            font-size: 20px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)
        self.detail_name.setWordWrap(True)

        self.detail_parent = QLabel("Parent: None")
        self.detail_parent.setObjectName("muted")

        self.detail_count = QLabel("0 tracks")
        self.detail_count.setObjectName("muted")

        self.detail_total_count = QLabel(
            "0 unique tracks across this genre and subgenres"
        )
        self.detail_total_count.setObjectName("muted")

        tracks_heading = QLabel("ASSIGNED TRACKS")
        tracks_heading.setStyleSheet("""
            color: #858B98;
            font-size: 11px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)

        self.track_list = QTreeWidget()
        self.track_list.setColumnCount(1)
        self.track_list.setHeaderLabels(["TRACK"])

        self.track_list.header().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )

        self.track_list.setStyleSheet("""
            QTreeWidget {
                background-color: #191C23;
                border: 1px solid #2A2F39;
                border-radius: 8px;
                color: #F1F3F5;
            }

            QTreeWidget::item {
                padding: 8px;
                border-bottom: 1px solid #2A2F39;
            }

            QHeaderView::section {
                background-color: #191C23;
                color: #858B98;
                border: none;
                padding: 8px;
            }
        """)

        self.track_empty_label = QLabel(
            "No tracks assigned to this genre yet."
        )
        self.track_empty_label.setObjectName("muted")
        self.track_empty_label.setWordWrap(True)

        details_layout.addWidget(details_title)
        details_layout.addWidget(self.detail_name)
        details_layout.addWidget(self.detail_parent)
        details_layout.addWidget(self.detail_count)
        details_layout.addWidget(self.detail_total_count)
        details_layout.addSpacing(10)
        details_layout.addWidget(tracks_heading)
        details_layout.addWidget(self.track_empty_label)
        details_layout.addWidget(self.track_list, 1)

        browser_layout.addWidget(details_panel, 1)

        # Empty state
        self.empty_state = QLabel(
            "No genres found yet.\n\n"
            "Genres will appear automatically as your music "
            "library is imported and classified."
        )

        self.empty_state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_state.setObjectName("muted")
        self.empty_state.setMinimumHeight(180)

        layout.addWidget(self.empty_state)
        layout.addLayout(browser_layout, 1)

    def load_genres(self):
        self.genre_tree.clear()

        with get_session() as session:
            genres = session.query(Genre).order_by(
                Genre.name
            ).all()

            items = {}

            # Create a tree item for every genre.
            for genre in genres:
                track_count = len(genre.track_links)

                item = QTreeWidgetItem([
                    genre.name,
                    str(track_count),
                ])

                item.setData(
                    0,
                    Qt.ItemDataRole.UserRole,
                    genre.id,
                )

                items[genre.id] = item

            # Connect each genre to its parent.
            for genre in genres:
                item = items[genre.id]

                if genre.parent_id in items:
                    items[genre.parent_id].addChild(item)
                else:
                    self.genre_tree.addTopLevelItem(item)

            total_genres = len(genres)

        self.genre_count_label.setText(
            f"{total_genres} genres"
        )

        self.genre_tree.setVisible(total_genres > 0)
        self.empty_state.setVisible(total_genres == 0)

        self.genre_tree.expandAll()
        self.show_genre_details()
        self.filter_genres(self.search_input.text())

    def show_genre_details(self):
        selected_items = self.genre_tree.selectedItems()

        self.track_list.clear()

        # Reset details when nothing is selected.
        if not selected_items:
            self.detail_name.setText("Select a genre")
            self.detail_parent.setText("Parent: None")
            self.detail_count.setText("0 tracks")
            self.detail_total_count.setText(
                "0 unique tracks across this genre and subgenres"
            )

            self.track_empty_label.setVisible(True)
            self.track_list.setVisible(False)
            return

        genre_id = selected_items[0].data(
            0,
            Qt.ItemDataRole.UserRole,
        )

        with get_session() as session:
            genre = session.get(Genre, genre_id)

            if genre is None:
                return

            genre_name = genre.name

            parent_name = (
                genre.parent.name if genre.parent else "None"
            )

            # Collect unique tracks from this genre and descendants.
            family_track_ids = set()
            visited_genre_ids = set()

            def collect_family_tracks(current_genre):
                if current_genre.id in visited_genre_ids:
                    return

                visited_genre_ids.add(current_genre.id)

                for link in current_genre.track_links:
                    family_track_ids.add(link.track_id)

                for child_genre in current_genre.subgenres:
                    collect_family_tracks(child_genre)

            collect_family_tracks(genre)

            total_family_tracks = len(family_track_ids)

            # Collect tracks directly assigned to this genre.
            tracks = []

            for link in genre.track_links:
                track = link.track

                artist_names = ", ".join(
                    artist.name for artist in track.artists
                )

                tracks.append(
                    (track.title, artist_names)
                )

        # Update genre information.
        self.detail_name.setText(genre_name)

        self.detail_parent.setText(
            f"Parent: {parent_name}"
        )

        # Direct track count with correct singular/plural grammar.
        track_count = len(tracks)
        track_label = "track" if track_count == 1 else "tracks"

        self.detail_count.setText(
            f"{track_count} {track_label}"
        )

        # Family track count with correct singular/plural grammar.
        family_label = (
            "track" if total_family_tracks == 1 else "tracks"
        )

        self.detail_total_count.setText(
            f"{total_family_tracks} unique {family_label} "
            "across this genre and subgenres"
        )

        # Populate assigned tracks.
        for track_name, artist_name in tracks:
            item = QTreeWidgetItem([
                f"{track_name} — {artist_name}"
            ])

            self.track_list.addTopLevelItem(item)

        has_tracks = len(tracks) > 0

        self.track_empty_label.setVisible(not has_tracks)
        self.track_list.setVisible(has_tracks)

    def filter_genres(self, search_text):
        search_text = search_text.casefold().strip()

        for index in range(self.genre_tree.topLevelItemCount()):
            item = self.genre_tree.topLevelItem(index)
            self.filter_item(item, search_text)

        if search_text:
            self.genre_tree.expandAll()

    def filter_item(self, item, search_text):
        matches = search_text in item.text(0).casefold()

        child_matches = False

        for index in range(item.childCount()):
            child = item.child(index)

            if self.filter_item(child, search_text):
                child_matches = True

        visible = matches or child_matches
        item.setHidden(not visible)

        return visible