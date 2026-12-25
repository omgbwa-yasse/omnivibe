import pytest


@pytest.fixture(autouse=True)
def _fast_password_hashing(settings):
    """Real hashers are deliberately slow; tests only need a valid one."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture(autouse=True)
def _isolated_media(settings, tmp_path):
    """Uploaded files of a test go to a temporary folder, never to the real archives."""
    settings.MEDIA_ROOT = tmp_path / "media"
