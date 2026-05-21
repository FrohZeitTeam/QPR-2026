"""Rate-Limit-Setup via slowapi.

Key ist die Client-IP (X-Forwarded-For wenn hinter Caddy/Nginx).
"""

from slowapi import Limiter
from slowapi.util import get_remote_address


limiter = Limiter(key_func=get_remote_address, default_limits=[])
