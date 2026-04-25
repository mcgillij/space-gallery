from sqlmodel import Session, select
from app.models import SourceConfig, ImageEntry
from app.sources.base import SourcePlugin


# Registry maps source name -> plugin class
_plugins: dict[str, type[SourcePlugin]] = {}


def register(name: str):
    """Decorator to register a source plugin."""
    def wrapper(cls: type[SourcePlugin]) -> type[SourcePlugin]:
        _plugins[name] = cls
        return cls
    return wrapper


def get_plugin(name: str) -> SourcePlugin | None:
    """Get an instantiated plugin by name, or None if not registered."""
    cls = _plugins.get(name)
    if cls is None:
        return None
    return cls()


def list_plugins() -> dict[str, type[SourcePlugin]]:
    """Return all registered plugins (name -> class)."""
    return dict(_plugins)


def reconcile_source(session: Session, config: SourceConfig) -> int:
    """Run a single source's fetch pipeline. Returns count of new images stored."""
    plugin = get_plugin(config.name)
    if plugin is None:
        print(f"  ⚠ No plugin registered for '{config.name}'")
        return 0

    # Fetch candidate images from the source
    candidates = plugin.fetch_images(session)
    print(f"  → {config.name}: fetched {len(candidates)} candidates")

    new_count = 0
    for image in candidates:
        # Validate quality (resolution, etc.)
        if not plugin.validate_image(image):
            continue

        # Deduplicate by source_id + source_name
        existing = session.execute(
            select(ImageEntry).where(
                ImageEntry.source_id == image.source_id,
                ImageEntry.source_name == image.source_name,
            )
        ).scalars().first()

        if not existing:
            session.add(image)
            new_count += 1

    if new_count > 0:
        session.commit()

    print(f"  ✓ {config.name}: stored {new_count} new images")
    return new_count
