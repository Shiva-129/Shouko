"""
Memory & Semantic Knowledge Graph Tools.
"""

from __future__ import annotations

import json
import logging

from shouko.memory.tools import (
    get_app_action_history as _get_app_action_history,
    memory_summary as _mem_summary,
    query_knowledge as _query_knowledge,
    recall_related_apps as _recall_related,
    remember_action as _remember_action,
)
from shouko_mcp.utils import format_error

logger = logging.getLogger(__name__)


def remember_action(
    app: str,
    action: str,
    target: str = "",
    outcome: str = "",
    success: bool = True,
) -> str:
    """Store an action outcome in persistent semantic memory graph.

    Args:
        app: Application name (e.g. "Notepad", "Chrome").
        action: Action type (e.g. "click", "type", "hotkey").
        target: Target element label or description.
        outcome: Result/effect of the action.
        success: Whether action succeeded.

    Returns:
        JSON confirmation.
    """
    try:
        raw = _remember_action(app, action, target, outcome, success)
        return raw if isinstance(raw, str) else json.dumps(raw)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Remember action failed")})


def query_knowledge(query: str, limit: int = 10) -> str:
    """Query semantic graph memory for learned app relationships and patterns.

    Args:
        query: Search term (app name, element label, action).
        limit: Max results.

    Returns:
        JSON with matching nodes and edges.
    """
    try:
        raw = _query_knowledge(query)
        return raw if isinstance(raw, str) else json.dumps(raw)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Query knowledge failed")})


def recall_related_apps(app: str) -> str:
    """Find applications related to the specified app based on past workflows.

    Args:
        app: Source app name.

    Returns:
        JSON with list of related apps.
    """
    try:
        raw = _recall_related(app)
        return raw if isinstance(raw, str) else json.dumps(raw)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Recall related apps failed")})


def memory_summary() -> str:
    """Get high-level summary of stored semantic graph memory.

    Returns:
        JSON with node/edge counts and learned patterns.
    """
    try:
        raw = _mem_summary()
        return raw if isinstance(raw, str) else json.dumps(raw)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Memory summary failed")})


def app_action_history(app: str, limit: int = 10) -> str:
    """Get recorded history of successful/failed actions for a specific application.

    Args:
        app: Application name.
        limit: Maximum number of history entries.

    Returns:
        JSON with action breakdown for that app.
    """
    try:
        raw = _get_app_action_history(app, limit=limit)
        return raw if isinstance(raw, str) else json.dumps(raw)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "App action history failed")})
