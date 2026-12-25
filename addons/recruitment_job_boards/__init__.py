"""Add-on recruitment_job_boards — a public careers page and the job boards' feed for module 132.

- Careers page `/careers/<entity>`: the published, external openings whose deadline has not passed; anyone
  applies with a CV, after accepting the privacy notice (consent kept by the module, retention P04).
- Each job board (`JobBoard`) reads a private XML feed in the Indeed format (also read by Jooble, Talent.com,
  Adzuna, Emploi.cm-type aggregators); the apply link carries the board, so the application keeps its source.
- The application enters the opening's first stage through the module's own rules (open opening, deadline,
  no second open application), then the recruiter is told.
"""
from omni.apps import OmniModuleConfig


class RecruitmentJobBoardsConfig(OmniModuleConfig):
    default = True
    name = "addons.recruitment_job_boards"
    label = "omni_recruitment_job_boards"
    verbose_name = "Recruitment job boards"

    def ready(self):
        super().ready()
        from . import services
        services.register()
