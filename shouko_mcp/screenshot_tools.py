"""
Screenshot Tools — Screen capture, monitor listing, snapshot taking, diffing.
"""

from __future__ import annotations

import json
import logging
import mcp.types as t

from shouko.core.screen_capture import (
    capture_full,
    capture_region,
    list_monitors as _list_monitors,
)
from shouko_mcp.utils import (
    format_error,
    get_image_media_type,
    get_session,
    image_to_base64,
)

logger = logging.getLogger(__name__)


def screenshot(
    region_x: int | None = None,
    region_y: int | None = None,
    width: int | None = None,
    height: int | None = None,
    monitor_index: int = 1,
    format: str = "PNG",
    quality: int = 80,
    save_path: str | None = None,
) -> list[t.TextContent | t.ImageContent]:
    """Capture a screenshot of the screen.

    Returns a base64-encoded image inline as an MCP ImageContent object by default, 
    or saves to a file if save_path is provided.
    Capture the full screen by default, or a specific region by providing coordinates.

    Args:
        region_x: Left edge of the capture region (omit for full screen).
        region_y: Top edge of the capture region (omit for full screen).
        width: Width of the capture region in pixels.
        height: Height of the capture region in pixels.
        monitor_index: Which monitor to capture (1-based, 1 = primary). Use list_monitors to see available monitors.
        format: Image format — "PNG" (lossless) or "JPEG" (smaller).
        quality: JPEG quality 1-100 (ignored for PNG).
        save_path: Optional local file path (e.g. "C:\\temp\\screen.png") to save the image.

    Returns:
        List containing JSON metadata and/or the inline screenshot image.
    """
    try:
        if region_x is not None and region_y is not None and width and height:
            img = capture_region(region_x, region_y, width, height)
            region_info = f"{width}×{height} at ({region_x}, {region_y})"
        else:
            img = capture_full(monitor_index=monitor_index)
            screen_w, screen_h = img.size
            region_info = f"full screen {screen_w}×{screen_h} (monitor {monitor_index})"

        session = get_session()

        if save_path:
            import os
            dir_name = os.path.dirname(os.path.abspath(save_path))
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)
            img.save(save_path)
            session.log_action("screenshot", {"region": region_info, "save_path": save_path}, {"success": True})
            return [t.TextContent(type="text", text=json.dumps({
                "success": True,
                "saved_to": save_path,
                "width": img.size[0],
                "height": img.size[1],
                "region": region_info,
            }))]

        b64 = image_to_base64(img, fmt=format, quality=quality)
        media_type = get_image_media_type(format)
        session.log_action("screenshot", {"region": region_info}, {"success": True})

        return [
            t.TextContent(type="text", text=json.dumps({
                "success": True,
                "width": img.size[0],
                "height": img.size[1],
                "region": region_info,
            })),
            t.ImageContent(type="image", data=b64, mimeType=media_type)
        ]

    except Exception as exc:
        return [t.TextContent(type="text", text=json.dumps({"success": False, "error": format_error(exc, "Screenshot capture failed")}))]


def list_monitors() -> str:
    """List all connected monitors with their dimensions and positions.

    Useful for multi-monitor setups — use the monitor index with
    the screenshot tool to capture from a specific monitor.

    Returns:
        JSON with list of monitors (index, position, size).
    """
    try:
        monitors = _list_monitors()
        return json.dumps({
            "success": True,
            "count": len(monitors),
            "monitors": monitors,
        })
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "List monitors failed")})


def take_snapshot(name: str) -> str:
    """Save a named screenshot of the current screen for later comparison.

    Use this BEFORE performing an action so you can compare the screen
    state before and after with compare_snapshots() or verify_action().

    Args:
        name: A descriptive name for this snapshot (e.g. "before_click",
              "after_save", "initial_state"). Must be unique within the session.

    Returns:
        JSON with success status, snapshot name, and screen dimensions.
    """
    try:
        img = capture_full()
        session = get_session()
        session.snapshots[name] = img
        session.log_action("take_snapshot", {"name": name}, {"success": True})

        return json.dumps({
            "success": True,
            "name": name,
            "width": img.size[0],
            "height": img.size[1],
            "total_snapshots": len(session.snapshots),
            "available_snapshots": list(session.snapshots.keys()),
        })
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Take snapshot failed")})


def compare_snapshots(
    before_name: str,
    after_name: str = "",
    sensitivity: float = 0.5,
) -> str:
    """Compare two named snapshots to detect what changed on screen.

    If after_name is omitted, captures the current screen as the "after" state.
    Returns both pixel-level and semantic (text/element) differences.

    Args:
        before_name: Name of the "before" snapshot (taken with take_snapshot).
        after_name: Name of the "after" snapshot. If empty, captures current screen.
        sensitivity: Change threshold as percentage (0.0 = any pixel, 100.0 = total).

    Returns:
        JSON with changed status, changed_percentage, changed_regions, and semantic_diff.
    """
    try:
        from shouko.core.screen_diff import compute_diff
        from shouko_mcp.element_tools import _scan_screen

        session = get_session()
        before_img = session.snapshots.get(before_name)
        if before_img is None:
            return json.dumps({
                "success": False,
                "error": f"Snapshot '{before_name}' not found. Available: {list(session.snapshots.keys())}",
            })

        if after_name:
            after_img = session.snapshots.get(after_name)
            if after_img is None:
                return json.dumps({
                    "success": False,
                    "error": f"Snapshot '{after_name}' not found. Available: {list(session.snapshots.keys())}",
                })
        else:
            after_img = capture_full()

        before_text = None
        after_text = None
        before_title = ""
        after_title = ""
        try:
            _, _, before_tm, before_title = _scan_screen()
            before_text = before_tm.to_compact_text()
        except Exception:
            pass
        try:
            _, _, after_tm, after_title = _scan_screen()
            after_text = after_tm.to_compact_text()
        except Exception:
            pass

        diff_result = compute_diff(
            before_img, after_img,
            before_text_map=before_text,
            after_text_map=after_text,
            before_window_title=before_title,
            after_window_title=after_title,
        )

        regions_json = []
        for r in diff_result.regions[:10]:
            regions_json.append({
                "bounds": {"left": r.bounds[0], "top": r.bounds[1], "right": r.bounds[2], "bottom": r.bounds[3]},
                "size": f"{r.width}×{r.height}",
                "pixel_count": r.pixel_count,
                "intensity": r.change_intensity,
            })

        semantic_json = {}
        if diff_result.semantic:
            s = diff_result.semantic
            semantic_json = {
                "changed": s.changed,
                "window_title_changed": s.window_title_changed,
                "window_before": s.window_title_before,
                "window_after": s.window_title_after,
                "text_added": s.text_added[:10],
                "text_removed": s.text_removed[:10],
                "element_count_changed": s.element_count_changed,
                "elements_before": s.element_count_before,
                "elements_after": s.element_count_after,
                "summary": s.summary,
            }

        session.log_action("compare_snapshots", {
            "before": before_name, "after": after_name or "(current)",
        }, {"success": True, "changed": diff_result.changed})

        return json.dumps({
            "success": True,
            "changed": diff_result.changed,
            "changed_percentage": diff_result.changed_percentage,
            "total_pixels_changed": diff_result.total_pixels_changed,
            "changed_regions": regions_json,
            "semantic_diff": semantic_json,
            "summary": diff_result.summary,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Compare snapshots failed")})


def get_screen_diff(
    sensitivity: float = 0.5,
) -> list[t.TextContent | t.ImageContent]:
    """Capture a screenshot, compare to the last snapshot, and return a visual diff.

    Automatically compares the current screen against the most recent
    snapshot taken with take_snapshot(). Returns both the diff analysis
    and a visual overlay image highlighting changed regions.

    Args:
        sensitivity: Minimum percentage of pixels that must differ to count as changed.

    Returns:
        JSON diff analysis and an annotated image with changed regions highlighted in red.
    """
    try:
        from shouko.core.screen_diff import compute_diff, create_diff_visualization

        session = get_session()
        if not session.snapshots:
            return [t.TextContent(type="text", text=json.dumps({
                "success": False,
                "error": "No snapshots taken yet. Call take_snapshot() first.",
            }))]

        last_name = list(session.snapshots.keys())[-1]
        before_img = session.snapshots[last_name]
        after_img = capture_full()

        diff_result = compute_diff(before_img, after_img)

        viz_img = create_diff_visualization(before_img, after_img, diff_result)
        b64 = image_to_base64(viz_img, fmt="JPEG", quality=85)
        media_type = get_image_media_type("JPEG")

        regions_json = []
        for r in diff_result.regions[:10]:
            regions_json.append({
                "bounds": {"left": r.bounds[0], "top": r.bounds[1], "right": r.bounds[2], "bottom": r.bounds[3]},
                "size": f"{r.width}×{r.height}",
                "intensity": r.change_intensity,
            })

        session.log_action("get_screen_diff", {"snapshot": last_name}, {
            "success": True, "changed": diff_result.changed,
        })

        return [
            t.TextContent(type="text", text=json.dumps({
                "success": True,
                "compared_against": last_name,
                "changed": diff_result.changed,
                "changed_percentage": diff_result.changed_percentage,
                "changed_regions": regions_json,
                "summary": diff_result.summary,
            })),
            t.ImageContent(type="image", data=b64, mimeType=media_type),
        ]

    except Exception as exc:
        return [t.TextContent(type="text", text=json.dumps({
            "success": False, "error": format_error(exc, "Screen diff failed"),
        }))]
