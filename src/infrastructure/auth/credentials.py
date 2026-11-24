import hashlib
import hmac
import os
from contextvars import ContextVar
from dataclasses import dataclass

JOB_TOKEN_PREFIX = "ikj_"
SERVICE_KEY_PREFIX = "iks_"

@dataclass(frozen=True)
class Credential:
    kind: str
    backend_token: str | None
    label: str | None = None

current_credential: ContextVar[Credential | None] = ContextVar("current_credential", default=None)

def _load_service_key_hashes():
    raw = os.getenv("MCP_SERVICE_KEY_HASHES", "")
    hashes = {}
    for entry in raw.split(","):
        entry = entry.strip()
        if ":" in entry:
            label, digest = entry.split(":", 1)
            hashes[label] = digest.lower()
    return hashes

def _match_service_key(key):
    digest = hashlib.sha256(key.encode()).hexdigest()
    for label, expected in _load_service_key_hashes().items():
        if hmac.compare_digest(digest, expected):
            return label
    return None

class InvalidCredential(Exception):
    pass

_oauth_bridge_lookup = None

def set_oauth_bridge_lookup(lookup):
    global _oauth_bridge_lookup
    _oauth_bridge_lookup = lookup

def resolve_credential(request):
    if request is None:
        return None

    header = request.headers.get("authorization", "")
    if not header:
        return None

    scheme, _, value = header.partition(" ")
    value = value.strip()
    if scheme.lower() != "bearer" or not value:
        raise InvalidCredential("Malformed Authorization header")

    if value.startswith(JOB_TOKEN_PREFIX):
        return Credential(kind="job_token", backend_token=value)

    if value.startswith(SERVICE_KEY_PREFIX):
        label = _match_service_key(value)
        if label is None:
            raise InvalidCredential("Unknown service key")
        return Credential(kind="service_key", backend_token=None, label=label)

    if _oauth_bridge_lookup is not None:
        found = _oauth_bridge_lookup(value)
        if found:
            bridge, subject = found
            return Credential(kind="oauth", backend_token=bridge, label=subject)

    raise InvalidCredential("Unknown credential type")
