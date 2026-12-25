"""Add-on documents_sign_qualified — RFC 3161 timestamp of the proof, and signature by a qualified provider.

- Every completed signature request gets an RFC 3161 timestamp of its journal (`journal.json`): the token
  (`horodatage.tsr`) and a readable summary (`horodatage.json`) are added to the proof ZIP.
- A pending request can instead be sent to a qualified trust service provider (`send_qualified`): the
  provider signs with its own certificates and Omni fetches the signed PDF.
"""
