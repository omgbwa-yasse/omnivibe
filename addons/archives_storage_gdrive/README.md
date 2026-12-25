# Add-on « Google Drive (shared drive) » (`archives_storage_gdrive`)

Storage provider for **14 Archivage** (extension point `storage_providers`): new files of an entity are
written to Google Drive (shared drive) once the archivist selects it in **Archivage → Stockage** and the connection test passes.

Drive API v3 with a service account. A service account has no storage quota: create a **shared drive**, add the service account as *Content manager*, and give the id of a folder of that shared drive. Paste the whole JSON key in *service_account_json* (stored encrypted).

- Credentials are encrypted in the database (`OMNI_SECRETS_KEY`) and never returned by the API.
- Each version remembers its provider: switching provider later never breaks reading older files.
- Python requirement: `google-auth`.
- Tests: `pytest addons/archives_storage_gdrive` (simulated API, no real account needed).
