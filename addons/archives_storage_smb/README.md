# Add-on « NAS / partage réseau (SMB) » (`archives_storage_smb`)

Storage provider for the core storage spaces (**Settings → Storage spaces**) and module 14: files go to a
NAS (Synology, QNAP, TrueNAS, Asustor…) or a Windows share over SMB 2/3.

- Settings: `server` (name or IP), `share`, `folder` (default `Omni`), `username`, `password`, `domain`
  (optional), `port` (445), `encrypt` (SMB 3 encryption, recommended outside a trusted LAN).
- Create a dedicated account on the NAS with read/write rights on the share only.
- Several NAS: add one space per NAS, then on the main space choose the other NAS under **Copies** (redundancy,
  see `omni/storage/replication.py`).
- Credentials are encrypted in the database and never returned by the API.
- Python requirement: `smbprotocol`. Tests: `pytest addons/archives_storage_smb` (simulated client).

A NAS can also be reached over WebDAV (Synology « WebDAV Server », QNAP WebDAV) with the WebDAV add-on, or
over S3 (MinIO, QuObjects) with the S3 add-on.
