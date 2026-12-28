"""Folders group schemas: list_folders, get_folder, create_folder, update_folder, delete_folder."""

from pydantic import BaseModel, ConfigDict

from ._base import ToolResult


class Folder(BaseModel):
    model_config = ConfigDict(extra="allow")

    folderId: int                  # consumed by get/update/delete_folder and job.folderId
    title: str | None = None


class FolderListData(BaseModel):
    model_config = ConfigDict(extra="allow")

    folders: list[Folder] = []


class FolderListResult(ToolResult):
    data: FolderListData | None = None


class FolderData(BaseModel):
    model_config = ConfigDict(extra="allow")

    folderDetails: Folder


class FolderResult(ToolResult):
    data: FolderData | None = None


class FolderCreateData(BaseModel):
    model_config = ConfigDict(extra="allow")

    folderId: int


class FolderCreateResult(ToolResult):
    data: FolderCreateData | None = None


class FolderUpdateData(BaseModel):
    model_config = ConfigDict(extra="allow")

    before: Folder
    after: Folder


class FolderUpdateResult(ToolResult):
    data: FolderUpdateData | None = None


class FolderDeleteData(BaseModel):
    model_config = ConfigDict(extra="allow")

    folderId: int                  # echoes the deleted folder; the API itself returns {}


class FolderDeleteResult(ToolResult):
    data: FolderDeleteData | None = None
