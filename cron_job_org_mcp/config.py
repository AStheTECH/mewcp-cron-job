"""Configuration for MewCP cron-job.org MCP Server."""

import logging
import os

SERVER_VERSION = "v1.0.0"
BREAKING_CHANGES: list[dict] = []

CRON_JOB_ORG_API_BASE = "https://api.cron-job.org"

CONNECT_TIMEOUT = 5    # TCP connection — fixed across all servers
# cron-job.org's REST API calls are simple, synchronous CRUD reads/writes on
# jobs, folders and execution history (no long-running or async endpoints), so
# a 30s read ceiling is generous headroom for a slow response without letting
# a hung connection block the caller indefinitely.
READ_TIMEOUT = 30


def configure_logging() -> None:
    log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
    try:
        from pythonjsonlogger import jsonlogger
        handler = logging.StreamHandler()
        handler.setFormatter(
            jsonlogger.JsonFormatter(fmt="%(asctime)s %(name)s %(levelname)s %(message)s")
        )
    except ImportError:
        handler = logging.StreamHandler()
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(log_level)
