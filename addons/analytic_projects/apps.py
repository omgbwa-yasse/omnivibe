from omni.apps import OmniModuleConfig


class AnalyticProjectsConfig(OmniModuleConfig):
    default = True
    name = "addons.analytic_projects"
    label = "omni_analytic_projects"
    verbose_name = "Projects as analytic sections"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        bus.subscribe("project.created", s.on_project)
        bus.subscribe("project.closed", s.on_project)
        bus.subscribe("project.cancelled", s.on_project)
        bus.subscribe("journal_entry.posted", s.on_entry_posted)
