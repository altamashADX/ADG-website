"""Structured logging, sensitive-field redaction, and pure ASGI request correlation."""

from __future__ import annotations

import json
import logging
import re
import sys
import threading
import time
import uuid
from collections.abc import Mapping
from contextvars import ContextVar, Token
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

_request_id_var: ContextVar[str | None] = ContextVar("adx_request_id", default=None)
_http_method_var: ContextVar[str | None] = ContextVar("adx_http_method", default=None)
_http_path_var: ContextVar[str | None] = ContextVar("adx_http_path", default=None)
_organisation_id_var: ContextVar[str | None] = ContextVar("adx_organisation_id", default=None)
_actor_membership_id_var: ContextVar[str | None] = ContextVar(
    "adx_actor_membership_id", default=None
)

_SAFE_KEY_ALLOWLIST: frozenset[str] = frozenset(
    {
        "token_family_id",
        "token_version",
        "token_version_snapshot",
        "has_password",
        "password_min_length",
        "csrf_header_name",
        "jwt_issuer",
        "jwt_algorithm",
    }
)
_SENSITIVE_KEY_TOKENS: tuple[str, ...] = (
    "password",
    "passwd",
    "secret",
    "token",
    "authorization",
    "cookie",
    "private_key",
    "api_key",
    "credential",
    "set_cookie",
    "hash",
    "bearer",
    "jwt",
    "signing_key",
    "encryption_key",
    "apikey",
    "privatekey",
    "signingkey",
    "encryptionkey",
    "csrf",
)
_CAMEL_BOUNDARY_1_RE = re.compile(r"([a-z0-9])([A-Z])")
_CAMEL_BOUNDARY_2_RE = re.compile(r"([A-Z]+)([A-Z][a-z])")
_EMBEDDED_PASSWORD_HASH_RE = re.compile(
    r"\$(?:argon2(?:id|i|d)|2[aby])\$[^\s\"']+",
    re.IGNORECASE,
)
_EMBEDDED_BEARER_RE = re.compile(
    r"(?:[:=]\s*\bbearer\s+\S+|\bbearer\s+(?:[A-Za-z0-9._~+/=-]*[0-9._~+/=-][A-Za-z0-9._~+/=-]*|[A-Za-z0-9._~+/=-]{8,}))",
    re.IGNORECASE,
)
_STANDARD_RECORD_ATTRS: frozenset[str] = frozenset(
    {
        "args",
        "asctime",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "module",
        "msecs",
        "message",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "thread",
        "threadName",
        "taskName",
        "request_id",
        "http_method",
        "http_path",
        "organisation_id",
        "actor_membership_id",
    }
)

_factory_installed = False
_logging_setup_lock = threading.Lock()


@dataclass(frozen=True, slots=True)
class RequestContextTokens:
    """ContextVar reset tokens for a single request lifecycle."""

    request_id: Token[str | None]
    http_method: Token[str | None]
    http_path: Token[str | None]
    organisation_id: Token[str | None]
    actor_membership_id: Token[str | None]


def _normalize_field_name(field_name: str) -> str:
    """Normalize camelCase, kebab-case, and dotted field names to lowercase snake_case."""
    step1 = _CAMEL_BOUNDARY_2_RE.sub(r"\1_\2", field_name.strip())
    step2 = _CAMEL_BOUNDARY_1_RE.sub(r"\1_\2", step1)
    normalized = step2.lower().replace("-", "_").replace(".", "_").replace(" ", "_")
    return re.sub(r"_+", "_", normalized).strip("_")


def is_sensitive_field_name(field_name: str) -> bool:
    """Return True if a field/key name may hold secrets, tokens, cookies, or passwords."""
    lowered = _normalize_field_name(field_name)
    if lowered in _SAFE_KEY_ALLOWLIST:
        return False
    return any(marker in lowered for marker in _SENSITIVE_KEY_TOKENS)


def sanitize_log_value(value: Any, *, key_name: str | None = None) -> Any:
    """Recursively redact sensitive keys/headers/values from structured logs and metadata."""
    if key_name is not None and is_sensitive_field_name(key_name):
        return "[REDACTED]"
    if isinstance(value, Mapping):
        return {
            str(k): sanitize_log_value(v, key_name=str(k))
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [sanitize_log_value(item) for item in value]
    if isinstance(value, str):
        stripped = value.strip()
        if (
            stripped.lower().startswith("bearer ")
            or _EMBEDDED_PASSWORD_HASH_RE.search(stripped)
            or _EMBEDDED_BEARER_RE.search(stripped)
        ):
            return "[REDACTED]"
        return value
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def get_current_request_id() -> str | None:
    """Return the active correlated request ID string if inside an HTTP request."""
    return _request_id_var.get()


def bind_request_context(
    *,
    request_id: str,
    method: str,
    path: str,
) -> RequestContextTokens:
    """Bind request-scoped correlation values into contextvars."""
    return RequestContextTokens(
        request_id=_request_id_var.set(request_id),
        http_method=_http_method_var.set(method),
        http_path=_http_path_var.set(path),
        organisation_id=_organisation_id_var.set(None),
        actor_membership_id=_actor_membership_id_var.set(None),
    )


def bind_tenant_context(
    *,
    organisation_id: uuid.UUID | str,
    actor_membership_id: uuid.UUID | str,
) -> None:
    """Attach resolved tenant and actor membership IDs to the active request context."""
    _organisation_id_var.set(str(organisation_id))
    _actor_membership_id_var.set(str(actor_membership_id))


def reset_request_context(tokens: RequestContextTokens) -> None:
    """Restore all request correlation contextvars safely."""
    _actor_membership_id_var.reset(tokens.actor_membership_id)
    _organisation_id_var.reset(tokens.organisation_id)
    _http_path_var.reset(tokens.http_path)
    _http_method_var.reset(tokens.http_method)
    _request_id_var.reset(tokens.request_id)


def _install_log_record_factory() -> None:
    """Attach correlation context onto LogRecords after extra kwargs are merged."""
    global _factory_installed
    if _factory_installed:
        return
    with _logging_setup_lock:
        if _factory_installed:
            return
        orig_make_record = logging.Logger.makeRecord

        def _correlated_make_record(
            self: logging.Logger,
            name: str,
            level: int,
            fn: str,
            lno: int,
            msg: object,
            args: Any,
            exc_info: Any,
            func: str | None = None,
            extra: Mapping[str, object] | None = None,
            sinfo: str | None = None,
        ) -> logging.LogRecord:
            record = orig_make_record(
                self,
                name,
                level,
                fn,
                lno,
                msg,
                args,
                exc_info,
                func=func,
                extra=extra,
                sinfo=sinfo,
            )
            if not hasattr(record, "request_id"):
                record.request_id = _request_id_var.get()
            if not hasattr(record, "http_method"):
                record.http_method = _http_method_var.get()
            if not hasattr(record, "http_path"):
                record.http_path = _http_path_var.get()
            if not hasattr(record, "organisation_id"):
                record.organisation_id = _organisation_id_var.get()
            if not hasattr(record, "actor_membership_id"):
                record.actor_membership_id = _actor_membership_id_var.get()
            return record

        logging.Logger.makeRecord = _correlated_make_record  # type: ignore[method-assign]
        _factory_installed = True


class StructuredJsonFormatter(logging.Formatter):
    """Formats Python LogRecords as single-line sanitized JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None) or _request_id_var.get(),
            "method": getattr(record, "http_method", None) or _http_method_var.get(),
            "path": getattr(record, "http_path", None) or _http_path_var.get(),
            "organisation_id": getattr(record, "organisation_id", None)
            or _organisation_id_var.get(),
            "actor_membership_id": getattr(record, "actor_membership_id", None)
            or _actor_membership_id_var.get(),
        }

        for key, value in record.__dict__.items():
            if key in _STANDARD_RECORD_ATTRS or key.startswith("_"):
                continue
            payload[key] = sanitize_log_value(value, key_name=key)

        if record.exc_info and record.exc_info[0] is not None:
            payload["exception_type"] = record.exc_info[0].__name__

        compact = {k: v for k, v in payload.items() if v is not None}
        return json.dumps(compact, separators=(",", ":"), default=str)


def configure_logging(*, level: str = "INFO", log_format: str = "json") -> None:
    """Configure the application logger namespace cleanly without breaking pytest caplog."""
    _install_log_record_factory()
    app_logger = logging.getLogger("app")
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    app_logger.setLevel(numeric_level)

    # Preserve propagation during pytest so caplog captures app.* records intact
    app_logger.propagate = "pytest" in sys.modules

    formatter: logging.Formatter
    if log_format == "json":
        formatter = StructuredJsonFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s %(levelname)s [%(name)s] [req=%(request_id)s] %(message)s"
        )

    with _logging_setup_lock:
        existing_stream_handlers = [
            h
            for h in app_logger.handlers
            if getattr(h, "_adx_structured_handler", False)
        ]
        if existing_stream_handlers:
            for handler in existing_stream_handlers:
                handler.setLevel(numeric_level)
                handler.setFormatter(formatter)
        else:
            handler = logging.StreamHandler(sys.stdout)
            handler.setLevel(numeric_level)
            handler.setFormatter(formatter)
            setattr(handler, "_adx_structured_handler", True)
            app_logger.addHandler(handler)


def _extract_or_generate_request_uuid(headers: list[tuple[bytes, bytes]]) -> uuid.UUID:
    """Validate incoming X-Request-ID UUID or generate a fresh UUIDv4."""
    for name, value in headers:
        if name.lower() == b"x-request-id":
            try:
                candidate = value.decode("latin-1").strip()
                if candidate:
                    return uuid.UUID(candidate)
            except (UnicodeDecodeError, ValueError):
                break
            break
    return uuid.uuid4()


class RequestCorrelationMiddleware:
    """Pure ASGI middleware providing UUID request correlation and safe HTTP telemetry."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self._logger = logging.getLogger("app.http")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        _install_log_record_factory()
        raw_headers = list(scope.get("headers") or [])
        request_uuid = _extract_or_generate_request_uuid(raw_headers)
        request_id_str = str(request_uuid)
        request_id_bytes = request_id_str.encode("ascii")

        state = scope.setdefault("state", {})
        state["request_id"] = request_uuid

        method = str(scope.get("method", ""))
        path = str(scope.get("path", ""))
        tokens = bind_request_context(
            request_id=request_id_str,
            method=method,
            path=path,
        )

        captured_status: int | None = None
        start = time.perf_counter()

        async def send_wrapper(message: Message) -> None:
            nonlocal captured_status
            if message["type"] == "http.response.start":
                captured_status = int(message["status"])
                filtered_headers = [
                    (k, v)
                    for k, v in (message.get("headers") or [])
                    if k.lower() != b"x-request-id"
                ]
                filtered_headers.append((b"x-request-id", request_id_bytes))
                message = {**message, "headers": filtered_headers}
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            self._logger.error(
                "http.request.unhandled_exception",
                extra={
                    "event": "http.request.unhandled_exception",
                    "duration_ms": duration_ms,
                    "exception_type": type(exc).__name__,
                },
            )
            raise
        else:
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            status_code = captured_status if captured_status is not None else 500
            log_extra = {
                "event": "http.request.completed",
                "status_code": status_code,
                "duration_ms": duration_ms,
            }
            if status_code >= 500:
                self._logger.error("http.request.completed", extra=log_extra)
            elif status_code >= 400:
                self._logger.warning("http.request.completed", extra=log_extra)
            else:
                self._logger.info("http.request.completed", extra=log_extra)
        finally:
            reset_request_context(tokens)
