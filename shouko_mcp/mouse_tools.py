"""
Mouse & Keyboard Tools — click, type_text, hotkey, scroll, drag, hover.
"""

from __future__ import annotations

import json
import logging

from shouko.actions.schema import (
    ClickAction,
    DragAction,
    HotkeyAction,
    HoverAction,
    MouseButton,
    ScrollAction,
    ScrollDirection,
    TypeAction,
)
from shouko_mcp.utils import (
    format_error,
    get_executor,
    get_session,
)

logger = logging.getLogger(__name__)


def click(
    x: int,
    y: int,
    button: str = "left",
    count: int = 1,
    modifiers: list[str] | None = None,
    reasoning: str = "",
) -> str:
    """Click at exact pixel coordinates on screen.

    Use this when you have precise coordinates from get_screen_info or
    find_element. For clicking by element name (fuzzy matched), use click_element instead.
    Coordinates are screen-absolute (0,0 = top-left).

    Args:
        x: X coordinate in pixels from the left edge of the screen.
        y: Y coordinate in pixels from the top edge of the screen.
        button: Mouse button — "left", "right", or "middle".
        count: Click count — 1 for single click, 2 for double click.
        modifiers: Modifier keys to hold during click — e.g. ["ctrl"], ["shift", "ctrl"].
        reasoning: Why you're clicking here (logged for debugging).

    Returns:
        JSON with success status, message, and the coordinates used.
    """
    try:
        action = ClickAction(
            x=x,
            y=y,
            button=MouseButton(button),
            count=count,
            modifiers=modifiers or [],
            reasoning=reasoning,
        )

        executor = get_executor()
        result = executor.execute(action)

        session = get_session()
        session.log_action(
            "click",
            {"x": x, "y": y, "button": button, "count": count, "reasoning": reasoning},
            result,
        )

        from shouko.core.window_manager import get_active_window as _get_act_win
        act_win = _get_act_win()
        verified_active_window = act_win.title if act_win else ""

        return json.dumps({
            "success": result["success"],
            "message": result["message"],
            "coordinates": {"x": x, "y": y},
            "button": button,
            "count": count,
            "verified_active_window": verified_active_window,
        })

    except Exception as exc:
        logger.error("Click failed at (%d, %d): %s", x, y, exc, exc_info=False)
        return json.dumps({"success": False, "error": format_error(exc, "Click failed")})


def type_text(
    text: str,
    human_like: bool = False,
    reasoning: str = "",
) -> str:
    """Type text via the keyboard.

    Types at the current cursor/focus position. Use click() first to
    focus an input field if needed.

    Args:
        text: The text to type. Supports special characters and newlines.
        human_like: If True, type with variable delays to mimic human typing.
        reasoning: Why you're typing this (for logging).

    Returns:
        JSON with success status and character count.
    """
    try:
        action = TypeAction(
            text=text,
            delay_ms=0,
            reasoning=reasoning,
        )

        executor = get_executor()
        original_mimicry = executor.human_mimicry
        if human_like:
            executor.human_mimicry = True

        result = executor.execute(action)

        executor.human_mimicry = original_mimicry

        session = get_session()
        session.log_action(
            "type_text",
            {"text_length": len(text), "human_like": human_like, "reasoning": reasoning},
            result,
        )

        return json.dumps({
            "success": result["success"],
            "message": result["message"],
            "characters_typed": len(text),
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Type failed")})


def hotkey(
    keys: list[str],
    reasoning: str = "",
) -> str:
    """Press a keyboard shortcut combination.

    Args:
        keys: List of keys to press simultaneously.
              Examples: ["ctrl", "s"], ["alt", "f4"], ["ctrl", "shift", "p"].
              Common keys: ctrl, alt, shift, enter, tab, escape, backspace,
              delete, up, down, left, right, home, end, pageup, pagedown,
              f1-f12, space, a-z, 0-9.
        reasoning: Why you're pressing this hotkey (for logging).

    Returns:
        JSON with success status and the key combination pressed.
    """
    try:
        action = HotkeyAction(
            keys=keys,
            reasoning=reasoning,
        )

        executor = get_executor()
        result = executor.execute(action)

        combo = "+".join(keys)
        session = get_session()
        session.log_action("hotkey", {"keys": keys, "reasoning": reasoning}, result)

        return json.dumps({
            "success": result["success"],
            "message": result["message"],
            "combination": combo,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Hotkey failed")})


def scroll(
    x: int,
    y: int,
    direction: str = "down",
    amount: int = 3,
    reasoning: str = "",
) -> str:
    """Scroll at a specific screen position.

    Args:
        x: X coordinate to scroll at.
        y: Y coordinate to scroll at.
        direction: Scroll direction — "up", "down", "left", or "right".
        amount: Number of scroll increments (typically 1-10).
        reasoning: Why you're scrolling (for logging).

    Returns:
        JSON with success status and scroll details.
    """
    try:
        action = ScrollAction(
            x=x,
            y=y,
            direction=ScrollDirection(direction),
            amount=amount,
            reasoning=reasoning,
        )

        executor = get_executor()
        result = executor.execute(action)

        session = get_session()
        session.log_action(
            "scroll",
            {"x": x, "y": y, "direction": direction, "amount": amount, "reasoning": reasoning},
            result,
        )

        return json.dumps({
            "success": result["success"],
            "message": result["message"],
            "position": {"x": x, "y": y},
            "direction": direction,
            "amount": amount,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Scroll failed")})


def drag(
    start_x: int,
    start_y: int,
    end_x: int,
    end_y: int,
    button: str = "left",
    duration_ms: int = 500,
    reasoning: str = "",
) -> str:
    """Drag from one screen position to another (click-hold-move-release).

    Args:
        start_x: Starting X coordinate.
        start_y: Starting Y coordinate.
        end_x: Ending X coordinate.
        end_y: Ending Y coordinate.
        button: Mouse button — "left", "right", or "middle".
        duration_ms: Duration of the drag in milliseconds.
        reasoning: Why you're dragging (for logging).

    Returns:
        JSON with success status and drag details.
    """
    try:
        action = DragAction(
            start_x=start_x,
            start_y=start_y,
            end_x=end_x,
            end_y=end_y,
            button=MouseButton(button),
            duration_ms=duration_ms,
            reasoning=reasoning,
        )

        executor = get_executor()
        result = executor.execute(action)

        session = get_session()
        session.log_action(
            "drag",
            {
                "start": {"x": start_x, "y": start_y},
                "end": {"x": end_x, "y": end_y},
                "reasoning": reasoning,
            },
            result,
        )

        from shouko.core.window_manager import get_active_window as _get_act_win
        act_win = _get_act_win()
        verified_active_window = act_win.title if act_win else ""

        return json.dumps({
            "success": result["success"],
            "message": result["message"],
            "start": {"x": start_x, "y": start_y},
            "end": {"x": end_x, "y": end_y},
            "verified_active_window": verified_active_window,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Drag failed")})


def hover(
    x: int,
    y: int,
    duration_ms: int = 500,
    reasoning: str = "",
) -> str:
    """Move the mouse to a position and hold (useful for triggering tooltips and hover menus).

    Args:
        x: X coordinate to hover at.
        y: Y coordinate to hover at.
        duration_ms: How long to hold the hover in milliseconds.
        reasoning: Why you're hovering here (for logging).

    Returns:
        JSON with success status and hover details.
    """
    try:
        action = HoverAction(
            x=x,
            y=y,
            duration_ms=duration_ms,
            reasoning=reasoning,
        )

        executor = get_executor()
        result = executor.execute(action)

        session = get_session()
        session.log_action(
            "hover",
            {"x": x, "y": y, "duration_ms": duration_ms, "reasoning": reasoning},
            result,
        )

        return json.dumps({
            "success": result["success"],
            "message": result["message"],
            "position": {"x": x, "y": y},
            "duration_ms": duration_ms,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Hover failed")})
