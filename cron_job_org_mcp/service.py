"""Upstream API client for MewCP cron-job.org MCP Server."""

import logging
from typing import Any

import requests
from fastmcp_credentials import get_credentials

from .config import CRON_JOB_ORG_API_BASE, CONNECT_TIMEOUT, READ_TIMEOUT

logger = logging.getLogger("cron-job-org-mcp.service")


def _get_credential() -> str:
    cred = get_credentials()
    value = cred.fields.get("api_key") if cred.fields else None
    if not value:
        raise ValueError("Missing api_key credential")
    return value


def _auth_headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {_get_credential()}",
        "Content-Type": "application/json",
    }


def _parse_retry_after(header: str | None) -> int | None:
    # cron-job.org does not document a Retry-After header; honour it only if sent.
    if not header:
        return None
    try:
        value = int(header)
    except ValueError:
        return None
    return value if value >= 0 else None


def api_request(
    method: str,
    endpoint: str,
    body: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    timeout: tuple[int, int] | None = None,
) -> tuple[dict[str, Any], int, int | None]:
    """Call the cron-job.org REST API.

    Returns ``(data, status_code, retry_after_seconds)``. Responses are plain
    JSON objects with no envelope. PATCH and DELETE return ``{}`` on success,
    and an empty body is also returned as ``{}``. Error responses have no
    documented body format: a non-JSON error body is returned as
    ``{"error": <text>}`` and callers should map by status code.
    """
    if timeout is None:
        timeout = (CONNECT_TIMEOUT, READ_TIMEOUT)
    url = f"{CRON_JOB_ORG_API_BASE}{endpoint}"
    resp = requests.request(method=method, url=url, headers=_auth_headers(),
                            json=body, params=params, timeout=timeout)
    retry_after = _parse_retry_after(resp.headers.get("Retry-After"))

    if not resp.content or not resp.content.strip():
        return {}, resp.status_code, retry_after
    try:
        parsed = resp.json()
    except ValueError:
        if 200 <= resp.status_code < 300:
            return {}, resp.status_code, retry_after
        return {"error": resp.text}, resp.status_code, retry_after
    data = parsed if isinstance(parsed, dict) else {"data": parsed}
    return data, resp.status_code, retry_after
