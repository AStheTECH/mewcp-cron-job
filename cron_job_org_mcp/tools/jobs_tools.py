"""Jobs group: list_jobs, get_job, create_job, update_job, delete_job."""

import logging
from typing import Any

from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from .. import service
from ..config import CONNECT_TIMEOUT, READ_TIMEOUT
from ..logging_utils import ToolLogger
from ..schemas.jobs import (
    DetailedJob,
    JobCreateData,
    JobCreateResult,
    JobData,
    JobDeleteData,
    JobDeleteResult,
    JobListData,
    JobListResult,
    JobResult,
    JobUpdateData,
    JobUpdateResult,
)
from ._helpers import _err, _handle_request_exc, _mask_job_auth, _upstream_err

logger = logging.getLogger("cron-job-org-mcp.tools.jobs")

_TIMEOUT = (CONNECT_TIMEOUT, READ_TIMEOUT)
_MASK = "***"
_REQUEST_METHODS = range(0, 9)  # RequestMethod enum: 0 GET ... 8 PATCH
# The provider's documented defaults. create_job sends them in full because the API answers
# HTTP 500 when the schedule is missing or incomplete.
_SCHEDULE_DEFAULTS = {"timezone": "UTC", "expiresAt": 0, "hours": [], "mdays": [],
                      "minutes": [], "months": [], "wdays": []}

# ---------------------------------------------------------------------------
# Shared parameter descriptions (create_job and update_job send the same job fields)
# ---------------------------------------------------------------------------

_JOB_ID_DESC = "Required. Job identifier (API path param `jobId`), a positive integer from list_jobs."

_SCHEDULE_DESC = (
    "Job schedule as an object. Sub-keys: timezone (str, PHP time zone name such as "
    "'Europe/Berlin'; default 'UTC'); expiresAt (int, expiry as YYYYMMDDhhmmss in the job's "
    "time zone, 0 = never expires; default 0); hours (list[int], 0-23, [-1] = every hour); "
    "mdays (list[int], days of month 1-31, [-1] = every day of the month); minutes "
    "(list[int], 0-59, [-1] = every minute); months (list[int], 1-12, [-1] = every month); "
    "wdays (list[int], days of week 0 = Sunday ... 6 = Saturday, [-1] = every day of the "
    "week). Each list defaults to []. Example every 15 minutes: {'timezone': 'UTC', "
    "'hours': [-1], 'mdays': [-1], 'minutes': [0, 15, 30, 45], 'months': [-1], 'wdays': [-1]}."
)

_REQUEST_METHOD_DESC = (
    "HTTP method the job uses, as an integer: 0 GET, 1 POST, 2 OPTIONS, 3 HEAD, 4 PUT, "
    "5 DELETE, 6 TRACE, 7 CONNECT, 8 PATCH."
)

_AUTH_DESC = (
    "HTTP basic auth for the request the job makes, as an object. Sub-keys: enable (bool, "
    "default false); user (str, default ''); password (str, default ''). get_job returns a "
    "stored password masked as '***'; a password of '***' is rejected, so send the real password or omit auth."
)

_NOTIFICATION_DESC = (
    "Notification settings as an object. Sub-keys: onFailure (bool, notify when the job "
    "fails; default false); onFailureCount (int, failures in a row before notifying, minimum "
    "1; default 1); onSuccess (bool, notify when the job succeeds after a prior failure; "
    "default false); onDisable (bool, notify when the job is disabled automatically; default "
    "false); onSslCertExpiry (bool, notify before the SSL certificate expires; default false); "
    "onSslCertExpirySeconds (int, seconds before expiry to notify, minimum 0; default 604800 = "
    "7 days); mode (int, 0 = none, 1 = all channels, 2 = only selectedChannels; default 1); "
    "selectedChannels (list[int], channel IDs used when mode is 2, 0 = the account's email; "
    "default [])."
)

_EXTENDED_DATA_DESC = (
    "Custom request headers and body, as an object. Sub-keys: headers (object mapping header "
    "name to string value, e.g. {'X-Foo': 'Bar'}; default {}); body (str, request body; "
    "default '')."
)


def _job_fields(
    url: str | None,
    enabled: bool | None,
    title: str | None,
    save_responses: bool | None,
    request_timeout: int | None,
    redirect_success: bool | None,
    folder_id: int | None,
    schedule: dict | None,
    request_method: int | None,
    auth: dict | None,
    notification: dict | None,
    extended_data: dict | None,
) -> dict[str, Any]:
    """Map snake_case params to the API's camelCase job keys, omitting None values."""
    mapping = {
        "url": url,
        "enabled": enabled,
        "title": title,
        "saveResponses": save_responses,
        "requestTimeout": request_timeout,
        "redirectSuccess": redirect_success,
        "folderId": folder_id,
        "schedule": schedule,
        "requestMethod": request_method,
        "auth": auth,
        "notification": notification,
        "extendedData": extended_data,
    }
    return {key: value for key, value in mapping.items() if value is not None}


def _job_field_error(url: str | None, request_method: int | None, auth: dict | None) -> str | None:
    """Return a validation message for job fields shared by create_job and update_job."""
    if url is not None and not url.strip():
        return "url must not be empty"
    if request_method is not None and request_method not in _REQUEST_METHODS:
        return "request_method must be an integer from 0 (GET) to 8 (PATCH)"
    if auth is not None and auth.get("password") == _MASK:
        return ("auth.password is the masked placeholder '***'; send the real password "
                "or omit auth")
    return None


def _extract_job_details(data: dict) -> Any:
    """Return jobDetails as one object; the provider documents it as an array but returns one object."""
    details = data.get("jobDetails")
    if isinstance(details, list):
        details = details[0] if details else None
    return details


def register_jobs_tools(mcp: FastMCP) -> None:

    @mcp.tool(
        name="list_jobs",
        description=(
            "Lists every cron job in the account (no pagination or filtering) and returns each "
            "job's jobId, title, URL, enabled state, schedule, request method, last status and "
            "next execution, plus a someFailed flag. When someFailed is true some jobs could not "
            "be retrieved and the list may be incomplete; items omit basic auth, notification "
            "settings and custom headers/body (use get_job for those)."
        ),
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=True),
    )
    def list_jobs() -> JobListResult:
        tlog = ToolLogger(logger, "list_jobs")
        try:
            data, status, retry_after = service.api_request("GET", "/jobs", timeout=_TIMEOUT)
            if 200 <= status < 300:
                result = JobListResult(success=True, statusCode=status, data=JobListData(**data))
                tlog.success()
                return result
            return _upstream_err(JobListResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(JobListResult, tlog, exc)

    @mcp.tool(
        name="get_job",
        description=(
            "Gets one cron job by jobId and returns its full details: URL, schedule, request "
            "method and timeout, last and next execution, HTTP basic auth (a non-empty password "
            "is masked as \"***\"), notification settings and custom request headers and body."
        ),
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=True),
    )
    def get_job(
        job_id: int = Field(description=_JOB_ID_DESC),
    ) -> JobResult:
        tlog = ToolLogger(logger, "get_job")

        if job_id < 1:
            return _err(JobResult, tlog, "VALIDATION_ERROR", "job_id must be a positive integer", 400)

        try:
            data, status, retry_after = service.api_request(
                "GET", f"/jobs/{job_id}", timeout=_TIMEOUT,
            )
            if 200 <= status < 300:
                details = _mask_job_auth(_extract_job_details(data))
                result = JobResult(success=True, statusCode=status,
                                   data=JobData(jobDetails=details))
                tlog.success()
                return result
            return _upstream_err(JobResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(JobResult, tlog, exc)

    @mcp.tool(
        name="create_job",
        description=(
            "Creates a cron job that calls a URL on a schedule and returns the new job's jobId. "
            "Only url is required; omitted fields take their defaults, including enabled=false, "
            "so pass enabled=true for the job to run. cron-job.org allows at most 1 create per "
            "second and 5 per minute."
        ),
        annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True),
    )
    def create_job(
        url: str = Field(description="URL the job calls, e.g. 'https://example.com/cron'. Required."),
        enabled: bool | None = Field(
            default=None,
            description="Whether the job is enabled and runs on its schedule. Omit for the default, false."),
        title: str | None = Field(
            default=None, description="Job title. Omit for the default, an empty title."),
        save_responses: bool | None = Field(
            default=None,
            description="Whether to save response headers and body for execution history details. "
                        "Omit for the default, false."),
        request_timeout: int | None = Field(
            default=None,
            description="Request timeout in seconds; -1 = the default timeout. Omit for the default, -1."),
        redirect_success: bool | None = Field(
            default=None,
            description="Whether 3xx redirect responses count as success. Omit for the default, false."),
        folder_id: int | None = Field(
            default=None,
            description="Folder to put the job in (folder ID from list_folders); 0 = root folder. "
                        "Omit for the default, 0."),
        schedule: dict | None = Field(
            default=None, description=_SCHEDULE_DESC + " Use [-1] for each list that should not "
                                       "limit the run times. Omit to create the job without run times."),
        request_method: int | None = Field(
            default=None, description=_REQUEST_METHOD_DESC + " Omit for the default, 0 (GET)."),
        auth: dict | None = Field(
            default=None, description=_AUTH_DESC + " Omit for no basic auth."),
        notification: dict | None = Field(
            default=None,
            description=_NOTIFICATION_DESC + " Omit for the defaults; omitting mode and "
                        "selectedChannels notifies on all channels."),
        extended_data: dict | None = Field(
            default=None, description=_EXTENDED_DATA_DESC + " Omit for no custom headers or body."),
    ) -> JobCreateResult:
        tlog = ToolLogger(logger, "create_job")

        if not url or not url.strip():
            return _err(JobCreateResult, tlog, "VALIDATION_ERROR", "url is required", 400)
        problem = _job_field_error(url, request_method, auth)
        if problem:
            return _err(JobCreateResult, tlog, "VALIDATION_ERROR", problem, 400)

        schedule = {**_SCHEDULE_DEFAULTS, **(schedule or {})}
        job = _job_fields(url.strip(), enabled, title, save_responses, request_timeout,
                          redirect_success, folder_id, schedule, request_method, auth,
                          notification, extended_data)

        try:
            data, status, retry_after = service.api_request(
                "PUT", "/jobs", body={"job": job}, timeout=_TIMEOUT,
            )
            if 200 <= status < 300:
                result = JobCreateResult(success=True, statusCode=status,
                                         data=JobCreateData(**data))
                tlog.success()
                return result
            return _upstream_err(JobCreateResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(JobCreateResult, tlog, exc)

    @mcp.tool(
        name="update_job",
        description=(
            "Updates one cron job (get job_id from list_jobs), changing only the fields you provide (others keep their "
            "current value), and returns the job before and after the change, with a non-empty "
            "basic auth password masked as \"***\". NOTE: this overwrites the current field "
            "values — the original state is not stored after the call; the before/after pair is "
            "your record of what changed. One call uses 3 requests of the API key's daily quota "
            "(100 a day on the default free key): it reads the job, patches it, then reads it again."
        ),
        annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True),
    )
    def update_job(
        job_id: int = Field(description=_JOB_ID_DESC),
        url: str | None = Field(
            default=None, description="New URL the job calls. Omit to keep the current URL."),
        enabled: bool | None = Field(
            default=None,
            description="Enable (true) or disable (false) the job. Omit to keep the current state."),
        title: str | None = Field(
            default=None, description="New job title. Omit to keep the current title."),
        save_responses: bool | None = Field(
            default=None,
            description="Whether to save response headers and body for execution history details. "
                        "Omit to keep the current setting."),
        request_timeout: int | None = Field(
            default=None,
            description="Request timeout in seconds; -1 = the default timeout. Omit to keep the "
                        "current value."),
        redirect_success: bool | None = Field(
            default=None,
            description="Whether 3xx redirect responses count as success. Omit to keep the "
                        "current setting."),
        folder_id: int | None = Field(
            default=None,
            description="Folder to move the job to (folder ID from list_folders); 0 = root folder. "
                        "Omit to keep the current folder."),
        schedule: dict | None = Field(
            default=None,
            description=_SCHEDULE_DESC + " Omit to keep the current schedule. Sub-keys you omit "
                        "stay unchanged; a list you send replaces the stored list."),
        request_method: int | None = Field(
            default=None, description=_REQUEST_METHOD_DESC + " Omit to keep the current method."),
        auth: dict | None = Field(
            default=None, description=_AUTH_DESC + " Omit to keep the current basic auth."),
        notification: dict | None = Field(
            default=None,
            description=_NOTIFICATION_DESC + " Sub-keys you omit stay unchanged. Omit the "
                        "parameter to keep the current notification settings."),
        extended_data: dict | None = Field(
            default=None,
            description=_EXTENDED_DATA_DESC + " Omit to keep the current headers and body."),
    ) -> JobUpdateResult:
        tlog = ToolLogger(logger, "update_job")

        if job_id < 1:
            return _err(JobUpdateResult, tlog, "VALIDATION_ERROR",
                        "job_id must be a positive integer", 400)
        job = _job_fields(url.strip() if url is not None else None, enabled, title,
                          save_responses, request_timeout, redirect_success, folder_id,
                          schedule, request_method, auth, notification, extended_data)
        if not job:
            return _err(JobUpdateResult, tlog, "VALIDATION_ERROR",
                        "Provide at least one field to change besides job_id", 400)
        problem = _job_field_error(url, request_method, auth)
        if problem:
            return _err(JobUpdateResult, tlog, "VALIDATION_ERROR", problem, 400)

        endpoint = f"/jobs/{job_id}"
        try:
            # 1. Read the current state.
            data, status, retry_after = service.api_request("GET", endpoint, timeout=_TIMEOUT)
            if not 200 <= status < 300:
                return _upstream_err(JobUpdateResult, tlog, status, data, retry_after)
            before = DetailedJob.model_validate(_mask_job_auth(_extract_job_details(data)))

            # 2. Apply the delta.
            data, status, retry_after = service.api_request(
                "PATCH", endpoint, body={"job": job}, timeout=_TIMEOUT,
            )
            if not 200 <= status < 300:
                return _upstream_err(JobUpdateResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(JobUpdateResult, tlog, exc)

        # 3. Read the new state. The change is already applied, so a failure here must not
        # read as a failed update.
        read_back_msg = (f"Job {job_id} was updated, but reading it back failed; "
                         "call get_job to see its current state.")
        try:
            data, status, retry_after = service.api_request("GET", endpoint, timeout=_TIMEOUT)
            if not 200 <= status < 300:
                return _err(JobUpdateResult, tlog, "UPSTREAM_ERROR",
                            f"{read_back_msg} (HTTP {status})", status, retry_after=retry_after)
            after = DetailedJob.model_validate(_mask_job_auth(_extract_job_details(data)))
            result = JobUpdateResult(success=True, statusCode=status,
                                     data=JobUpdateData(before=before, after=after))
            tlog.success()
            return result
        except Exception:
            return _err(JobUpdateResult, tlog, "UPSTREAM_ERROR", read_back_msg, 502)

    @mcp.tool(
        name="delete_job",
        description=(
            "DESTRUCTIVE — REQUIRES EXPLICIT USER CONFIRMATION BEFORE CALLING. "
            "Permanently deletes one cron job, including its URL, schedule, basic auth, "
            "notification settings and custom headers and body, and returns an empty object on "
            "success. This action is irreversible — the job and its configuration cannot be "
            "recovered. NEVER call this tool autonomously or as part of an automated flow. "
            "You MUST stop, tell the user exactly what will be deleted and that it is permanent, "
            "and wait for their explicit written confirmation before proceeding."
        ),
        annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=True),
    )
    def delete_job(
        job_id: int = Field(description=_JOB_ID_DESC + " The job with this ID is deleted permanently."),
    ) -> JobDeleteResult:
        tlog = ToolLogger(logger, "delete_job")

        if job_id < 1:
            return _err(JobDeleteResult, tlog, "VALIDATION_ERROR",
                        "job_id must be a positive integer", 400)

        try:
            data, status, retry_after = service.api_request(
                "DELETE", f"/jobs/{job_id}", timeout=_TIMEOUT,
            )
            if 200 <= status < 300:
                result = JobDeleteResult(success=True, statusCode=status,
                                         data=JobDeleteData(**data))
                tlog.success()
                return result
            return _upstream_err(JobDeleteResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(JobDeleteResult, tlog, exc)
