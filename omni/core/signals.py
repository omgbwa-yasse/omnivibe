"""Core signals listened to by the core modules (no direct import from omni.core to modules)."""
from django.dispatch import Signal

# Sent on every sign-in attempt through the API. kwargs: request, username, user (or None),
# outcome: "success" | "failure" | "2fa_required" | "2fa_failure".
login_attempt = Signal()
