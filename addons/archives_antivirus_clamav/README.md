# Add-on « Antivirus ClamAV » (`archives_antivirus_clamav`)

Every file filed in **14 Archivage** (deposit, new version, mail attachment) is scanned by ClamAV before it is
stored (extension point `file_scanners`). An infected file is refused with the virus name.

## Setup

1. Run the ClamAV daemon, e.g. `docker run -d -p 3310:3310 clamav/clamav` (keep signatures updated: freshclam).
2. Set `OMNI_CLAMAV_HOST` (and `OMNI_CLAMAV_PORT` if not 3310) in `.env`, restart Django.

Scanning starts only when `OMNI_CLAMAV_HOST` is set. From then on the archives checklist shows an
**Antivirus** item; if clamd stops answering, uploads are **refused** (fail closed) until it is back, unless
`OMNI_SCAN_FAIL_OPEN=1`.

Protocol: clamd `INSTREAM` over TCP, implemented without extra dependency. Tests run against a simulated clamd
(`pytest addons/archives_antivirus_clamav`), including the EICAR test signature.
