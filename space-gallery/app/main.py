from fastapi import FastAPI
from apscheduler.schedulers.background import BackgroundScheduler
from app.database import init_db, engine
from app.services.reconcile import reconcile


app = FastAPI(title="Space Gallery")

# Wire up routers
from app.routes.pages import router as pages_router
app.include_router(pages_router)
from app.routes.admin import router as admin_router
app.include_router(admin_router, prefix="/admin")

scheduler = BackgroundScheduler()


@app.on_event("startup")
def startup():
    init_db()
    seed_sources()
    # Schedule reconcile every 6 hours
    scheduler.add_job(reconcile, "interval", hours=6)
    scheduler.start()


def seed_sources():
    from sqlmodel import Session, select
    from app.models import SourceConfig

    with Session(engine) as session:
        for name in ["nasa_apod", "unsplash"]:
            exists = session.execute(
                select(SourceConfig).where(SourceConfig.name == name)
            ).scalars().first()
            if not exists:
                config = SourceConfig(name=name, enabled=True)
                session.add(config)
        session.commit()


@app.on_event("shutdown")
def shutdown():
    scheduler.shutdown()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
