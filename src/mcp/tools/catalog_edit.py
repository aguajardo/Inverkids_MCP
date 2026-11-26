from typing import Any

from src.mcp.app import mcp
from src.mcp.handlers.catalog_edit_handlers import (
    apply_catalog_change_handler,
    list_my_catalog_changes_handler,
    preview_catalog_change_handler,
    rollback_catalog_change_handler,
)

CHANGE_RULES = (
    " Only two authorized catalog editors can use this; anyone else gets an authentication/authorization error."
    " Changes are saved as DRAFTS: students do not see them until someone publishes the label from the CMS"
    " (publishing, deleting, qr codes, relations, renumbering and moving labels are NOT available here)."
    " Parameters:"
    " - operation: 'create' or 'edit'"
    " - resource_type: module | topic | activity | text | book | game | video"
    " - changes: object with only the fields to change. Editable fields per type:"
    " module: name, card, cover, color, material_locked;"
    " topic: name, eval, diag, topic_icon, material_locked;"
    " activity: name, activity_type, extra, material_locked, activity_content, conditional_events, home, entry, first;"
    " text: name, text_type, text_content, home, entry, first;"
    " book: name, book_content, library_id, home, entry, first;"
    " game: name, game_content, home, entry, first;"
    " video: name, video_content, library_id, home, entry, first."
    " 'name' is merged per language (sending only 'es' keeps 'en'); every other field REPLACES the whole value,"
    " so for content fields read the current record first (e.g. get_activity_detail) and send the complete edited value."
    " - id: internal id of the record (edit only)"
    " - white_label, level, module_number, topic_number, number: location of the new record (create only;"
    " module needs white_label+level+number, topic adds module_number, other types add topic_number)."
    " The label must already exist."
)


@mcp.tool(
    name="preview_catalog_change",
    description=(
        "Dry run of a catalog create/edit: validates everything and returns the before/after diff WITHOUT saving."
        " Always call this first, show the diff to the user and wait for explicit confirmation before"
        " apply_catalog_change."
        + CHANGE_RULES
    ),
)
def preview_catalog_change(
    operation: str,
    resource_type: str,
    changes: dict[str, Any] | None = None,
    id: str | None = None,
    white_label: str | None = None,
    level: str | None = None,
    module_number: int | None = None,
    topic_number: int | None = None,
    number: int | None = None,
):
    return preview_catalog_change_handler(
        operation=operation,
        resource_type=resource_type,
        changes=changes,
        id=id,
        white_label=white_label,
        level=level,
        module_number=module_number,
        topic_number=topic_number,
        number=number,
    )


@mcp.tool(
    name="apply_catalog_change",
    description=(
        "Saves a catalog create/edit as a draft, with the same arguments as preview_catalog_change."
        " Call it only after the user confirmed the preview. Returns revision_id, which is what"
        " rollback_catalog_change needs to undo the change."
        + CHANGE_RULES
    ),
)
def apply_catalog_change(
    operation: str,
    resource_type: str,
    changes: dict[str, Any] | None = None,
    id: str | None = None,
    white_label: str | None = None,
    level: str | None = None,
    module_number: int | None = None,
    topic_number: int | None = None,
    number: int | None = None,
):
    return apply_catalog_change_handler(
        operation=operation,
        resource_type=resource_type,
        changes=changes,
        id=id,
        white_label=white_label,
        level=level,
        module_number=module_number,
        topic_number=topic_number,
        number=number,
    )


@mcp.tool(
    name="list_my_catalog_changes",
    description=(
        "Lists the catalog changes the current editor made through this MCP, newest first, with revision_id,"
        " fields changed and whether each was already rolled back. Only for authorized catalog editors."
        " Parameters:"
        " - white_label: filter by label (optional)"
        " - limit: maximum results, 1-50 (default: 20)"
    ),
)
def list_my_catalog_changes(white_label: str | None = None, limit: int = 20):
    return list_my_catalog_changes_handler(white_label=white_label, limit=limit)


@mcp.tool(
    name="rollback_catalog_change",
    description=(
        "Undoes one change made through this MCP: an edit gets its previous values back, a create removes the"
        " new record. Refused with a conflict if the record changed afterwards (roll back newer changes first,"
        " newest to oldest). Confirm with the user before calling. The rollback is also a draft until the label"
        " is published. Only for authorized catalog editors."
        " Parameters:"
        " - revision_id: from apply_catalog_change or list_my_catalog_changes"
    ),
)
def rollback_catalog_change(revision_id: str):
    return rollback_catalog_change_handler(revision_id=revision_id)
