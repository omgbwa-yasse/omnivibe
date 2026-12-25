from omni.apps import OmniModuleConfig


class ProjectsTimesheetBillingConfig(OmniModuleConfig):
    default = True
    name = "addons.projects_timesheet_billing"
    label = "omni_projects_timesheet_billing"
    verbose_name = "Project timesheets billed to the client"
