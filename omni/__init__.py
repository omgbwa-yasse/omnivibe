# Celery is optional (extra "prod"): Omni runs without it on a single server.
try:
    from .celery import app as celery_app
except ImportError:  # pragma: no cover — celery not installed
    celery_app = None

__all__ = ["celery_app"]
