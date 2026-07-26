"""
Window Management Tools — active window, list, focus, resize, move, launch_app, open_url.
"""

from __future__ import annotations

import json
import logging

from shouko.core.window_manager import (
    focus_window as _focus_window,
    get_active_window as _get_active_window,
    launch_application as _launch_app,
    list_windows as _list_windows,
    minimize_maximize_window as _min_max_window,
    move_window as _move_window,
    open_url as _open_url,
    resize_window as _resize_window,
)
from shouko_mcp.utils import (
    format_error,
    get_session,
)

logger = logging.getLogger(__name__)


def get_active_window() -> str:
    """Get information about the currently focused window.

    Returns the window title, bounds, process name, and state
    (maximized/minimized). Use this to understand context before
    performing UI actions.

    Returns:
        JSON with active window information.
    """
    try:
        info = _get_active_window()
        if info is None:
            return json.dumps({"success": False, "message": "Could not determine active window"})

        session = get_session()
        session.log_action("get_active_window", {}, {"success": True, "title": info.title})

        return json.dumps({"success": True, **info.to_dict()})

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Get active window failed")})


def list_windows(include_hidden: bool = False) -> str:
    """List all open windows with their titles, bounds, and process info.

    Use this to find windows before focusing, resizing, or interacting
    with them.

    Args:
        include_hidden: If True, include non-visible windows.

    Returns:
        JSON with list of all open windows.
    """
    try:
        windows = _list_windows(include_hidden=include_hidden)

        session = get_session()
        session.log_action("list_windows", {"include_hidden": include_hidden}, {"success": True, "count": len(windows)})

        return json.dumps({
            "success": True,
            "count": len(windows),
            "windows": [w.to_dict() for w in windows],
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "List windows failed")})


def focus_window(title: str) -> str:
    """Bring a window to the foreground by title.

    Uses case-insensitive substring matching. For example,
    focus_window("notepad") will focus any window with "notepad"
    in its title.

    Args:
        title: Substring to match against window titles.

    Returns:
        JSON with success status and matched window title.
    """
    try:
        result = _focus_window(title)

        session = get_session()
        session.log_action("focus_window", {"title": title}, result)

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Focus window failed")})


def resize_window(title: str, width: int, height: int) -> str:
    """Resize a window to specific dimensions.

    Args:
        title: Substring to match against window titles.
        width: New width in pixels.
        height: New height in pixels.

    Returns:
        JSON with success status.
    """
    try:
        result = _resize_window(title, width, height)

        session = get_session()
        session.log_action("resize_window", {"title": title, "width": width, "height": height}, result)

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Resize window failed")})


def move_window(title: str, x: int, y: int) -> str:
    """Move a window to a new position on screen.

    Args:
        title: Substring to match against window titles.
        x: New left edge position in pixels.
        y: New top edge position in pixels.

    Returns:
        JSON with success status.
    """
    try:
        result = _move_window(title, x, y)

        session = get_session()
        session.log_action("move_window", {"title": title, "x": x, "y": y}, result)

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Move window failed")})


def minimize_maximize(title: str, action: str = "maximize") -> str:
    """Minimize, maximize, or restore a window.

    Args:
        title: Substring to match against window titles.
        action: One of "minimize", "maximize", or "restore".

    Returns:
        JSON with success status.
    """
    try:
        result = _min_max_window(title, action)

        session = get_session()
        session.log_action("minimize_maximize", {"title": title, "action": action}, result)

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Minimize/maximize failed")})


def launch_app(
    name_or_path: str,
    arguments: str = "",
    wait_ms: int = 2000,
) -> str:
    """Launch an application by name or path.

    Supports common app names ("notepad", "chrome", "calc", "code",
    "explorer", "paint", "terminal") or full executable paths.

    Args:
        name_or_path: Application name or full path to executable.
        arguments: Optional command-line arguments.
        wait_ms: Time to wait after launch for window to appear (ms).

    Returns:
        JSON with success status and process info.
    """
    try:
        result = _launch_app(name_or_path, arguments, wait_ms)

        session = get_session()
        session.log_action("launch_app", {"app": name_or_path, "args": arguments}, result)

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Launch app failed")})


def open_url(url: str, profile_name: str | None = None) -> str:
    """Open a URL in the default web browser.

    Args:
        url: The URL to open. Will auto-prepend https:// if no scheme.
        profile_name: Optional profile name to open the URL with.

    Returns:
        JSON with success status.
    """
    try:
        result = _open_url(url, profile_name=profile_name)

        session = get_session()
        session.log_action("open_url", {"url": url, "profile_name": profile_name}, result)

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Open URL failed")})
