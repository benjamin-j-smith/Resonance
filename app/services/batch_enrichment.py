from app.database.database import get_session
from app.database.models import Track, TrackMetadataLookup
from app.services.discogs_enrichment import DiscogsEnrichmentService
from app.services.discogs_processor import DiscogsMetadataProcessor


class BatchEnrichmentService:
    """Process eligible tracks through Discogs enrichment."""

    SKIP_STATUSES = {
        "matched",
        "needs_review",
        "no_match",
    }

    def __init__(self, discogs_service):
        self.discogs = discogs_service
        self.enrichment = DiscogsEnrichmentService(
            discogs_service
        )

    def get_eligible_track_ids(self):
        """Find tracks that have not already been processed."""

        with get_session() as session:
            tracks = (
                session.query(Track.id)
                .order_by(Track.title)
                .all()
            )

            lookups = {
                lookup.track_id: lookup.status
                for lookup in session.query(
                    TrackMetadataLookup
                ).all()
            }

            return [
                track_id
                for (track_id,) in tracks
                if lookups.get(track_id) not in self.SKIP_STATUSES
            ]

    def process_batch(
        self,
        progress_callback=None,
        cancel_event=None,
        limit=None,
    ):
        """Enrich eligible tracks sequentially."""

        track_ids = self.get_eligible_track_ids()

        if limit is not None:
            track_ids = track_ids[:limit]

        results = {
            "total": len(track_ids),
            "processed": 0,
            "matched": 0,
            "needs_review": 0,
            "no_match": 0,
            "failed": 0,
            "suggestions_created": 0,
            "suggestion_errors": 0,
            "cancelled": False,
        }

        for index, track_id in enumerate(track_ids, start=1):

            if cancel_event and cancel_event.is_set():
                results["cancelled"] = True
                break

            try:
                result = self.enrichment.enrich_track(track_id)
                status = result["status"]

                if status == "matched":
                    results["matched"] += 1

                    try:
                        saved = (
                            DiscogsMetadataProcessor.save_track_suggestions(
                                track_id,
                                result["metadata"],
                            )
                        )
                        results["suggestions_created"] += (
                            saved["created"]
                        )

                    except Exception:
                        results["suggestion_errors"] += 1

                elif status == "needs_review":
                    results["needs_review"] += 1

                elif status == "no_match":
                    results["no_match"] += 1

                else:
                    results["failed"] += 1

            except Exception:
                results["failed"] += 1

            results["processed"] += 1

            if progress_callback:
                try:
                    progress_callback(
                        results["processed"],
                        results["total"],
                        results.copy(),
                    )
                except Exception:
                    pass

        return results