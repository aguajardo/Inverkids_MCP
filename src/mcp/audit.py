import logging
import time

audit_logger = logging.getLogger("mcp.audit")


def request_meta(request):
    if request is None:
        return {"client_ip": None, "user_agent": None}

    headers = request.headers
    ip = headers.get("cf-connecting-ip")
    if not ip:
        forwarded = headers.get("x-forwarded-for", "")
        ip = forwarded.split(",")[0].strip() or None
    if not ip and request.client:
        ip = request.client.host

    return {"client_ip": ip, "user_agent": headers.get("user-agent")}


def credential_kind(credential, arguments):
    if credential is not None:
        return credential.kind
    if arguments.get("token"):
        return "token_arg"
    return "default_account"


def log_tool_call(tool, arguments, request, credential, started_at, status, error_type=None):
    audit_logger.info(
        "tool_call",
        extra={
            "event": "tool_call",
            "tool": tool,
            "arg_keys": sorted(arguments.keys()),
            "credential": "invalid" if status == "rejected" else credential_kind(credential, arguments),
            "credential_label": credential.label if credential else None,
            "status": status,
            "error_type": error_type,
            "duration_ms": round((time.perf_counter() - started_at) * 1000),
            **request_meta(request),
        },
    )
