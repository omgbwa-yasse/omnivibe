"""Add-on laboratory_analyzers — the results of the analysers arrive in the requests of module 40.

- Each analyser (`Analyzer`) speaks HL7 v2 (ORU^R01) or ASTM E1394 (LIS2-A2); its own test codes are mapped to
  the codes of the catalogue.
- Messages come in three ways: posted over HTTP by the analyser's middleware (`/inbox/<id>`, private token),
  over a raw MLLP socket (`python manage.py lab_mllp_listen`), or pasted / uploaded from the screen.
- The sample number is the request number. Each value goes through the module's own rules (unit, reference range,
  flag, nothing changes after validation); the technician still marks the request « analysed » and the biologist
  validates as usual.
"""
from omni.apps import OmniModuleConfig


class LaboratoryAnalyzersConfig(OmniModuleConfig):
    default = True
    name = "addons.laboratory_analyzers"
    label = "omni_laboratory_analyzers"
    verbose_name = "Laboratory analyzers"

    def ready(self):
        super().ready()
        from . import services
        services.register()
