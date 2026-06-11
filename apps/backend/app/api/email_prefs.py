"""E-Mail-Einstellungen — prefix /api/email + /api/me/email-prefs.

- GET /api/email/unsubscribe?token=… : Abmeldung von Lifecycle-Mails (kein Login,
  signierter Token aus dem Mail-Footer). Liefert eine kleine Bestätigungsseite.
- POST /api/email/preferences : Lifecycle-Mails an/aus (eingeloggt, Inhaber/QMB).
- PUT  /api/me/email-prefs   : Pro-User-Flags (z. B. receive_md_funnel).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.models.user import User
from app.repositories.organization_repository import get_organization_by_id
from app.services import funnel_service

router = APIRouter(prefix="/api/email", tags=["email"])

# Zweiter Router fuer User-Scope-Endpunkte (anderer Prefix). Beide werden
# in main.py registriert, indem auch dieser Router exportiert wird.
me_router = APIRouter(prefix="/api/me", tags=["email"])


def _page(msg: str) -> HTMLResponse:
    html = (
        "<!doctype html><html lang='de'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>QM-Cockpit</title></head>"
        "<body style='font-family:Arial,sans-serif;max-width:480px;margin:60px auto;text-align:center;color:#111'>"
        "<h2 style='color:#1a5276'>QM-Cockpit</h2>"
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


class MeEmailPrefsRequest(BaseModel):
    receive_md_funnel: bool


@me_router.put("/email-prefs")
def set_me_email_prefs(
    payload: MeEmailPrefsRequest,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Pro-User-Opt-Out fuer den MD-Stichtag-Funnel.

    Bewusst pro USER (nicht pro Org): mehrere User pro Org koennen
    unterschiedliche Wuensche haben. Der Funnel selber adressiert nur den
    Inhaber, aber das Flag ist trotzdem User-scope, damit z. B. ein neuer
    Inhaber, der die Rolle uebernimmt, eine eigene Entscheidung hat.
    """
    # Wir lesen die User-Instanz frisch aus der DB, statt ctx.user direkt zu
    # mutieren — der CurrentContext-User kann je nach Dependency-Pfad an einer
    # anderen Session haengen.
    user = db.query(User).filter(User.id == ctx.user.id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User nicht gefunden")
    user.receive_md_funnel = payload.receive_md_funnel
    db.commit()
    return {"receive_md_funnel": user.receive_md_funnel}
