import os, httpx
from sqlmodel import Session, select
from app.models import ImageEntry
from app.sources.base import SourcePlugin
from app.sources.registry import register


@register("unsplash")
class UnsplashSource(SourcePlugin):
    name = "unsplash"
    display_name = "Unsplash Space"

    SPACE_QUERIES = [
        "galaxy", "nebula", "space", "stars", "milky way",
        "supernova", "pulsar", "black hole", "cosmos", "aurora",
    ]

    def fetch_images(self, session: Session) -> list[ImageEntry]:
        access_key = os.environ.get("UNSPLASH_ACCESS_KEY", "")
        if not access_key:
            return []

        new_images = []

        for query in self.SPACE_QUERIES:
            try:
                resp = httpx.get(
                    "https://api.unsplash.com/search/photos",
                    params={
                        "query": query,
                        "per_page": 5,
                        "orientation": "landscape",
                    },
                    headers={"Authorization": f"Client-ID {access_key}"},
                    timeout=10.0,
                )

                if resp.status_code != 200:
                    continue

                results = resp.json().get("results", [])

                for photo in results:
                    width = photo.get("width", 0)
                    height = photo.get("height", 0)
                    url = photo["urls"]["full"]

                    # Check if already in DB by URL
                    existing = session.execute(
                        select(ImageEntry).where(ImageEntry.url == url)
                    ).scalars().first()

                    if not existing:
                        img = ImageEntry(
                            source_id=f"unsplash_{photo['id']}",
                            title=photo.get("alt_description", query),
                            description="",
                            url=url,
                            thumbnail_url=photo["urls"]["small"],
                            width=width,
                            height=height,
                            source_name="unsplash",
                        )
                        new_images.append(img)

            except Exception:
                pass  # Skip errors per query

        return new_images
