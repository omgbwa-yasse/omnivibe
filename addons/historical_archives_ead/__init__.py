"""Add-on historical_archives_ead — archival standards in and out (module 136).

- OAI-PMH 2.0 repository (public, opt-in): national catalogues and aggregators harvest the units the portal
  shows (published, open, ancestors published), in Dublin Core (oai_dc) or EAD (oai_ead), by fonds (sets),
  with datestamps, deleted records and resumption tokens.
- EAD import made safe: a simulation first (codes already used, levels, creators, index terms), then the import,
  which also creates the missing creators and links the <controlaccess> terms to the index.
- EAC-CPF: a full export of a creator (other names, places, functions, mandates, relations) and the import of
  EAC-CPF records (creates or updates by recordId).
- Every import is noted in a journal (`ImportJob`), each harvest in `Harvest`.
"""
from omni.apps import OmniModuleConfig


class HistoricalArchivesEadConfig(OmniModuleConfig):
    default = True
    name = "addons.historical_archives_ead"
    label = "omni_historical_archives_ead"
    verbose_name = "Historical archives EAD / EAC / OAI-PMH"
