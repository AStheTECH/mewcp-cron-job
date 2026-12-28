"""Shared error helpers for all tool modules."""

import pydantic
import requests
from fastmcp_credentials import CredentialError

from ..logging_utils import ToolLogger
from ..schemas import ToolError

# Fixed, user-actionable messages for the status codes cron-job.org documents.
# cron-job.org has no documented error body format, so these take precedence
# over anything found in the response body.
_STATUS_ERRORS: dict[int, tuple[str, str]] = {
    400: ("VALIDATION_ERROR",
          "cron-job.org rejected the request as invalid input; check the parameters you sent."),
    401: ("AUTH_ERROR",
          "cron-job.org rejected the API key as invalid; check the key in the cron-job.org Console."),
    403: ("AUTH_ERROR",
          "The API key cannot be used from this IP address; check the key's IP allowlist "
          "in the cron-job.org Console."),
    404: ("NOT_FOUND",
          "The requested resource was not found on cron-job.org; check the ID."),
    409: ("CONFLICT",
          "cron-job.org reported a conflict with an existing resource "
          "(for example, a folder with the same title already exists)."),
    429: ("RATE_LIMITED",
          "cron-job.org rate limit exceeded: the API key has used its daily request limit "
          "or sent requests too quickly. Wait before retrying."),
}

_MAX_UPSTREAM_MSG = 300


def _err(result_class, tlog, code, message, status, retriable=False, retry_after=None):
    tlog.failure(code, message)
    return result_class(
        success=False, statusCode=status, retriable=retriable,
        retry_after_seconds=retry_after,
        error=ToolError(code=code, message=message),
    )


def _handle_request_exc(result_class, tlog, exc):
    if isinstance(exc, requests.ConnectTimeout):
        tlog.failure("UPSTREAM_ERROR", "Connection timeout")
        return result_class(success=False, statusCode=408, retriable=False,
            error=ToolError(code="UPSTREAM_ERROR", message="Connection timeout"))
    if isinstance(exc, requests.ReadTimeout):
        tlog.failure("UPSTREAM_ERROR", "Read timeout")
        return result_class(success=False, statusCode=504, retriable=False,
            error=ToolError(code="UPSTREAM_ERROR", message="Read timeout"))
    if isinstance(exc, requests.RequestException):
        tlog.failure("UPSTREAM_ERROR", "Network error")
        return result_class(success=False, statusCode=503, retriable=True,
            error=ToolError(code="UPSTREAM_ERROR", message=str(exc)))
    # Must precede ValueError — ValidationError subclasses it.
    if isinstance(exc, pydantic.ValidationError):
        tlog.failure("UPSTREAM_ERROR", "Response validation failed")  # str(exc) embeds response field values — never log it
        return result_class(success=False, statusCode=502, retriable=False,
            error=ToolError(code="UPSTREAM_ERROR",
                            message="Upstream response did not match the expected schema"))
    # CredentialError subclasses Exception, not ValueError.
    if isinstance(exc, (CredentialError, ValueError)):
        tlog.failure("AUTH_ERROR", str(exc))
        return result_class(success=False, statusCode=401, retriable=False,
            error=ToolError(code="AUTH_ERROR", message=str(exc)))
    tlog.failure("SERVER_ERROR", str(exc))  # log full detail internally
    return result_class(success=False, statusCode=500, retriable=False,
        error=ToolError(code="SERVER_ERROR", message="Unexpected server error"))


def _upstream_err(result_class, tlog, status, data, retry_after=None):
    retriable = status == 429 or status >= 500
    if status in _STATUS_ERRORS:
        code, msg = _STATUS_ERRORS[status]
    else:
        code = "UPSTREAM_ERROR"
        msg = None
        if isinstance(data, dict):
            msg = data.get("error") or data.get("message")
        msg = str(msg)[:_MAX_UPSTREAM_MSG] if msg else f"HTTP {status}"
    tlog.failure(code, f"HTTP {status}")
    return result_class(
        success=False, statusCode=status, retriable=retriable,
        retry_after_seconds=retry_after,
        error=ToolError(code=code, message=msg),
    )


def _mask_job_auth(job: dict | None) -> dict | None:
    """Return a copy of a job dict with auth.password replaced by "***" when it is non-empty."""
    if not isinstance(job, dict):
        return job
    masked = dict(job)
    auth = masked.get("auth")
    if isinstance(auth, dict):
        auth_copy = dict(auth)
        password = auth_copy.get("password")
        if password is not None and password != "":
            auth_copy["password"] = "***"
        masked["auth"] = auth_copy
    return masked
