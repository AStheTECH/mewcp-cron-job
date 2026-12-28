"""History group schemas: get_job_history, get_job_history_item."""

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from ._base import ToolResult

# The history list sends false (not the documented null) for headers and body; report it as null.
SavedText = Annotated[str | None, BeforeValidator(lambda v: None if v is False else v)]


class HistoryItemStats(BaseModel):
    """Transfer timings for one execution, all in microseconds."""

    model_config = ConfigDict(extra="allow")

    nameLookup: int | None = None        # until name lookup completed
    connect: int | None = None           # until the socket connect completed
    appConnect: int | None = None        # until the SSL handshake completed; 0 without SSL
    preTransfer: int | None = None       # until data transfer was about to begin
    startTransfer: int | None = None     # until the first response byte was received
    total: int | None = None             # total transfer time


class HistoryItem(BaseModel):
    """One execution of a cron job.

    Only `identifier` is required: failed runs (e.g. DNS errors) may omit timing or HTTP fields.
    """

    model_config = ConfigDict(extra="allow")

    # In the provider's example response but not in its field table.
    jobLogId: int | None = None
    jobId: int | None = None
    identifier: str        # feeds get_job_history_item's identifier param
    date: int | None = None              # actual execution time, Unix seconds
    datePlanned: int | None = None       # planned execution time, Unix seconds
    jitter: int | None = None            # scheduling jitter, milliseconds
    url: str | None = None               # URL called at the time of execution
    duration: int | None = None          # milliseconds
    # JobStatus: 0 unknown, 1 OK, 2 DNS error, 3 could not connect, 4 HTTP error,
    # 5 timeout, 6 too much response data, 7 invalid URL, 8 internal errors,
    # 9 unknown reason, 10 challenge page.
    status: int | None = None
    statusText: str | None = None
    httpStatus: int | None = None      # HTTP status returned by the host, if any
    # Raw response headers/body: always null in get_job_history; in
    # get_job_history_item an empty string unless the job has saveResponses enabled.
    headers: SavedText = None
    body: SavedText = None
    sslCertExpiry: int | None = None   # Unix seconds; HTTPS only
    stats: HistoryItemStats | None = None


class JobHistoryData(BaseModel):
    model_config = ConfigDict(extra="allow")

    history: list[HistoryItem] = Field(default_factory=list)
    # Up to 3 predicted next execution times, Unix seconds.
    predictions: list[int] = Field(default_factory=list)


class JobHistoryResult(ToolResult):
    data: JobHistoryData | None = None


class JobHistoryItemData(BaseModel):
    model_config = ConfigDict(extra="allow")

    jobHistoryDetails: HistoryItem


class JobHistoryItemResult(ToolResult):
    data: JobHistoryItemData | None = None
