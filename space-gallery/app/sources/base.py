from abc import ABC, abstractmethod
from sqlmodel import Session
from app.models import ImageEntry


class SourcePlugin(ABC):
    """Base class for all image sources.

    To add a new source:
      1. Subclass this
      2. Implement fetch_images() and validate_image()
      3. Register it with @register("source_name")
    """

    name: str = ""          # Unique identifier, e.g. "nasa_apod"
    display_name: str = ""   # Human-readable name for UI

    @abstractmethod
    def fetch_images(self, session: Session) -> list[ImageEntry]:
        """Fetch new images from this source and return them (not yet saved)."""
        ...

    def validate_image(self, image: ImageEntry) -> bool:
        """Filter images by quality criteria. Override to customize."""
        # Default: require minimum 1920x1080 resolution
        return image.width >= 1920 and image.height >= 1080

    def get_api_key(self, config: "SourceConfig") -> str | None:
        """Read the API key from environment using the configured env var."""
        import os
        if not config.api_key_env_var:
            return None
        return os.environ.get(config.api_key_env_var)
