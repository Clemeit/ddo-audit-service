"""Decorator that puts an endpoint behind a feature flag."""

from functools import wraps

import services.feature_flags as feature_flags

from sanic.response import json


def feature_flag(key: str, default: bool = False):
    """Answer 503 while the flag is off. ``default`` applies when the flag has no row.

    Put it directly above the handler, below the route and openapi decorators.
    """

    def decorator(handler):
        @wraps(handler)
        async def wrapper(*args, **kwargs):
            if not feature_flags.is_enabled(key, default):
                return json(
                    {"message": "This endpoint is currently disabled"},
                    status=503,
                    headers={"Cache-Control": "no-store"},
                )
            return await handler(*args, **kwargs)

        return wrapper

    return decorator
