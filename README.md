# Space Gallery

A self-hosted gallery of high-quality space photography, automatically fetched from configurable image sources.

## Features

- Automatic image fetching via scheduled reconcile jobs (every 6 hours)
- Filters for minimum 1080p resolution images
- Extensible source plugin system — add new sources by implementing one class
- Sources: NASA APOD + Unsplash space searches
- Article-like gallery view with infinite scroll (HTMX)
- SQLite database, deployed via Docker Compose

## Quick Start

```bash
cp space-gallery/.env.example space-gallery/.env
# Edit .env and add your API keys

docker compose up --build -d
```

Then visit http://localhost:8000/

## Adding a New Source

1. Create `app/sources/my_source.py`
2. Subclass `SourcePlugin`:

```python
from app.sources.base import SourcePlugin
from app.sources.registry import register

@register("my_source")
class MySource(SourcePlugin):
    name = "my_source"
    display_name = "My Awesome Source"

    def fetch_images(self, session):
        # Fetch images from your API
        return [ImageEntry(...)]

    def validate_image(self, image):
        # Override to customize quality filtering
        return True  # or add resolution checks, etc.
```

3. Register it in `seed_sources()` in `app/main.py` if needed.

## API Keys

- **NASA APOD**: Free key at https://api.nasa.gov (rate limited but generous)
- **Unsplash**: Free access key at https://unsplash.com/oauth/applications

## Schedule

Reconcile runs every 6 hours automatically. Trigger manually via the gallery page or `curl -X POST http://localhost:8000/admin/reconcile`.
