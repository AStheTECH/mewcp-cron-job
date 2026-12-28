"""Schemas for the jobs group: list_jobs, get_job, create_job, update_job, delete_job."""

from typing import Any

from pydantic import BaseModel, ConfigDict

from ._base import ToolResult


# ---------------------------------------------------------------------------
# Nested job objects — every field optional so a missing or unexpected key
# never fails validation; undeclared keys pass through (extra="allow").
# ---------------------------------------------------------------------------

class JobSchedule(BaseModel):
    model_config = ConfigDict(extra="allow")

    timezone: str | None = None
    expiresAt: int | None = None          # YYYYMMDDhhmmss in the job's time zone; 0 = never
    hours: list[int] | None = None        # [-1] = every hour
    mdays: list[int] | None = None        # [-1] = every day of the month
    minutes: list[int] | None = None      # [-1] = every minute
    months: list[int] | None = None       # [-1] = every month
    wdays: list[int] | None = None        # 0 = Sunday ... 6 = Saturday; [-1] = every day


class JobAuth(BaseModel):
    model_config = ConfigDict(extra="allow")

    enable: bool | None = None
    user: str | None = None
    password: str | None = None           # masked as "***" by the tools when non-empty


class JobNotificationSettings(BaseModel):
    model_config = ConfigDict(extra="allow")

    onFailure: bool | None = None
    onFailureCount: int | None = None
    onSuccess: bool | None = None
    onDisable: bool | None = None
    onSslCertExpiry: bool | None = None
    onSslCertExpirySeconds: int | None = None
    mode: int | None = None               # 0 none, 1 all channels, 2 only selectedChannels
    selectedChannels: list[int] | None = None


class JobExtendedData(BaseModel):
    model_config = ConfigDict(extra="allow")

    # An empty header map may serialize as [] rather than {}; accept either.
    headers: dict[str, Any] | list[Any] | None = None
    body: str | None = None


class Job(BaseModel):
    """A jobs[] item from list_jobs (no auth, notification or extendedData)."""

    model_config = ConfigDict(extra="allow")

    jobId: int | None = None
    enabled: bool | None = None
    title: str | None = None
    saveResponses: bool | None = None
    url: str | None = None
    lastStatus: int | None = None
    lastDuration: int | None = None
    lastExecution: int | None = None
    sslCertExpiry: int | None = None
    nextExecution: int | None = None
    type: int | None = None
    requestTimeout: int | None = None
    redirectSuccess: bool | None = None
    folderId: int | None = None
    schedule: JobSchedule | None = None
    requestMethod: int | None = None


class DetailedJob(Job):
    """A job with auth, notification settings and extended data (get_job's jobDetails)."""

    auth: JobAuth | None = None
    notification: JobNotificationSettings | None = None
    extendedData: JobExtendedData | None = None


# ---------------------------------------------------------------------------
# list_jobs
# ---------------------------------------------------------------------------

class JobListData(BaseModel):
    model_config = ConfigDict(extra="allow")

    jobs: list[Job] = []
    someFailed: bool | None = None


class JobListResult(ToolResult):
    data: JobListData | None = None


# ---------------------------------------------------------------------------
# get_job
# ---------------------------------------------------------------------------

class JobData(BaseModel):
    model_config = ConfigDict(extra="allow")

    jobDetails: DetailedJob


class JobResult(ToolResult):
    data: JobData | None = None


# ---------------------------------------------------------------------------
# create_job
# ---------------------------------------------------------------------------

class JobCreateData(BaseModel):
    model_config = ConfigDict(extra="allow")

    jobId: int


class JobCreateResult(ToolResult):
    data: JobCreateData | None = None


# ---------------------------------------------------------------------------
# update_job (UPDATE tier: before + after)
# ---------------------------------------------------------------------------

class JobUpdateData(BaseModel):
    model_config = ConfigDict(extra="allow")

    before: DetailedJob
    after: DetailedJob


class JobUpdateResult(ToolResult):
    data: JobUpdateData | None = None


# ---------------------------------------------------------------------------
# delete_job (upstream returns {})
# ---------------------------------------------------------------------------

class JobDeleteData(BaseModel):
    model_config = ConfigDict(extra="allow")


class JobDeleteResult(ToolResult):
    data: JobDeleteData | None = None
