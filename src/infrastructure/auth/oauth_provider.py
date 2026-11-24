import asyncio
import html
import json
import logging
import os
import time

import requests
from pydantic import AnyHttpUrl
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse

from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    RefreshToken,
    TokenError,
    construct_redirect_uri,
)
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

from src.infrastructure.auth.credentials import JOB_TOKEN_PREFIX, SERVICE_KEY_PREFIX, _match_service_key
from src.infrastructure.auth.oauth_store import OAuthStore

logger = logging.getLogger(__name__)

CLIENT_SCOPE = "mcp offline_access"
MAX_LOGIN_ATTEMPTS = 5


def oauth_enabled() -> bool:
    return os.getenv("MCP_AUTH_MODE", "off").strip().lower() == "oauth"


def _parse_clients(raw: str) -> dict[str, list[str]]:
    clients = {}
    for entry in raw.split(";"):
        entry = entry.strip()
        if "=" not in entry:
            continue
        client_id, uris = entry.split("=", 1)
        redirect_uris = [u for u in uris.split() if u]
        if client_id.strip() and redirect_uris:
            clients[client_id.strip()] = redirect_uris
    return clients


class InverkidsOAuthProvider:
    def __init__(self, store: OAuthStore, public_url: str, backend_base_url: str, login_secret: str, access_ttl: int):
        self.store = store
        self.public_url = public_url.rstrip("/")
        self.backend_base_url = backend_base_url.rstrip("/")
        self.login_secret = login_secret
        self.access_ttl = access_ttl

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        data = self.store.get_client(client_id)
        return OAuthClientInformationFull.model_validate(data) if data else None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        raise NotImplementedError("Dynamic client registration is disabled")

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        request_id = self.store.create_pending(client.client_id, params.model_dump(mode="json"))
        return f"{self.public_url}/oauth/login?request_id={request_id}"

    async def load_authorization_code(self, client: OAuthClientInformationFull, authorization_code: str):
        record = self.store.get_code(authorization_code)
        if not record or record["client_id"] != client.client_id:
            return None
        data = record["data"]
        return AuthorizationCode(code=authorization_code, client_id=client.client_id, **data)

    async def exchange_authorization_code(self, client, authorization_code: AuthorizationCode) -> OAuthToken:
        record = self.store.get_code(authorization_code.code)
        if not record or not self.store.delete_code(authorization_code.code):
            raise TokenError("invalid_grant", "authorization code already used or expired")
        access, refresh, expires_in = self.store.issue_tokens(
            client_id=client.client_id,
            scopes=authorization_code.scopes,
            resource=authorization_code.resource,
            subject=authorization_code.subject,
            bridge=record["bridge"],
            access_ttl=self.access_ttl,
            refresh_expires_at=record["bridge_expires_at"],
        )
        return OAuthToken(
            access_token=access,
            expires_in=expires_in,
            refresh_token=refresh,
            scope=" ".join(authorization_code.scopes) or None,
        )

    async def load_refresh_token(self, client, refresh_token: str) -> RefreshToken | None:
        record = self.store.get_refresh(refresh_token)
        if not record or record["client_id"] != client.client_id:
            return None
        return RefreshToken(
            token=refresh_token,
            client_id=record["client_id"],
            scopes=json.loads(record["scopes"]),
            expires_at=int(record["expires_at"]),
            resource=record["resource"],
            subject=record["subject"],
        )

    async def exchange_refresh_token(self, client, refresh_token: RefreshToken, scopes: list[str]) -> OAuthToken:
        record = self.store.get_refresh(refresh_token.token)
        if not record:
            raise TokenError("invalid_grant", "refresh token expired or revoked")
        self.store.delete_refresh_family(refresh_token.token)
        granted = scopes or refresh_token.scopes
        access, refresh, expires_in = self.store.issue_tokens(
            client_id=client.client_id,
            scopes=granted,
            resource=refresh_token.resource,
            subject=refresh_token.subject,
            bridge=record["bridge"],
            access_ttl=self.access_ttl,
            refresh_expires_at=record["expires_at"],
        )
        return OAuthToken(access_token=access, expires_in=expires_in, refresh_token=refresh, scope=" ".join(granted) or None)

    async def load_access_token(self, token: str) -> AccessToken | None:
        if token.startswith(SERVICE_KEY_PREFIX):
            label = _match_service_key(token)
            return AccessToken(token=token, client_id=f"service:{label}", scopes=[]) if label else None
        if token.startswith(JOB_TOKEN_PREFIX):
            return AccessToken(token=token, client_id="job", scopes=[])
        record = self.store.get_access(token)
        if not record:
            return None
        return AccessToken(
            token=token,
            client_id=record["client_id"],
            scopes=json.loads(record["scopes"]),
            expires_at=int(record["expires_at"]),
            resource=record["resource"],
            subject=record["subject"],
        )

    async def revoke_token(self, token) -> None:
        if isinstance(token, RefreshToken):
            self.store.delete_refresh_family(token.token)
        else:
            self.store.delete_access(token.token)

    def bridge_for_access_token(self, token: str):
        record = self.store.get_access(token)
        return (record["bridge"], record["subject"]) if record else None

    def rails_login(self, enrollment_id: str, password: str):
        response = requests.post(
            f"{self.backend_base_url}/api/mcp/oauth_login",
            json={"enrollment_id": enrollment_id, "password": password},
            headers={"X-MCP-Login-Secret": self.login_secret},
            timeout=15,
        )
        if response.status_code != 200:
            return None
        return response.json()


def _login_page(request_id: str, error: str | None = None, status_code: int = 200) -> HTMLResponse:
    error_html = f'<p class="error">{html.escape(error)}</p>' if error else ""
    body = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Inverkids · Iniciar sesión</title>
<style>
body{{font-family:system-ui,sans-serif;background:#f4f6fb;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0}}
form{{background:#fff;padding:32px;border-radius:12px;box-shadow:0 4px 20px rgba(0,0,0,.08);width:min(360px,90vw)}}
h1{{font-size:20px;margin:0 0 4px}} p.sub{{color:#666;margin:0 0 20px;font-size:14px}}
label{{display:block;font-size:14px;margin:12px 0 4px}} input{{width:100%;padding:10px;border:1px solid #ccd;border-radius:8px;box-sizing:border-box}}
button{{margin-top:20px;width:100%;padding:12px;border:0;border-radius:8px;background:#3b5bdb;color:#fff;font-size:15px;cursor:pointer}}
.error{{color:#c92a2a;font-size:14px}}
</style></head><body>
<form method="post" action="/oauth/login">
<h1>Inverkids</h1><p class="sub">Conectar Edumetrics con tu cuenta de administrador</p>
{error_html}
<input type="hidden" name="request_id" value="{html.escape(request_id)}">
<label for="enrollment_id">Matrícula</label><input id="enrollment_id" name="enrollment_id" autocomplete="username" required>
<label for="password">Contraseña</label><input id="password" name="password" type="password" autocomplete="current-password" required>
<button type="submit">Iniciar sesión</button>
</form></body></html>"""
    return HTMLResponse(body, status_code=status_code, headers={"Cache-Control": "no-store"})


def register_login_routes(mcp, provider: InverkidsOAuthProvider):
    @mcp.custom_route("/oauth/login", methods=["GET", "POST"])
    async def oauth_login(request: Request):
        if request.method == "GET":
            request_id = request.query_params.get("request_id", "")
            if not provider.store.get_pending(request_id):
                return HTMLResponse("La solicitud expiró. Vuelve a conectar desde tu cliente.", status_code=400)
            return _login_page(request_id)

        form = await request.form()
        request_id = str(form.get("request_id", ""))
        pending = provider.store.get_pending(request_id)
        if not pending:
            return HTMLResponse("La solicitud expiró. Vuelve a conectar desde tu cliente.", status_code=400)

        enrollment_id = str(form.get("enrollment_id", "")).strip()
        password = str(form.get("password", "")).strip()
        try:
            result = await asyncio.to_thread(provider.rails_login, enrollment_id, password)
        except requests.RequestException:
            logger.error("OAuth login: backend unreachable")
            return _login_page(request_id, "No se pudo validar en este momento. Intenta de nuevo.", 503)

        if not result or not result.get("bridge_token"):
            provider.store.add_pending_attempt(request_id)
            if pending["attempts"] + 1 >= MAX_LOGIN_ATTEMPTS:
                provider.store.delete_pending(request_id)
                return HTMLResponse("Demasiados intentos. Vuelve a conectar desde tu cliente.", status_code=429)
            return _login_page(request_id, "Matrícula o contraseña inválidas.", 401)

        params = pending["params"]
        code_data = {
            "scopes": params.get("scopes") or [],
            "expires_at": time.time() + 300,
            "code_challenge": params["code_challenge"],
            "redirect_uri": params["redirect_uri"],
            "redirect_uri_provided_explicitly": params["redirect_uri_provided_explicitly"],
            "resource": params.get("resource"),
            "subject": str(result.get("user_id")),
        }
        code = provider.store.create_code(
            client_id=pending["client_id"],
            data=code_data,
            bridge=result["bridge_token"],
            bridge_expires_at=time.time() + int(result.get("expires_in") or 0),
        )
        provider.store.delete_pending(request_id)
        logger.info("OAuth login ok", extra={"oauth_client": pending["client_id"], "subject": code_data["subject"]})
        return RedirectResponse(construct_redirect_uri(params["redirect_uri"], code=code, state=params.get("state")), status_code=302)


def build_oauth(backend_base_url: str):
    public_url = os.getenv("MCP_PUBLIC_URL", "").strip().rstrip("/")
    login_secret = os.getenv("MCP_LOGIN_SECRET", "").strip()
    if not public_url or not login_secret:
        raise RuntimeError("MCP_AUTH_MODE=oauth requires MCP_PUBLIC_URL and MCP_LOGIN_SECRET")

    store = OAuthStore(os.getenv("MCP_OAUTH_DB", "data/oauth.sqlite3"))
    for client_id, redirect_uris in _parse_clients(os.getenv("MCP_OAUTH_CLIENTS", "")).items():
        store.upsert_client(client_id, {
            "client_id": client_id,
            "redirect_uris": redirect_uris,
            "token_endpoint_auth_method": "none",
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "scope": CLIENT_SCOPE,
        })

    provider = InverkidsOAuthProvider(
        store=store,
        public_url=public_url,
        backend_base_url=backend_base_url,
        login_secret=login_secret,
        access_ttl=int(os.getenv("MCP_OAUTH_ACCESS_TTL", "3600")),
    )
    auth_settings = AuthSettings(
        issuer_url=AnyHttpUrl(public_url),
        resource_server_url=AnyHttpUrl(f"{public_url}/mcp"),
        client_registration_options=ClientRegistrationOptions(enabled=False),
        revocation_options=RevocationOptions(enabled=True),
        validate_token_resource=False,
    )
    return provider, auth_settings
