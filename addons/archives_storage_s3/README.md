# Add-on « Amazon S3 / S3-compatible storage » (`archives_storage_s3`)

Storage provider for **14 Archivage** (extension point `storage_providers`): new files of an entity are
written to Amazon S3 / S3-compatible storage once the archivist selects it in **Archivage → Stockage** and the connection test passes.

Works with AWS S3 and S3-compatible services (MinIO, Wasabi, Scaleway, OVHcloud, Backblaze B2): leave *endpoint_url* blank for AWS, set it for the others. Server-side encryption `AES256` by default. Give the access key a policy limited to `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject` on the bucket.

- Credentials are encrypted in the database (`OMNI_SECRETS_KEY`) and never returned by the API.
- Each version remembers its provider: switching provider later never breaks reading older files.
- Python requirement: `boto3`.
- Tests: `pytest addons/archives_storage_s3` (simulated API, no real account needed).
