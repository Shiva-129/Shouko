"""
Background Task Manager Tools.
"""

from __future__ import annotations

import json
import logging
import threading

from shouko.tasks import TaskManager, TaskStatus
from shouko_mcp.utils import format_error, get_executor

logger = logging.getLogger(__name__)

_task_manager: TaskManager | None = None


def _get_task_manager() -> TaskManager:
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager(max_concurrent=5)
    return _task_manager


def start_task(
    name: str,
    *,
    action: str = "click",
    params: str = "{}",
    iterations: int = 1,
) -> str:
    """Start a background task that performs a repetitive UI action.

    Non-blocking: the task runs in a background thread.

    Args:
        name: Human-readable name for the task.
        action: The tool action to repeat.
        params: JSON string of parameters for the action.
        iterations: How many times to repeat the action.

    Returns:
        JSON with task_id.
    """
    try:
        mgr = _get_task_manager()
        parsed_params = json.loads(params)
        executor = get_executor()
        from shouko.actions.schema import parse_action as _parse_action

        def _run_action(cancel_flag: threading.Event) -> dict:
            for i in range(iterations):
                if cancel_flag.is_set():
                    return {"cancelled": True, "completed": i}
                action_dict = {"action": action, **parsed_params}
                action_obj = _parse_action(action_dict)
                result = executor.execute(action_obj)
                if not result.get("success", False):
                    return {
                        "completed": i,
                        "error": result.get("message", f"Action '{action}' failed at iteration {i+1}"),
                    }
            return {"completed": iterations}

        task_id = mgr.submit(name, _run_action)
        return json.dumps({"success": True, "task_id": task_id, "name": name})

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Start task failed")})


def get_task_status(task_id: str) -> str:
    """Poll current status of a background task.

    Args:
        task_id: ID of the task.

    Returns:
        JSON with status, progress, and result/error.
    """
    try:
        mgr = _get_task_manager()
        task = mgr.get_status(task_id)
        if task is None:
            return json.dumps({"success": False, "error": f"Task '{task_id}' not found"})
        return json.dumps({"success": True, "task": task.to_dict()})
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Get task status failed")})


def cancel_task(task_id: str) -> str:
    """Cancel a running or pending background task.

    Args:
        task_id: ID of the task.

    Returns:
        JSON with cancellation status.
    """
    try:
        mgr = _get_task_manager()
        cancelled = mgr.cancel(task_id)
        return json.dumps({
            "success": True,
            "cancelled": cancelled,
            "message": f"Task '{task_id}' cancelled" if cancelled else f"Task '{task_id}' not running",
        })
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Cancel task failed")})


def list_tasks(status_filter: str = "") -> str:
    """List all background tasks, optionally filtered by status.

    Args:
        status_filter: Optional status filter.

    Returns:
        JSON with list of tasks.
    """
    try:
        mgr = _get_task_manager()
        status_enum = TaskStatus(status_filter) if status_filter else None
        tasks = mgr.list_tasks(status_filter=status_enum)
        return json.dumps({"success": True, "tasks": tasks, "count": len(tasks)})
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "List tasks failed")})
