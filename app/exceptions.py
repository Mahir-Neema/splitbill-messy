from functools import wraps

from fastapi import HTTPException
from fastapi.responses import JSONResponse


def swallow(fn):
    """Return a 500 only for a truly unexpected failure, never for an HTTPException."""

    @wraps(fn)
    def inner(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except HTTPException:
            raise
        except Exception:
            return JSONResponse(status_code=500, content={"detail": "something broke"})

    return inner
