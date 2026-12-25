"""Add-on historical_archives_viewer — the digitizations of a unit read page by page (module 136).

- One viewer for the reading room staff and, when the portal add-on is open, for the public: the unit's files in
  order (access copies first, as the portal serves them), thumbnails, page n of N, the units before and after.
- Scans kept in TIFF or other formats a browser cannot show are turned into JPEG on the fly, at the width asked
  (bounded), optionally with a watermark on the public side; PDF, sound and video are read as they are.
- The same access rules decide: closed units need the derogation right inside, and stay invisible outside.
- Each page read is noted (`Consultation`): the most consulted units come out on the staff screen.
"""
from omni.apps import OmniModuleConfig


class HistoricalArchivesViewerConfig(OmniModuleConfig):
    default = True
    name = "addons.historical_archives_viewer"
    label = "omni_historical_archives_viewer"
    verbose_name = "Historical archives viewer"
