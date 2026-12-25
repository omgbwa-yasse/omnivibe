# Add-on « WebDAV (Nextcloud, ownCloud…) » (`archives_storage_webdav`)

Storage provider for **14 Archivage** (extension point `storage_providers`): new files of an entity are
written to WebDAV (Nextcloud, ownCloud…) once the archivist selects it in **Archivage → Stockage** and the connection test passes.

Any WebDAV server: Nextcloud, ownCloud, Seafile, SharePoint on-premises. Example base URL for Nextcloud: `https://cloud.example.org/remote.php/dav/files/omni/Archives`. Use an application password. Missing folders are created (MKCOL).

- Credentials are encrypted in the database (`OMNI_SECRETS_KEY`) and never returned by the API.
- Each version remembers its provider: switching provider later never breaks reading older files.
- Python requirement: `requests`.
- Tests: `pytest addons/archives_storage_webdav` (simulated API, no real account needed).
