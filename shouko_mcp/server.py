"""
Shouko MCP Server — expose Universal AI Computer Control as MCP tools.

This server lets any MCP-compatible AI agent (Claude Desktop, Cursor,
Cline, Hermes, etc.) control a computer with pixel-precise UI interactions.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

from mcp.server.fastmcp import FastMCP

from shouko import __version__ as shouko_version
from shouko.config import config
from shouko.core.accessibility import get_ui_tree
from shouko.core.screen_capture import get_screen_size
from shouko.core.text_map import build_text_map
from shouko.core.window_manager import get_active_window as _get_active_window
from shouko.tools import ToolRegistry, ToolDef

from shouko_mcp.utils import get_session

# Import tools from modular sub-modules
from shouko_mcp.screenshot_tools import (
    screenshot, list_monitors, take_snapshot, compare_snapshots, get_screen_diff,
)
from shouko_mcp.mouse_tools import (
    click, type_text, hotkey, scroll, drag, hover,
)
from shouko_mcp.window_tools import (
    get_active_window, list_windows, focus_window, resize_window,
    move_window, minimize_maximize, launch_app, open_url,
)
from shouko_mcp.element_tools import (
    get_screen_info, find_element, click_element, wait_for_element,
    detect_elements_visual, get_screen_info_enhanced, vlm_analyze, vlm_locate_element,
)
from shouko_mcp.action_tools import (
    execute_actions, get_mouse_position, get_action_history, verify_action,
    smart_click, smart_type, find_element_relative, find_element_near,
    get_system_info, list_processes,
)
from shouko_mcp.paint_tools import paint_preset, paint_image
from shouko_mcp.workflow_tools import (
    create_workflow, list_workflows, get_workflow, delete_workflow, run_workflow,
)
from shouko_mcp.memory_tools import (
    remember_action, query_knowledge, recall_related_apps, memory_summary, app_action_history,
)
from shouko_mcp.task_tools import (
    start_task, get_task_status, cancel_task, list_tasks,
)
from shouko_mcp.clipboard_tools import clipboard_read, clipboard_write
from shouko_mcp.planner_tool import shouko_planner
from shouko_mcp.browser_tools import (
    browser_query, browser_get_page_info, browser_execute_js,
    browser_wait_for, browser_click, browser_type, browser_navigate,
)

logger = logging.getLogger(__name__)

# ── MCP Server Instance ─────────────────────────────────────

mcp = FastMCP(
    "shouko",
    instructions=(
        "Universal AI Computer Control — let any AI agent control a "
        "computer with pixel-precise UI interactions. Capture screenshots, "
        "read UI elements, click, type, scroll, drag, and more."
    ),
)

# Comprehensive list of all registered tool functions
ALL_TOOLS = [
    screenshot, list_monitors, take_snapshot, compare_snapshots, get_screen_diff,
    click, type_text, hotkey, scroll, drag, hover,
    get_active_window, list_windows, focus_window, resize_window,
    move_window, minimize_maximize, launch_app, open_url,
    get_screen_info, find_element, click_element, wait_for_element,
    detect_elements_visual, get_screen_info_enhanced, vlm_analyze, vlm_locate_element,
    execute_actions, get_mouse_position, get_action_history, verify_action,
    smart_click, smart_type, find_element_relative, find_element_near,
    get_system_info, list_processes,
    paint_preset, paint_image,
    create_workflow, list_workflows, get_workflow, delete_workflow, run_workflow,
    remember_action, query_knowledge, recall_related_apps, memory_summary, app_action_history,
    start_task, get_task_status, cancel_task, list_tasks,
    clipboard_read, clipboard_write,
    shouko_planner,
    browser_query, browser_get_page_info, browser_execute_js,
    browser_wait_for, browser_click, browser_type, browser_navigate,
]

# Register all tool handlers with FastMCP and ToolRegistry
for tool_fn in ALL_TOOLS:
    mcp.tool()(tool_fn)
    ToolRegistry.register(ToolDef(
        name=tool_fn.__name__,
        description=tool_fn.__doc__ or "",
        handler=tool_fn,
    ))

logger.info("Registered %d tools in FastMCP & ToolRegistry", len(ALL_TOOLS))


# ═══════════════════════════════════════════════════════════════
#  RESOURCES
# ═══════════════════════════════════════════════════════════════

@mcp.resource("shouko://screen/text-map")
def screen_text_map() -> str:
    """Live text map of the current screen state."""
    try:
        screen_w, screen_h = get_screen_size()
        ui_elements = get_ui_tree()
        active_window = ""
        if ui_elements and ui_elements[0].name:
            active_window = ui_elements[0].name

        text_map = build_text_map(
            screen_width=screen_w,
            screen_height=screen_h,
            ui_elements=ui_elements,
            active_window=active_window,
        )
        return text_map.to_compact_text()
    except Exception as exc:
        return f"Error reading screen: {exc}"


@mcp.resource("shouko://config")
def shouko_config() -> str:
    """Current Shouko configuration."""
    return json.dumps(
        {
            "mode": config.shouko.mode,
            "grid_mode": config.shouko.grid_mode,
            "safe_mode": config.shouko.safe_mode,
            "max_iterations": config.shouko.max_iterations,
            "human_mimicry": config.shouko.human_mimicry,
            "action_delay_ms": config.shouko.action_delay_ms,
            "screenshot_quality": config.shouko.screenshot_quality,
        },
        indent=2,
    )


@mcp.resource("shouko://screen/active-window")
def active_window_resource() -> str:
    """Information about the currently focused window."""
    try:
        info = _get_active_window()
        if info:
            return json.dumps(info.to_dict(), indent=2)
        return json.dumps({"error": "Could not determine active window"})
    except Exception as exc:
        return f"Error: {exc}"


@mcp.resource("shouko://history/actions")
def action_history_resource() -> str:
    """Recent action history log."""
    try:
        session = get_session()
        actions = session.get_recent_actions(50)
        return json.dumps({"actions": actions, "count": len(actions)}, indent=2, default=str)
    except Exception as exc:
        return f"Error: {exc}"


@mcp.resource("shouko://system/monitors")
def monitors_resource() -> str:
    """Information about connected monitors."""
    try:
        from shouko.core.screen_capture import list_monitors as _list_monitors
        monitors = _list_monitors()
        return json.dumps({"monitors": monitors, "count": len(monitors)}, indent=2)
    except Exception as exc:
        return f"Error: {exc}"


# ═══════════════════════════════════════════════════════════════
#  PROMPTS
# ═══════════════════════════════════════════════════════════════

@mcp.prompt()
def computer_control_guide() -> str:
    """Best practices for controlling a computer with Shouko."""
    return """# Shouko — Computer Control Best Practices

## Recommended Workflow

1. **Understand context first**
   - Call `get_active_window` to see what app is focused
   - Call `get_screen_info` to see all interactive elements
   - Call `list_windows` if you need to switch between apps

2. **Use smart targeting over raw coordinates**
   - Prefer `click_element(name="Save")` over `click(x=500, y=300)`
   - Use `find_element(name="Submit", element_type="button")` to locate elements
   - Smart targeting uses fuzzy matching — exact text isn't required

3. **Wait for UI changes**
   - After launching an app: `wait_for_element("window title")`
   - After clicking a menu: `wait_for_element("menu item name")`
   - After navigation: `wait_for_element("expected element")`

4. **Use keyboard shortcuts when possible**
   - `hotkey(["ctrl", "s"])` is faster and more reliable than clicking Save
   - `hotkey(["ctrl", "c"])` then `clipboard_read()` to extract text
   - `hotkey(["ctrl", "v"])` after `clipboard_write(text)` to paste

5. **Manage windows efficiently**
   - `focus_window("app name")` to switch between apps
   - `launch_app("notepad")` to start applications
   - `open_url("https://example.com")` for web navigation

6. **Verify your actions**
   - Take a `screenshot` after important actions to verify the result
   - Check `get_action_history()` if you're unsure what happened
"""


# ═══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════

def main():
    """Run the Shouko MCP server.

    Supports three transport modes for maximum compatibility:
      - stdio:            Claude Code, Claude Desktop, Cursor, Hermes,
                          OpenClaw (local), OpenCode (local)
      - sse:              Legacy SSE-based clients
      - streamable-http:  OpenCode (remote), OpenClaw (remote), web clients
    """
    parser = argparse.ArgumentParser(
        description="Shouko MCP Server — Universal AI Computer Control via MCP",
        epilog="Examples:\n"
               "  shouko-mcp                          # stdio (for Claude Desktop)\n"
               "  shouko-mcp --transport sse --port 8765  # SSE transport\n"
               "  shouko-mcp --transport streamable-http  # HTTP transport\n"
               "  shouko-mcp --safe-mode false            # disable safe mode\n"
               "  shouko-mcp --verbose                    # debug logging",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"Shouko {shouko_version}",
        help="Show version and exit",
    )
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse", "streamable-http"],
        default="stdio",
        help="MCP transport mode (default: stdio)",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host to bind for SSE/HTTP transports (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="Port for SSE/HTTP transports (default: 8765)",
    )
    parser.add_argument(
        "--path",
        type=str,
        default="/mcp",
        help="URL path for streamable-http transport (default: /mcp)",
    )
    parser.add_argument(
        "--safe-mode",
        type=str,
        choices=["true", "false"],
        default=None,
        help="Override safe mode (true/false). Default: from SHOUKO_SAFE_MODE env var.",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug-level logging",
    )
    args = parser.parse_args()

    if args.safe_mode is not None:
        config.shouko.safe_mode = args.safe_mode == "true"

    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        stream=sys.stderr,
    )

    logger.info(
        "Starting Shouko MCP server (transport=%s, safe_mode=%s, verbose=%s)",
        args.transport,
        config.shouko.safe_mode,
        args.verbose,
    )

    if args.transport == "sse":
        mcp.run(transport="sse", host=args.host, port=args.port)
    elif args.transport == "streamable-http":
        mcp.run(
            transport="streamable-http",
            host=args.host,
            port=args.port,
            path=args.path,
        )
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
