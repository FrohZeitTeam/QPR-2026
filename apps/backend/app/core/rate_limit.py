"""Rate-Limit-Setup via slowapi.

Key ist die Client-IP (X-Forwarded-For wenn hinter Caddy/Nginx).

Storage: per Default "memory://" (Per-Prozess). Im Prod-Stack mit mehreren
uvicorn-Workern MUSS LIMITER_STORAGE_URI auf einen zentralen Backend zeigen
(z. B. redis://redis:6379/0), sonst hält jeder Worker eigene Counter und das
effektive Limit wird ver-N-facht (Issue #217). Die Startup-Assertion in
app/main.py verweigert den Start, falls workers>1 ohne zentralen Storage.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.settings import settings

# Globales Default-Limit auf ALLE Endpunkte (zusätzlich zu den engeren
# @limiter.limit()-Dekoratoren auf Login/Onboard). Schützt u. a. den teuren
# Mappe-ZIP-Export und die Upload-/Listen-Endpunkte vor Massenaufrufen.
_default_limits = (
    [f"{settings.global_rate_limit_per_minute}/minute"]
    if settings.global_rate_limit_enabled
    else []
)

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=_default_limits,
    storage_uri=settings.limiter_storage_uri or "memory://",
)
