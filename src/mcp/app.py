import json
import logging
import time

from mcp.server.fastmcp import FastMCP
from mcp.types import TextContent

from src.infrastructure.auth.credentials import (
    InvalidCredential,
    current_credential,
    resolve_credential,
    set_oauth_bridge_lookup,
)
from src.infrastructure.auth.oauth_provider import build_oauth, oauth_enabled, register_login_routes
from src.infrastructure.config.settings.settings import load_settings
from src.mcp.audit import log_tool_call

logger = logging.getLogger(__name__)


class SafeFastMCP(FastMCP):
    def _current_request(self):
        try:
            return self.get_context().request_context.request
        except ValueError:
            return None

    async def call_tool(self, name, arguments):
        arguments = arguments or {}
        started_at = time.perf_counter()
        request = self._current_request()

        try:
            credential = resolve_credential(request)
        except InvalidCredential as e:
            log_tool_call(name, arguments, request, None, started_at, "rejected", "InvalidCredential")
            return [TextContent(type="text", text=json.dumps({"ok": False, "error": "unauthorized", "message": str(e)}))]

        ctx_token = current_credential.set(credential)
        try:
            result = await super().call_tool(name, arguments)
            log_tool_call(name, arguments, request, credential, started_at, "ok")
            return result
        except Exception as e:
            log_tool_call(name, arguments, request, credential, started_at, "error", type(e.__cause__ or e).__name__)
            logger.error("Tool failed: %s", name, exc_info=True)
            known = sorted(t.name for t in self._tool_manager.list_tools())
            return [TextContent(type="text", text=json.dumps({
                "ok": False,
                "error": type(e).__name__,
                "message": str(e),
                "available_tools": known,
            }))]
        finally:
            current_credential.reset(ctx_token)


settings = load_settings()

oauth_kwargs = {}
oauth_provider = None
if oauth_enabled():
    oauth_provider, auth_settings = build_oauth(settings.backend.base_url)
    oauth_kwargs = {"auth_server_provider": oauth_provider, "auth": auth_settings}
    set_oauth_bridge_lookup(oauth_provider.bridge_for_access_token)

mcp = SafeFastMCP(
    name=settings.mcp.name,
    host=settings.mcp.host,
    port=settings.mcp.port,
    stateless_http=True,
    json_response=True,
    **oauth_kwargs,
)

if oauth_provider is not None:
    register_login_routes(mcp, oauth_provider)
