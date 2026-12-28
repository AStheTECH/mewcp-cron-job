"""MewCP cron-job.org tool registration."""

from fastmcp import FastMCP

from .folders_tools import register_folders_tools
from .history_tools import register_history_tools
from .jobs_tools import register_jobs_tools


def register_tools(mcp: FastMCP) -> None:
    register_jobs_tools(mcp)
    register_history_tools(mcp)
    register_folders_tools(mcp)
