def validate_ballot(ballot) -> None:
    if ballot.ends_at <= ballot.starts_at:
        raise ValueError("Le scrutin doit se terminer après son ouverture.")
