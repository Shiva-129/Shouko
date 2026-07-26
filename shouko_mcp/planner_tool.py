"""
Shouko Planner MC — Pre-flight task decomposition, safety parameter check, and tool sequencing.
"""

from __future__ import annotations

import json
import logging

from shouko.planning import GoalDecomposer
from shouko_mcp.utils import format_error, get_session

logger = logging.getLogger(__name__)


def shouko_planner(goal: str, target_app: str = "") -> str:
    """Pre-flight task planner mandatory for AI agents before initiating UI operations.

    Decomposes high-level goals into safety bounds, optimal MCP tool sequences,
    recommended timeouts, and strategy hints.

    Args:
        goal: Clear natural language description of goal.
        target_app: Optional target application name.

    Returns:
        JSON with plan steps, tool sequence, safety settings.
    """
    try:
        decomposer = GoalDecomposer()
        plan = decomposer.decompose(goal, target_app=target_app)
        session = get_session()
        session.log_action("shouko_planner", {"goal": goal, "target_app": target_app}, {"success": True})
        return json.dumps({
            "success": True,
            "goal": goal,
            "target_app": target_app,
            "plan": plan,
        })
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Planner failed")})

