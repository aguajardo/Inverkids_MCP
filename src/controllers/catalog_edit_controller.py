from typing import Any

from src.infrastructure.config.constants.endpoint_constants import (
    MCP_CATALOG_CHANGE_APPLY,
    MCP_CATALOG_CHANGE_PREVIEW,
    MCP_CATALOG_CHANGE_ROLLBACK,
    MCP_CATALOG_CHANGES_MINE,
)
from src.infrastructure.http.backend_client import BackendClient


def _change_payload(
    *,
    operation: str,
    resource_type: str,
    changes: dict[str, Any] | None = None,
    id: str | None = None,
    white_label: str | None = None,
    level: str | None = None,
    module_number: int | None = None,
    topic_number: int | None = None,
    number: int | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"operation": operation, "resource_type": resource_type}
    optional = {
        "changes": changes,
        "id": id,
        "white_label": white_label,
        "level": level,
        "module_number": module_number,
        "topic_number": topic_number,
        "number": number,
    }
    payload.update({key: value for key, value in optional.items() if value is not None})
    return payload


def preview_catalog_change(*, backend_client: BackendClient, **fields: Any):
    return backend_client.post(MCP_CATALOG_CHANGE_PREVIEW, json=_change_payload(**fields))


def apply_catalog_change(*, backend_client: BackendClient, **fields: Any):
    return backend_client.post(MCP_CATALOG_CHANGE_APPLY, json=_change_payload(**fields))


def list_my_catalog_changes(*, backend_client: BackendClient, white_label: str | None = None, limit: int = 20):
    params: dict[str, Any] = {"limit": limit}
    if white_label:
        params["white_label"] = white_label
    return backend_client.get(MCP_CATALOG_CHANGES_MINE, params=params)


def rollback_catalog_change(*, backend_client: BackendClient, revision_id: str):
    return backend_client.post(MCP_CATALOG_CHANGE_ROLLBACK, json={"revision_id": revision_id})
