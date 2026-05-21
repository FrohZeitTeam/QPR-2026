"""Rate-Limit-Setup via slowapi.

Key ist die Client-IP (X-Forwarded-For wenn hinter Caddy/Nginx).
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

limiter = Limiter(key_func=get_remote_address, default_limits=_default_limits)
