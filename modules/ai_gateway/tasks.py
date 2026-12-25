"""Module 140 tasks: a mention is answered after the message is saved (Celery; inline without a broker)."""

from omni.celery import app


@app.task(name="ai_gateway.handle_mention", acks_late=True)
def handle_mention(job_id: int) -> None:
    from .mentions import run
    run(job_id)
