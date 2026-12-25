from omni.apps import OmniModuleConfig


class AuditConfig(OmniModuleConfig):
    default = True
    name = "modules.audit"
    label = "omni_audit"
    verbose_name = "Audit and security"

    def ready(self):
        super().ready()
        from omni.core.signals import login_attempt

        from .services import record_login
        login_attempt.connect(record_login, dispatch_uid="omni_audit_login")
