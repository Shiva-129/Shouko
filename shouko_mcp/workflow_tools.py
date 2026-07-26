"""
Workflow Memory Tools — Create, list, inspect, delete, and re-play automation workflows.
"""

from __future__ import annotations

import json
import logging

from shouko.tools import ToolRegistry
from shouko.workflows import get_store, Workflow, WorkflowStep
from shouko_mcp.utils import format_error

logger = logging.getLogger(__name__)


def create_workflow(
    name: str,
    description: str = "",
    steps: list[dict] | None = None,
    tags: list[str] | None = None,
) -> str:
    """Create or overwrite a reusable automation workflow.

    Args:
        name: Unique name for the workflow.
        description: Human-readable description.
        steps: List of step dicts with "tool" and "params".
        tags: Optional tags for categorising.

    Returns:
        JSON with success status and workflow details.
    """
    try:
        parsed_steps = []
        for s in (steps or []):
            parsed_steps.append(WorkflowStep(
                tool=s.get("tool", ""),
                params=s.get("params", {}),
            ))

        wf = Workflow(
            name=name,
            description=description,
            steps=parsed_steps,
            tags=tags or [],
        )

        store = get_store()
        path = store.save(wf)

        return json.dumps({
            "success": True,
            "workflow": wf.to_dict(),
            "path": str(path),
            "message": f"Workflow '{name}' created with {wf.step_count} step(s)",
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Create workflow failed")})


def list_workflows(tag: str | None = None) -> str:
    """List all saved automation workflows.

    Args:
        tag: Optional tag to filter by.

    Returns:
        JSON with list of workflows.
    """
    try:
        store = get_store()
        workflows = store.list(tag=tag)

        return json.dumps({
            "success": True,
            "count": len(workflows),
            "workflows": workflows,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "List workflows failed")})


def get_workflow(name: str) -> str:
    """Get the full details and steps of a saved workflow.

    Args:
        name: Name of the workflow to retrieve.

    Returns:
        JSON with workflow metadata and step definitions.
    """
    try:
        store = get_store()
        wf = store.get(name)

        if wf is None:
            return json.dumps({
                "success": False,
                "error": f"Workflow '{name}' not found",
            })

        return json.dumps({
            "success": True,
            "workflow": wf.to_dict(),
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Get workflow failed")})


def delete_workflow(name: str) -> str:
    """Delete a saved workflow.

    Args:
        name: Name of the workflow to delete.

    Returns:
        JSON with success status.
    """
    try:
        store = get_store()
        existed = store.delete(name)

        return json.dumps({
            "success": existed,
            "message": f"Workflow '{name}' deleted" if existed else f"Workflow '{name}' not found",
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Delete workflow failed")})


def run_workflow(name: str) -> str:
    """Execute a saved workflow step by step.

    Args:
        name: Name of the workflow to execute.

    Returns:
        JSON with execution results for every step.
    """
    try:
        store = get_store()
        wf = store.get(name)

        if wf is None:
            return json.dumps({
                "success": False,
                "error": f"Workflow '{name}' not found",
            })

        results = []
        all_succeeded = True

        for i, step in enumerate(wf.steps):
            tool_name = step.tool
            params = step.params

            tool_def = ToolRegistry.get(tool_name)
            tool_fn = tool_def.handler if tool_def else None

            if tool_fn is None:
                all_succeeded = False
                results.append({
                    "step": i + 1,
                    "tool": tool_name,
                    "error": f"Unknown tool: {tool_name}",
                })
                continue

            try:
                raw = tool_fn(**params)
                parsed = json.loads(raw) if isinstance(raw, str) else raw
                step_ok = parsed.get("success", False)
                if not step_ok:
                    all_succeeded = False
                results.append({
                    "step": i + 1,
                    "tool": tool_name,
                    "success": step_ok,
                    "result": parsed,
                })
            except Exception as exc:
                all_succeeded = False
                results.append({
                    "step": i + 1,
                    "tool": tool_name,
                    "error": str(exc),
                })

        if all_succeeded:
            store.increment_run_count(name)

        return json.dumps({
            "success": all_succeeded,
            "workflow": name,
            "total_steps": len(wf.steps),
            "steps_succeeded": sum(1 for r in results if r.get("success")),
            "steps_failed": sum(1 for r in results if "error" in r or not r.get("success")),
            "results": results,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Run workflow failed")})
