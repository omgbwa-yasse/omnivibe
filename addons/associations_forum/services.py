def close_topic(topic, actor=None) -> None:
    topic.status = "closed"
    topic.save(update_fields=["status", "updated_at"])
