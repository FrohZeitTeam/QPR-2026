"""E-Mail-Einstellungen — prefix /api/email.

- GET /api/email/unsubscribe?token=… : Abmeldung von Lifecycle-Mails (kein Login,
  signierter Token aus dem Mail-Footer). Liefert eine kleine Bestätigungsseite.
- POST /api/email/preferences : Lifecycle-Mails an/aus (eingeloggt, Inhaber/QMB).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.repositories.organization_repository import get_organization_by_id
from app.services import funnel_service

router = APIRouter(prefix="/api/email", tags=["email"])


def _page(msg: str) -> HTMLResponse:
    html = (
        "<!doctype html><html lang='de'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>QPR-2026</title></head>"
        "<body style='font-family:Arial,sans-serif;max-width:480px;margin:60px auto;text-align:center;color:#111'>"
        "<h2 style='color:#1a5276'>QPR-2026</h2>"
        f"<p>{msg}</p></body></html>"
    )
    return HTMLResponse(content=html)


@router.get("/unsubscribe", response_class=HTMLResponse, include_in_schema=False)
def unsubscribe(token: str, db: Session = Depends(get_db)):
    org_id = funnel_service.verify_unsubscribe_token(token)
    if org_id is None:
        return _page("Dieser Abmeldelink ist ungültig.")
    org = get_organization_by_id(db, org_id)
    if org is None:
        return _page("Dieser Abmeldelink ist ungültig.")
    org.lifecycle_opt_out = True
    db.commit()
    return _page(
        "Sie wurden von Hinweis-E-Mails abgemeldet. "
        "Wichtige Konto-E-Mails (z. B. Passwort-Reset) erhalten Sie weiterhin."
    )


class EmailPrefsRequest(BaseModel):
    lifecycle_opt_out: bool


@router.post("/preferences")
def set_preferences(
    payload: EmailPrefsRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")
    org.lifecycle_opt_out = payload.lifecycle_opt_out
    db.commit()
    return {"lifecycle_opt_out": org.lifecycle_opt_out}
