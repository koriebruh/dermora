"""Client address for per-IP rate limits.

X-Forwarded-For is set by whatever sits in front of the app, so it is only trusted when that front is known:
on Vercel (env VERCEL, whose edge overwrites the header with the real client IP) or when TRUST_PROXY=1 is set
for another reverse proxy that does the same. Otherwise anyone could send a fresh fake IP per request and
never hit a limit, so the socket peer is used.
"""

import os

from starlette.requests import Request


def trust_proxy() -> bool:
    return bool(os.environ.get("VERCEL")) or os.environ.get("TRUST_PROXY") == "1"


def client_ip(request: Request) -> str:
    if trust_proxy():
        fwd = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        if fwd:
            return fwd
    return request.client.host if request.client else "?"
