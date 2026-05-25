from fastapi import APIRouter

from app.core.settings import settings

router = APIRouter(prefix="/api/config", tags=["config"])


@router.get("")
def get_config():
    return {
        "pruefteil_options": ["1a", "1b"],
        "roles": ["inhaber", "qmb", "pflegekraft"],
        # Google-Login (öffentliche Client-ID; leer = Button ausblenden).
        "google_oauth_enabled": settings.google_oauth_enabled,
        "google_oauth_client_id": settings.google_oauth_client_id,
    }
