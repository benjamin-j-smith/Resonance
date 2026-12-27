
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QHeaderView,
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

        # Genre count
        self.genre_count_label = QLabel("0 genres")
        self.genre_count_label.setObjectName("muted")

        layout.addWidget(self.genre_count_label)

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

        layout.addWidget(self.genre_tree)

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

                item.setData(0, 256, genre.id)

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

        self.genre_tree.expandAll()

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
