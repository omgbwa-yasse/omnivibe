# Add-on « Dropbox » (`archives_storage_dropbox`)

Storage provider for **14 Archivage** (extension point `storage_providers`): new files of an entity are
written to Dropbox once the archivist selects it in **Archivage → Stockage** and the connection test passes.

Scoped Dropbox app with `files.content.write` and `files.content.read`. Obtain a **refresh token** once with the OAuth offline flow; Omni exchanges it for short-lived access tokens. Files are stored under *root_path* and referenced by their Dropbox id (stable if moved).

- Credentials are encrypted in the database (`OMNI_SECRETS_KEY`) and never returned by the API.
- Each version remembers its provider: switching provider later never breaks reading older files.
- Python requirement: `requests`.
- Tests: `pytest addons/archives_storage_dropbox` (simulated API, no real account needed).
