def invite(account, actor=None) -> None:
    account.status = "invited"
    account.save(update_fields=["status", "updated_at"])
