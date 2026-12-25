from omni.apps import OmniModuleConfig


class StatisticsScheduleConfig(OmniModuleConfig):
    default = True
    name = "addons.statistics_schedule"
    label = "omni_statistics_schedule"
    verbose_name = "Scheduled statistics by email"
