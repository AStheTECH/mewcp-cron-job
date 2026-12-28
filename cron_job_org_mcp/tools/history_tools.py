"""History group: get_job_history, get_job_history_item."""

import logging
from urllib.parse import quote

from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from .. import service
from ..config import CONNECT_TIMEOUT, READ_TIMEOUT
from ..logging_utils import ToolLogger
from ..schemas.history import (
    JobHistoryData,
    JobHistoryItemData,
    JobHistoryItemResult,
    JobHistoryResult,
)
from ._helpers import _err, _handle_request_exc, _upstream_err

logger = logging.getLogger("cron-job-org-mcp.tools.history")


def register_history_tools(mcp: FastMCP) -> None:

    @mcp.tool(
        name="get_job_history",
        description=(
            "Gets a cron job's recent executions (identifier, times, status, HTTP status, "
            "duration and timing stats) plus up to 3 predicted next run times as Unix "
            "timestamps in seconds. Items here leave out the response headers and body; "
            "pass an item's identifier to get_job_history_item for those."
        ),
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                    openWorldHint=True),
    )
    def get_job_history(
        job_id: int = Field(
            description="Required. Job identifier (API name: jobId), a positive integer. Get it from list_jobs."
        ),
    ) -> JobHistoryResult:
        tlog = ToolLogger(logger, "get_job_history")

        if job_id < 1:
            return _err(JobHistoryResult, tlog, "VALIDATION_ERROR",
                        "job_id must be a positive integer", 400)

        try:
            data, status, retry_after = service.api_request(
                "GET", f"/jobs/{job_id}/history",
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if 200 <= status < 300:
                result = JobHistoryResult(success=True, statusCode=status,
                                          data=JobHistoryData(**data))
                tlog.success()
                return result
            return _upstream_err(JobHistoryResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(JobHistoryResult, tlog, exc)

    @mcp.tool(
        name="get_job_history_item",
        description=(
            "Gets one execution of a cron job, with the same fields as get_job_history plus "
            "the raw response headers and body. Headers and body are empty unless the job has "
            "saveResponses enabled, and can be large."
        ),
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                    openWorldHint=True),
    )
    def get_job_history_item(
        job_id: int = Field(
            description="Required. Job identifier (API name: jobId), a positive integer. Get it from list_jobs."
        ),
        identifier: str = Field(
            description=(
                "Required. History item identifier (API name: identifier), a plain string taken from "
                "get_job_history's history[].identifier, e.g. 12345-22-11-4946."
            )
        ),
    ) -> JobHistoryItemResult:
        tlog = ToolLogger(logger, "get_job_history_item")

        if job_id < 1:
            return _err(JobHistoryItemResult, tlog, "VALIDATION_ERROR",
                        "job_id must be a positive integer", 400)
        identifier = identifier.strip() if isinstance(identifier, str) else ""
        if not identifier:
            return _err(JobHistoryItemResult, tlog, "VALIDATION_ERROR",
                        "identifier must be a non-empty string from get_job_history", 400)
        if "/" in identifier or identifier in (".", ".."):
            return _err(JobHistoryItemResult, tlog, "VALIDATION_ERROR",
                        "identifier must be a single history item identifier "
                        "(e.g. 12345-22-11-4946), not a path", 400)

        try:
            data, status, retry_after = service.api_request(
                "GET", f"/jobs/{job_id}/history/{quote(identifier, safe='')}",
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if 200 <= status < 300:
                result = JobHistoryItemResult(success=True, statusCode=status,
                                              data=JobHistoryItemData(**data))
                tlog.success()
                return result
            return _upstream_err(JobHistoryItemResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(JobHistoryItemResult, tlog, exc)
