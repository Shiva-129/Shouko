"""
Paint Tools — MS Paint presets and image sketching automation.
"""

from __future__ import annotations

import json
import logging
import time

from shouko.actions.artistic_painter import ArtisticPainter
from shouko.core.screen_capture import get_screen_size
from shouko.core.window_manager import launch_application as _launch_app, list_windows, minimize_maximize_window
from shouko_mcp.utils import (
    format_error,
    get_session,
)

logger = logging.getLogger(__name__)


def paint_preset(preset_name: str) -> str:
    """Paint a preset design on screen inside MS Paint.

    Launches Paint, matches the screen, and draws beautiful geometric
    preset designs using vector brush strokes.

    Args:
        preset_name: The design to draw ("rose", "galaxy", "mountains", "house", "peacock").

    Returns:
        JSON with success status and drawing stroke details.
    """
    try:
        _launch_app("mspaint", wait_ms=1000)
        minimize_maximize_window("Paint", "maximize")
        time.sleep(0.5)

        screen_w, screen_h = get_screen_size()
        cx = screen_w // 2
        cy = max(300, int(screen_h * 0.55))

        painter = ArtisticPainter()
        result = painter.draw_preset(preset_name, (cx, cy))

        session = get_session()
        session.log_action("paint_preset", {"preset": preset_name}, result)

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Paint preset failed")})


def paint_image(image_path: str, max_strokes: int = 500) -> str:
    """Sketch the outline of an image file on screen inside MS Paint.

    Launches Paint, loads the image from disk, extracts its outline
    contours using edge detection, and draws the sketch using Shouko's
    brush stroke coordinates.

    Args:
        image_path: Absolute path to the source image file to sketch.
        max_strokes: Maximum brush strokes to draw (default 500).

    Returns:
        JSON with success status and drawing stroke details.
    """
    try:
        _launch_app("mspaint", wait_ms=1000)
        minimize_maximize_window("Paint", "maximize")
        time.sleep(0.5)

        paint_win = None
        for w in list_windows():
            if "paint" in w.title.lower():
                paint_win = w
                break

        if paint_win and paint_win.bounds:
            l, t, r, b = paint_win.bounds
            win_w, win_h = max(100, r - l), max(100, b - t)
            left = l + max(140, int(win_w * 0.08))
            top = t + max(240, int(win_h * 0.24))
            right = l + min(win_w - 80, int(win_w * 0.94))
            bottom = t + min(win_h - 80, int(win_h * 0.90))
        else:
            screen_w, screen_h = get_screen_size()
            left = max(140, int(screen_w * 0.08))
            top = max(240, int(screen_h * 0.24))
            right = min(screen_w - 80, int(screen_w * 0.94))
            bottom = min(screen_h - 80, int(screen_h * 0.90))

        canvas_bounds = (left, top, right, bottom)

        # Directly instantiate ArtisticPainter without unnecessary importlib.reload hack
        painter = ArtisticPainter()
        result = painter.draw_image(image_path, canvas_bounds, max_strokes=max_strokes)

        session = get_session()
        session.log_action("paint_image", {"image_path": image_path, "max_strokes": max_strokes}, result)

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Paint image failed")})
