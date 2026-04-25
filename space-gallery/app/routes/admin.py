from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from app.services.reconcile import reconcile
from sqlmodel import Session, select
from app.database import engine
from app.models import SourceConfig

router = APIRouter()


@router.post("/reconcile")
async def trigger_reconcile() -> HTMLResponse:
    """Trigger a manual reconcile and show results."""
    try:
        results = reconcile()
        html_parts = ['<div style="padding:1rem; background:#1a2a1a; border-radius:6px;">']
        for source, count in results.items():
            status = "✅" if count > 0 else "⏭️"
            html_parts.append(
                f'<p>{status} <strong>{source}</strong>: {count} new image{"s" if count != 1 else ""}</p>'
            )
        html_parts.append('</div>')
        return HTMLResponse("".join(html_parts))
    except Exception as e:
        return HTMLResponse(
            f'<div style="padding:1rem; background:#2a1a1a; border-radius:6px;">'
            f'<p>❌ Error: {str(e)}</p></div>',
            status_code=500,
        )


@router.get("")
async def admin_page() -> HTMLResponse:
    """Simple admin page showing source configs and last fetch times."""
    with Session(engine) as session:
        configs = (
            session.execute(select(SourceConfig).order_by(SourceConfig.name))
            .scalars()
            .all()
        )

    rows = ""
    for c in configs:
        last = c.last_fetched_at.strftime("%Y-%m-%d %H:%M") if c.last_fetched_at else "Never"
        enabled = "✅" if c.enabled else "⏸️"
        rows += f"<tr><td>{c.name}</td><td>{enabled}</td><td>{last}</td></tr>"

    html = f"""
    <div style="max-width:600px; margin:2rem auto; padding:1rem;">
        <h2 style="color:#d0d0e8; margin-bottom:1rem;">Admin — Sources</h2>
        <table style="width:100%; border-collapse:collapse;">
            <thead><tr style="border-bottom:1px solid #3a3a5a;">
                <th style="text-align:left; padding:0.5rem; color:#8a8aa0;">Source</th>
                <th style="padding:0.5rem; color:#8a8aa0;">Status</th>
                <th style="padding:0.5rem; color:#8a8aa0;">Last Fetched</th>
            </tr></thead>
            <tbody>{rows}</tbody>
        </table>
    </div>
    """
    return HTMLResponse(html)
