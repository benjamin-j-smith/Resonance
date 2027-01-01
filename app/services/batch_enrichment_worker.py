import threading

from PySide6.QtCore import QObject, Signal, Slot

from app.services.discogs import DiscogsService
from app.services.batch_enrichment import BatchEnrichmentService


class BatchEnrichmentWorker(QObject):
    """Run batch enrichment outside the main UI thread."""

    progress = Signal(int, int, dict)
    completed = Signal(dict)
    failed = Signal(str)

    def __init__(self, cancel_event=None):
        super().__init__()
        self.cancel_event = cancel_event or threading.Event()

    @Slot()
    def run(self):
        discogs = None

        try:
            # Create the Discogs client inside the worker thread.
            discogs = DiscogsService()

            service = BatchEnrichmentService(discogs)

            results = service.process_batch(
                progress_callback=self.progress.emit,
                cancel_event=self.cancel_event,
            )

            self.completed.emit(results)

        except Exception as exc:
            self.failed.emit(str(exc))

        finally:
            if discogs is not None:
                discogs.close()

    def cancel(self):
        """Request cancellation after the current track."""
        self.cancel_event.set()