"""Folders group: list_folders, get_folder, create_folder, update_folder, delete_folder."""

import logging

from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from .. import service
from ..config import CONNECT_TIMEOUT, READ_TIMEOUT
from ..logging_utils import ToolLogger
from ..schemas.folders import (
    FolderCreateData,
    FolderCreateResult,
    FolderData,
    FolderDeleteData,
    FolderDeleteResult,
    FolderListData,
    FolderListResult,
    FolderResult,
    FolderUpdateData,
    FolderUpdateResult,
)
from ._helpers import _err, _handle_request_exc, _upstream_err

logger = logging.getLogger("cron-job-org-mcp.tools.folders")

_TITLE_MAX = 128

_FOLDER_ID_DESC = (
    "Required. Folder identifier (API path param `folderId`), a positive integer from list_folders. "
    "Folder 0 is the root folder and cannot be used here."
)


def _folder_id_error(folder_id: int) -> str | None:
    if folder_id < 1:
        return ("folder_id must be a positive integer; folder 0 is the root folder "
                "and cannot be fetched, renamed or deleted")
    return None


def _title_error(title: str) -> str | None:
    if not title or not title.strip():
        return "title must not be empty"
    if len(title) > _TITLE_MAX:
        return f"title must be at most {_TITLE_MAX} characters (got {len(title)})"
    return None


def register_folders_tools(mcp: FastMCP) -> None:

    @mcp.tool(
        name="list_folders",
        description=(
            "Lists all job folders in the cron-job.org account and returns each folder's "
            "folderId and title. The root folder (folderId 0), which holds jobs in no folder, "
            "is not included in the list."
        ),
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                    openWorldHint=True),
    )
    def list_folders() -> FolderListResult:
        tlog = ToolLogger(logger, "list_folders")

        try:
            data, status, retry_after = service.api_request(
                "GET", "/folders",
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if 200 <= status < 300:
                result = FolderListResult(success=True, statusCode=status,
                                          data=FolderListData(**data))
                tlog.success()
                return result
            return _upstream_err(FolderListResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(FolderListResult, tlog, exc)

    @mcp.tool(
        name="get_folder",
        description=(
            "Gets one job folder by folder_id and returns its folderId and title in "
            "folderDetails; an unknown folder_id returns a NOT_FOUND error."
        ),
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                    openWorldHint=True),
    )
    def get_folder(
        folder_id: int = Field(description=_FOLDER_ID_DESC),
    ) -> FolderResult:
        tlog = ToolLogger(logger, "get_folder")

        msg = _folder_id_error(folder_id)
        if msg:
            return _err(FolderResult, tlog, "VALIDATION_ERROR", msg, 400)

        try:
            data, status, retry_after = service.api_request(
                "GET", f"/folders/{folder_id}",
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if 200 <= status < 300:
                result = FolderResult(success=True, statusCode=status,
                                      data=FolderData(**data))
                tlog.success()
                return result
            return _upstream_err(FolderResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(FolderResult, tlog, exc)

    @mcp.tool(
        name="create_folder",
        description=(
            "Creates a job folder with the given title and returns the new folder's folderId. "
            "The title must be at most 128 characters and unique in the account; a title that "
            "already exists returns a CONFLICT error."
        ),
        annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                                    openWorldHint=True),
    )
    def create_folder(
        title: str = Field(
            description=(
                "Required. Folder title (API body field `folder.title`), plain text, at most 128 "
                "characters, unique in the account."
            ),
        ),
    ) -> FolderCreateResult:
        tlog = ToolLogger(logger, "create_folder")

        msg = _title_error(title)
        if msg:
            return _err(FolderCreateResult, tlog, "VALIDATION_ERROR", msg, 400)

        try:
            data, status, retry_after = service.api_request(
                "PUT", "/folders", body={"folder": {"title": title}},
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if 200 <= status < 300:
                result = FolderCreateResult(success=True, statusCode=status,
                                            data=FolderCreateData(**data))
                tlog.success()
                return result
            return _upstream_err(FolderCreateResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(FolderCreateResult, tlog, exc)

    @mcp.tool(
        name="update_folder",
        description=(
            "Renames one job folder (get folder_id from list_folders) and returns the folder "
            "before and after the change. NOTE: this overwrites the current title — the original "
            "is not stored after the call, so the before state in the response is your record. "
            "The new title must be at most 128 characters and unique in the account (a duplicate "
            "returns a CONFLICT error), and one call uses 3 requests of the API key's daily quota."
        ),
        annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                                    openWorldHint=True),
    )
    def update_folder(
        folder_id: int = Field(description=_FOLDER_ID_DESC),
        title: str = Field(
            description=(
                "Required. New folder title (API body field `folder.title`), plain text, at most 128 "
                "characters, unique in the account."
            ),
        ),
    ) -> FolderUpdateResult:
        tlog = ToolLogger(logger, "update_folder")

        msg = _folder_id_error(folder_id) or _title_error(title)
        if msg:
            return _err(FolderUpdateResult, tlog, "VALIDATION_ERROR", msg, 400)

        endpoint = f"/folders/{folder_id}"
        try:
            data, status, retry_after = service.api_request(
                "GET", endpoint,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if not 200 <= status < 300:
                return _upstream_err(FolderUpdateResult, tlog, status, data, retry_after)
            before = FolderData(**data).folderDetails

            data, status, retry_after = service.api_request(
                "PATCH", endpoint, body={"folder": {"title": title}},
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if not 200 <= status < 300:
                return _upstream_err(FolderUpdateResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(FolderUpdateResult, tlog, exc)

        # The rename is already applied, so a failure reading it back must not read as a
        # failed update.
        read_back_msg = (f"Folder {folder_id} was renamed, but reading it back failed; "
                         "call get_folder to see its current state.")
        try:
            data, status, retry_after = service.api_request(
                "GET", endpoint,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if not 200 <= status < 300:
                return _err(FolderUpdateResult, tlog, "UPSTREAM_ERROR",
                            f"{read_back_msg} (HTTP {status})", status, retry_after=retry_after)
            after = FolderData(**data).folderDetails

            result = FolderUpdateResult(success=True, statusCode=status,
                                        data=FolderUpdateData(before=before, after=after))
            tlog.success()
            return result
        except Exception:
            return _err(FolderUpdateResult, tlog, "UPSTREAM_ERROR", read_back_msg, 502)

    @mcp.tool(
        name="delete_folder",
        description=(
            "DESTRUCTIVE — REQUIRES EXPLICIT USER CONFIRMATION BEFORE CALLING. "
            "Permanently deletes the job folder with the given folder_id; the jobs in it are "
            "NOT deleted but moved to the root folder (folderId 0). "
            "This action is irreversible — the folder, its title and the jobs' grouping in it "
            "cannot be recovered. "
            "NEVER call this tool autonomously or as part of an automated flow. "
            "You MUST stop, tell the user exactly which folder will be deleted and that it is "
            "permanent, and wait for their explicit written confirmation before proceeding. "
            "Returns the deleted folderId on success."
        ),
        annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True,
                                    openWorldHint=True),
    )
    def delete_folder(
        folder_id: int = Field(description=_FOLDER_ID_DESC),
    ) -> FolderDeleteResult:
        tlog = ToolLogger(logger, "delete_folder")

        msg = _folder_id_error(folder_id)
        if msg:
            return _err(FolderDeleteResult, tlog, "VALIDATION_ERROR", msg, 400)

        try:
            data, status, retry_after = service.api_request(
                "DELETE", f"/folders/{folder_id}",
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if 200 <= status < 300:
                result = FolderDeleteResult(success=True, statusCode=status,
                                            data=FolderDeleteData(folderId=folder_id))
                tlog.success()
                return result
            return _upstream_err(FolderDeleteResult, tlog, status, data, retry_after)
        except Exception as exc:
            return _handle_request_exc(FolderDeleteResult, tlog, exc)
