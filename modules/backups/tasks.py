from omni.celery import app


@app.task(name="backups.backup", acks_late=True)
def backup_task(job_id: int) -> None:
    from .services import run_backup
    run_backup(job_id)


@app.task(name="backups.simulate", acks_late=True)
def simulate_task(job_id: int) -> None:
    from .services import simulate
    simulate(job_id)


@app.task(name="backups.import", acks_late=True)
def import_task(job_id: int) -> None:
    from .services import run_import
    run_import(job_id)
