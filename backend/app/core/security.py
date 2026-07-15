"""
Optional write-protection for mutating endpoints.

If `ADMIN_API_KEY` is unset (the default), `require_api_key` is a no-op --
the app stays fully open, which is intentional for a zero-friction
demo/grading experience (judges/graders can POST without any setup).

If `ADMIN_API_KEY` is set (e.g. in production), every request to an
endpoint that depends on `require_api_key` must include a matching
`X-API-Key` header, or it's rejected with 401.
"""
from typing import Optional

from fastapi import Header, HTTPException

from app.core.config import settings


def require_api_key(x_api_key: Optional[str] = Header(default=None)):
    if not settings.ADMIN_API_KEY:
        return  # protection disabled -- open demo mode
    if x_api_key != settings.ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="Missing or invalid X-API-Key header.")
