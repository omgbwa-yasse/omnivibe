# Add-on « Box » (`archives_storage_box`)

Storage provider for **14 Archivage** (extension point `storage_providers`): new files of an entity are
written to Box once the archivist selects it in **Archivage → Stockage** and the connection test passes.

Box Platform app with *Server Authentication (Client Credentials Grant)* and *Write all files and folders*, authorized by the Box admin. Collaborate the app's service account on the target folder and give its folder id (0 = the service account's root).

- Credentials are encrypted in the database (`OMNI_SECRETS_KEY`) and never returned by the API.
- Each version remembers its provider: switching provider later never breaks reading older files.
- Python requirement: `requests`.
- Tests: `pytest addons/archives_storage_box` (simulated API, no real account needed).
