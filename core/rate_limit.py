from django.conf import settings
from django.core.cache import cache


def get_client_ip(request):
    """Return the client IP address. Trust X-Forwarded-For only on Vercel."""
    if getattr(settings, 'IS_VERCEL', False):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', 'unknown')


def is_rate_limited(request, scope, limit=5, window_seconds=300):
    """Increment and check whether the client IP exceeded the rate limit for a scope."""
    ip = get_client_ip(request)
    key = f"rl:{scope}:{ip}"
    count = cache.get(key)
    if count is None:
        cache.set(key, 1, timeout=window_seconds)
        return False
    if count >= limit:
        return True
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window_seconds)
    return False
