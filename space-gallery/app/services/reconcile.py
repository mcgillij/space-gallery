from sqlmodel import Session, select
from app.database import engine
from app.models import SourceConfig
from datetime import datetime
from app.sources.registry import reconcile_source as _reconcile_plugin


def reconcile() -> dict[str, int]:
    """Run all enabled sources and return counts of new images per source."""
    results = {}

    with Session(engine) as session:
        configs = (
            session.execute(
                select(SourceConfig).where(SourceConfig.enabled == True)
            )
            .scalars()
            .all()
        )

        for config in configs:
            count = _reconcile_plugin(session, config)
            results[config.name] = count

            # Update last_fetched_at timestamp
            config.last_fetched_at = datetime.utcnow()
            session.add(config)

        session.commit()

    return results
