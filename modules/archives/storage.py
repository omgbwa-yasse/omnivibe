"""Storage of the archives. The providers live in the core (omni.storage); this module keeps the former
import path for the provider add-ons, and adds the archives' own choice of provider.

New files go to the core space assigned to the archives (application `archives`) when there is one,
else to the entity's active `StorageConfig` (former per-module setting), else to the local disk.
A version remembers where it is (`provider`: a provider name or `space:<id>`)."""
from __future__ import annotations

from omni.storage import (  # noqa: F401  (former import path of the provider add-ons)
    REGISTRY,
    FieldSpec,
    LocalProvider,
    StorageError,
    StorageProvider,
    build,
    from_ref,
    register,
    space_ref,
)


def for_entity_ref(entity_id: int) -> tuple[str, StorageProvider]:
    """(reference to keep on the version, provider) for new files of the entity."""
    from omni.core.models import StorageAssignment

    from .models import StorageConfig
    if StorageAssignment.objects.filter(entity_id=entity_id, app="archives", space__is_active=True).exists():
        from omni.storage import for_app
        space, provider = for_app(entity_id, "archives")
        return space_ref(space), provider
    config = StorageConfig.objects.filter(entity_id=entity_id, is_active=True).first()
    if config:
        return config.provider, config.provider_instance()
    return LocalProvider.name, build(LocalProvider.name)


def for_entity(entity_id: int) -> StorageProvider:
    """The provider new files of the entity go to."""
    return for_entity_ref(entity_id)[1]


def for_version(version) -> StorageProvider:
    """The provider that holds an existing version (may differ from the entity's current one)."""
    from .models import StorageConfig
    if version.provider == LocalProvider.name:
        return build(LocalProvider.name)
    if version.provider.startswith("space:"):
        return from_ref(version.provider, version.document.entity_id)
    config = StorageConfig.objects.filter(entity_id=version.document.entity_id, provider=version.provider).first()
    if config is None:
        raise StorageError(f"No configuration left for provider “{version.provider}”.")
    return config.provider_instance()
