from typing import Any

from src.controllers import catalog_edit_controller
from src.infrastructure.decorators import with_backend_client, with_error_handling
from src.infrastructure.http.backend_client import BackendClient


@with_error_handling
@with_backend_client
def preview_catalog_change_handler(*, backend_client: BackendClient, **fields: Any):
    return catalog_edit_controller.preview_catalog_change(backend_client=backend_client, **fields)


@with_error_handling
@with_backend_client
def apply_catalog_change_handler(*, backend_client: BackendClient, **fields: Any):
    return catalog_edit_controller.apply_catalog_change(backend_client=backend_client, **fields)


@with_error_handling
@with_backend_client
def list_my_catalog_changes_handler(*, backend_client: BackendClient, white_label: str | None = None, limit: int = 20):
    return catalog_edit_controller.list_my_catalog_changes(
        backend_client=backend_client, white_label=white_label, limit=limit
    )


@with_error_handling
@with_backend_client
def rollback_catalog_change_handler(*, backend_client: BackendClient, revision_id: str):
    return catalog_edit_controller.rollback_catalog_change(backend_client=backend_client, revision_id=revision_id)
