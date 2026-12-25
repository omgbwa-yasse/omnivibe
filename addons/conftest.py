import pytest


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    """Public pages count calls per IP in the cache: each test starts from zero."""
    from django.core.cache import cache
    cache.clear()
    yield
