"""Add-on connectors — the shared brick of the links to outside services.

A connector (`Connector`) belongs to an add-on; it lists its providers (`Provider`), the demo one first. The
provider of an entity is the add-on's setting `provider`. `call()` runs one exchange and notes it in
`ConnectorCall` (never the keys). `/connectors` shows every connector of the entity, its missing keys (names
only) and a « Tester » button.
"""
