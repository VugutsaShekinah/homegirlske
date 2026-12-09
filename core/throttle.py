"""Per-IP rate limiting for public forms, using the Django cache."""

from django.conf import settings
from django.core.cache import cache


def client_ip(request):
    # Render sits behind a proxy; the real client is the first X-Forwarded-For entry.
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def is_rate_limited(request, scope):
    """Return True if this IP already hit the limit for `scope` (e.g. 'contact')."""
    key = f"rl:{scope}:{client_ip(request)}"
    count = cache.get(key, 0)
    return count >= settings.FORM_RATE_LIMIT


def record_submission(request, scope):
    key = f"rl:{scope}:{client_ip(request)}"
    try:
        cache.incr(key)
    except ValueError:  # key absent
        cache.set(key, 1, settings.FORM_RATE_WINDOW)
