import os, httpx
from datetime import datetime, timedelta
from sqlmodel import Session, select
from app.models import ImageEntry, SourceConfig
from app.sources.base import SourcePlugin
from app.sources.registry import register


@register("nasa_apod")
class NASAAPODSource(SourcePlugin):
    name = "nasa_apod"
    display_name = "NASA APOD"

    def fetch_images(self, session: Session) -> list[ImageEntry]:
        api_key = os.environ.get("NASA_API_KEY", "")
        if not api_key:
            return []

        # Find the most recently fetched date from DB
        latest = session.execute(
            select(ImageEntry.fetched_at).where(ImageEntry.source_name == "nasa_apod")
            .order_by(ImageEntry.fetched_at.desc())
            .limit(1)
        ).scalars().first()

        if latest:
            start_date = (latest + timedelta(days=1)).strftime("%Y-%m-%d")
        else:
            # Fetch from ~30 days ago to fill gaps on first run
            start_date = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")

        end_date = datetime.utcnow().strftime("%Y-%m-%d")

        new_images = []
        current = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")

        while current <= end:
            try:
                resp = httpx.get(
                    "https://api.nasa.gov/planetary/apod",
                    params={"api_key": api_key, "date": current.strftime("%Y-%m-%d")},
                    timeout=10.0,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    # Only store images (not videos)
                    if data.get("media_type") == "image":
                        img = ImageEntry(
                            source_id=current.strftime("%Y-%m-%d"),
                            title=data.get("title", ""),
                            description=(data.get("explanation") or "")[:500],
                            url=data["url"],
                            width=data.get("width", 0),
                            height=data.get("height", 0),
                            source_name="nasa_apod",
                        )
                        new_images.append(img)

            except Exception:
                pass  # Skip errors (rate limits, network issues)

            current += timedelta(days=1)

        return new_images
