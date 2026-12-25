# Add-on « Microsoft OneDrive / SharePoint » (`archives_storage_onedrive`)

Storage provider for **14 Archivage** (extension point `storage_providers`): new files of an entity are
written to Microsoft OneDrive / SharePoint once the archivist selects it in **Archivage → Stockage** and the connection test passes.

Microsoft Graph, app-only (client credentials). Register an app in Microsoft Entra ID, grant the application permission `Files.ReadWrite.All` (or `Sites.Selected` limited to one site), admin consent, then give the tenant id, client id, client secret and the **drive id** of the OneDrive or SharePoint library. Files above 4 MB use an upload session (chunks of 3.2 MB).

- Credentials are encrypted in the database (`OMNI_SECRETS_KEY`) and never returned by the API.
- Each version remembers its provider: switching provider later never breaks reading older files.
- Python requirement: `requests`.
- Tests: `pytest addons/archives_storage_onedrive` (simulated API, no real account needed).
