from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select, func
from app.database import engine
from app.models import ImageEntry
from jinja2 import Environment, FileSystemLoader

router = APIRouter()

template_env = Environment(
    loader=FileSystemLoader("app/templates"),
    autoescape=True,
)


@router.get("/", response_class=HTMLResponse)
async def gallery_page(request: Request, page: int = 1):
    per_page = 20
    offset = (page - 1) * per_page

    with Session(engine) as session:
        total = session.execute(select(func.count()).select_from(ImageEntry)).scalar()
        images = (
            session.execute(
                select(ImageEntry).order_by(ImageEntry.fetched_at.desc())
                .offset(offset).limit(per_page)
            )
            .scalars()
            .all()
        )

    has_more = offset + len(images) < total

    template = template_env.get_template("gallery.html")
    return HTMLResponse(
        template.render(images=images, page=page, has_more=has_more)
    )
