"""
Action Tools — Batch execution, self-healing smart actions, action verification, history, spatial queries, system inspection.
"""

from __future__ import annotations

import json
import logging
import time
import mcp.types as t

from shouko.actions.schema import ClickAction, HotkeyAction, MouseButton, TypeAction
from shouko.core.clipboard import read_clipboard as _clipboard_read
from shouko.core.element_finder import (
    click_element_by_name,
    get_mouse_position as _get_mouse_position,
)
from shouko.core.screen_capture import capture_full, list_monitors as _list_monitors, get_screen_size
from shouko.memory.tools import record_strategy_performance as _record_strategy
from shouko_mcp.utils import (
    format_error,
    get_executor,
    get_image_media_type,
    get_session,
    image_to_base64,
)

logger = logging.getLogger(__name__)


def execute_actions(actions: list[dict]) -> list[t.TextContent | t.ImageContent]:
    """Execute a list of UI actions sequentially in a single tool call, returning step results and a final screenshot.

    Args:
        actions: A list of dicts with an "action" key.

    Returns:
        List containing TextContent JSON results and ImageContent screenshot.
    """
    from shouko.actions.schema import parse_action

    executor = get_executor()
    results = []
    session = get_session()

    def get_final_result(success: bool, error: str | None = None, executed: int = 0):
        try:
            img = capture_full()
            b64 = image_to_base64(img, fmt="JPEG", quality=80)
            media_type = get_image_media_type("JPEG")
            img_content = t.ImageContent(type="image", data=b64, mimeType=media_type)
        except Exception as e:
            img_content = t.TextContent(type="text", text=f"Failed to capture final screenshot: {e}")

        metadata = {
            "success": success,
            "results": results,
            "actions_executed": executed,
        }
        if error:
            metadata["error"] = error

        return [
            t.TextContent(type="text", text=json.dumps(metadata)),
            img_content
        ]

    for idx, act_dict in enumerate(actions):
        try:
            if act_dict.get("action") == "launch_app":
                act_dict["action"] = "launch"
            elif act_dict.get("action") == "clipboard_write":
                act_dict["action"] = "clipboard"
                act_dict["mode"] = "write"
            elif act_dict.get("action") == "clipboard_read":
                act_dict["action"] = "clipboard"
                act_dict["mode"] = "read"

            action_obj = parse_action(act_dict)
        except Exception as exc:
            err_msg = f"Failed to parse action at index {idx}: {exc}"
            logger.error(err_msg)
            return get_final_result(success=False, error=err_msg, executed=idx)

        res = executor.execute(action_obj)
        results.append(res)
        session.log_action(f"batch_{action_obj.action}", act_dict, res)

        if not res.get("success", False):
            err_msg = f"Action at index {idx} ({action_obj.action}) failed: {res.get('message', '')}"
            return get_final_result(success=False, error=err_msg, executed=idx + 1)

    return get_final_result(success=True, executed=len(actions))


def get_mouse_position() -> str:
    """Get the current mouse cursor position.

    Returns:
        JSON with x, y coordinates of the mouse cursor.
    """
    try:
        result = _get_mouse_position()
        return json.dumps(result)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Get mouse position failed")})


def get_action_history(count: int = 20) -> str:
    """Get the recent action history log.

    Args:
        count: Number of recent actions to return (default 20).

    Returns:
        JSON with list of recent actions.
    """
    try:
        session = get_session()
        actions = session.get_recent_actions(count)
        return json.dumps({
            "success": True,
            "count": len(actions),
            "actions": actions,
        }, default=str)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Get action history failed")})


def verify_action(
    expected_change: str = "",
    expected_text: str = "",
    timeout_ms: int = 2000,
) -> str:
    """Verify that the last action had the expected effect on screen.

    Compares current screen against the most recent snapshot.

    Args:
        expected_change: Type of change expected ("any", "window_changed", "text_appeared", etc.).
        expected_text: Specific text that should now be visible.
        timeout_ms: How long to wait for the change (default 2000ms).

    Returns:
        JSON with verified status, what changed, and confidence assessment.
    """
    try:
        from shouko.core.screen_diff import compute_diff
        from shouko_mcp.element_tools import _scan_screen

        session = get_session()
        if not session.snapshots:
            return json.dumps({
                "success": False,
                "error": "No snapshots taken. Call take_snapshot() before your action, then verify_action() after.",
            })

        last_name = list(session.snapshots.keys())[-1]
        before_img = session.snapshots[last_name]

        deadline = time.time() + timeout_ms / 1000
        verified = False
        diff_result = None
        after_text = ""

        while time.time() < deadline:
            after_img = capture_full()

            try:
                _, _, after_tm, after_title = _scan_screen()
                after_text = after_tm.to_compact_text()
            except Exception:
                after_title = ""

            diff_result = compute_diff(before_img, after_img, after_text_map=after_text, after_window_title=after_title)

            if expected_change == "any" and diff_result.changed:
                verified = True
                break
            elif expected_change == "window_changed" and diff_result.semantic and diff_result.semantic.window_title_changed:
                verified = True
                break
            elif expected_change == "text_appeared" and expected_text:
                if expected_text.lower() in after_text.lower():
                    verified = True
                    break
            elif expected_change == "elements_changed" and diff_result.semantic and diff_result.semantic.element_count_changed:
                verified = True
                break
            elif expected_change == "dialog_opened" and diff_result.semantic:
                sem = diff_result.semantic
                if sem.element_count_changed and sem.element_count_after > sem.element_count_before:
                    verified = True
                    break
            elif not expected_change and diff_result.changed:
                verified = True
                break

            time.sleep(0.25)

        result = {
            "success": True,
            "verified": verified,
            "compared_against_snapshot": last_name,
            "expected_change": expected_change or "any",
        }

        if diff_result:
            result["screen_changed"] = diff_result.changed
            result["changed_percentage"] = diff_result.changed_percentage
            result["summary"] = diff_result.summary
            if diff_result.semantic:
                result["semantic_summary"] = diff_result.semantic.summary

        if expected_text:
            result["expected_text_found"] = expected_text.lower() in after_text.lower()

        if not verified:
            result["recommendation"] = (
                "Action may not have had the expected effect. "
                "Consider retrying or using a different approach."
            )

        session.log_action("verify_action", {
            "expected_change": expected_change, "expected_text": expected_text,
        }, {"success": True, "verified": verified})

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Verify action failed")})


def smart_click(
    target: str,
    element_type: str | None = None,
    button: str = "left",
    verify: bool = True,
    max_retries: int = 4,
    reasoning: str = "",
) -> str:
    """Self-healing click — finds an element using multiple strategies and auto-retries.

    Args:
        target: The text label or name of the element to click.
        element_type: Optional type filter.
        button: Mouse button.
        verify: If True, verify the click changed screen state.
        max_retries: Maximum retry attempts across strategies.
        reasoning: Why you're clicking.

    Returns:
        JSON with success status, method_used, retries, coordinates.
    """
    try:
        session = get_session()
        executor = get_executor()
        attempts = []
        click_x, click_y = 0, 0
        method_used = ""

        current_app = ""
        try:
            from shouko.core.window_manager import get_active_window as _get_win
            win = _get_win()
            if win:
                current_app = win.process_name or win.title
        except Exception:
            pass

        strategy_order = ["accessibility", "ocr", "vlm", "vision"]
        if current_app:
            try:
                from shouko.memory.semantic_graph import SemanticGraph
                sg = SemanticGraph()
                patterns = sg.get_app_patterns(current_app)
                if patterns:
                    strategy_scores = {s: 1.0 for s in strategy_order}
                    for rel_type, elements in patterns.get("patterns", {}).items():
                        if rel_type in ("opens", "selects"):
                            for el in elements:
                                el_id = f"{current_app.lower().replace(' ', '_')}__strategy_"
                                for s in strategy_order:
                                    sid = el_id + s
                                    sg_rels = sg.query(sid)
                                    for r in sg_rels:
                                        if r.properties.get("success"):
                                            strategy_scores[s] = strategy_scores.get(s, 1.0) + r.weight * 0.5
                                        elif r.properties.get("success") is False:
                                            strategy_scores[s] = strategy_scores.get(s, 1.0) - r.weight * 0.3
                    strategy_order = sorted(strategy_order, key=lambda s: -strategy_scores.get(s, 1.0))
            except Exception:
                pass

        before_img = None
        if verify:
            before_img = capture_full()

        for attempt in range(max_retries):
            strategy_name = strategy_order[attempt % len(strategy_order)]

            if strategy_name == "accessibility":
                try:
                    strat_start = time.time()
                    find_result = click_element_by_name(
                        name=target,
                        element_type=element_type,
                        button=button,
                    )
                    strat_duration = int((time.time() - strat_start) * 1000)
                    if find_result["success"]:
                        click_x = find_result["click_x"]
                        click_y = find_result["click_y"]
                        method_used = "accessibility"

                        action = ClickAction(
                            x=click_x, y=click_y,
                            button=MouseButton(button), count=1,
                            reasoning=reasoning or f"Smart click '{target}'",
                        )
                        exec_result = executor.execute(action)
                        if exec_result["success"]:
                            attempts.append({"strategy": "accessibility", "success": True})
                            if current_app:
                                _record_strategy(current_app, "accessibility", target, True, strat_duration)
                            break
                    attempts.append({"strategy": "accessibility", "success": False, "reason": find_result.get("message", "Not found")})
                    if current_app:
                        _record_strategy(current_app, "accessibility", target, False, strat_duration)
                except Exception as e:
                    attempts.append({"strategy": "accessibility", "error": str(e)})

            elif strategy_name == "ocr":
                try:
                    strat_start = time.time()
                    from shouko.core.ocr_engine import extract_text
                    img = capture_full()
                    ocr_results = extract_text(img)
                    target_lower = target.lower()

                    best_match = None
                    best_score = 0
                    for ocr in ocr_results:
                        text = ocr.text.strip().lower()
                        if target_lower in text or text in target_lower:
                            score = len(target_lower) / max(len(text), 1)
                            if score > best_score:
                                best_score = score
                                best_match = ocr

                    strat_duration = int((time.time() - strat_start) * 1000)
                    if best_match:
                        click_x = (best_match.bounds[0] + best_match.bounds[2]) // 2
                        click_y = (best_match.bounds[1] + best_match.bounds[3]) // 2
                        method_used = "ocr"

                        action = ClickAction(
                            x=click_x, y=click_y,
                            button=MouseButton(button), count=1,
                            reasoning=reasoning or f"Smart click (OCR) '{target}'",
                        )
                        exec_result = executor.execute(action)
                        if exec_result["success"]:
                            attempts.append({"strategy": "ocr", "success": True, "matched_text": best_match.text})
                            if current_app:
                                _record_strategy(current_app, "ocr", target, True, strat_duration)
                            break
                    attempts.append({"strategy": "ocr", "success": False, "reason": "No OCR match found"})
                    if current_app:
                        _record_strategy(current_app, "ocr", target, False, strat_duration)
                except Exception as e:
                    attempts.append({"strategy": "ocr", "error": str(e)})

            elif strategy_name == "vlm":
                try:
                    strat_start = time.time()
                    from shouko.core.vlm_engine import get_vlm_engine
                    vlm = get_vlm_engine()
                    img = capture_full()
                    vlm_element = vlm.locate_element(img, target)

                    strat_duration = int((time.time() - strat_start) * 1000)
                    if vlm_element:
                        click_x = vlm_element.center[0]
                        click_y = vlm_element.center[1]
                        method_used = "vlm"

                        action = ClickAction(
                            x=click_x, y=click_y,
                            button=MouseButton(button), count=1,
                            reasoning=reasoning or f"Smart click (VLM) '{target}'",
                        )
                        exec_result = executor.execute(action)
                        if exec_result["success"]:
                            attempts.append({"strategy": "vlm", "success": True, "matched_text": vlm_element.text})
                            if current_app:
                                _record_strategy(current_app, "vlm", target, True, strat_duration)
                            break
                    attempts.append({"strategy": "vlm", "success": False, "reason": "No VLM match found"})
                    if current_app:
                        _record_strategy(current_app, "vlm", target, False, strat_duration)
                except Exception as e:
                    attempts.append({"strategy": "vlm", "error": str(e)})

            elif strategy_name == "vision":
                try:
                    strat_start = time.time()
                    from shouko.core.vision_detector import full_vision_detect
                    img = capture_full()
                    vision_elements = full_vision_detect(img)

                    target_lower = target.lower()
                    best_el = None
                    best_score = 0
                    for el in vision_elements:
                        if el.text and target_lower in el.text.lower():
                            score = len(target_lower) / max(len(el.text), 1)
                            if score > best_score:
                                best_score = score
                                best_el = el

                    strat_duration = int((time.time() - strat_start) * 1000)
                    if best_el:
                        click_x = best_el.center[0]
                        click_y = best_el.center[1]
                        method_used = "vision"

                        action = ClickAction(
                            x=click_x, y=click_y,
                            button=MouseButton(button), count=1,
                            reasoning=reasoning or f"Smart click (vision) '{target}'",
                        )
                        exec_result = executor.execute(action)
                        if exec_result["success"]:
                            attempts.append({"strategy": "vision", "success": True, "matched_text": best_el.text})
                            if current_app:
                                _record_strategy(current_app, "vision", target, True, strat_duration)
                            break
                    attempts.append({"strategy": "vision", "success": False, "reason": "No vision match found"})
                    if current_app:
                        _record_strategy(current_app, "vision", target, False, strat_duration)
                except Exception as e:
                    attempts.append({"strategy": "vision", "error": str(e)})

        success = any(a.get("success") for a in attempts)

        verification = None
        if verify and success and before_img:
            time.sleep(0.3)
            from shouko.core.screen_diff import has_changed
            after_img = capture_full()
            screen_changed = has_changed(before_img, after_img)
            verification = {
                "screen_changed": screen_changed,
                "confidence": "high" if screen_changed else "low",
            }
            if not screen_changed:
                verification["warning"] = "Click executed but no visible screen change detected"

        session.log_action("smart_click", {
            "target": target, "method": method_used, "verify": verify,
        }, {"success": success, "attempts": len(attempts)})

        return json.dumps({
            "success": success,
            "target": target,
            "method_used": method_used,
            "coordinates": {"x": click_x, "y": click_y} if success else None,
            "attempts": attempts,
            "total_retries": len(attempts),
            "verification": verification,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Smart click failed")})


def smart_type(
    text: str,
    target_field: str = "",
    clear_first: bool = False,
    verify: bool = True,
    reasoning: str = "",
) -> str:
    """Self-healing type — optionally finds and focuses an input field first, then types.

    Args:
        text: The text to type.
        target_field: Name of input field to focus first.
        clear_first: If True, select all and delete before typing.
        verify: If True, verify text via clipboard.
        reasoning: Why you're typing.

    Returns:
        JSON with success status and verification.
    """
    try:
        session = get_session()
        executor = get_executor()
        field_result = None

        if target_field:
            smart_click_raw = smart_click(
                target=target_field,
                element_type="text_input",
                verify=False,
            )
            field_result = json.loads(smart_click_raw)
            if not field_result["success"]:
                smart_click_raw = smart_click(
                    target=target_field,
                    verify=False,
                )
                field_result = json.loads(smart_click_raw)

            if not field_result["success"]:
                return json.dumps({
                    "success": False,
                    "error": f"Could not find input field '{target_field}'",
                    "field_search": field_result,
                })
            time.sleep(0.2)

        if clear_first:
            executor.execute(HotkeyAction(keys=["ctrl", "a"]))
            time.sleep(0.1)
            executor.execute(HotkeyAction(keys=["delete"]))
            time.sleep(0.1)

        action = TypeAction(text=text, delay_ms=0, reasoning=reasoning)
        type_result = executor.execute(action)

        verification = None
        if verify and type_result["success"]:
            time.sleep(0.2)
            executor.execute(HotkeyAction(keys=["ctrl", "a"]))
            time.sleep(0.1)
            executor.execute(HotkeyAction(keys=["ctrl", "c"]))
            time.sleep(0.1)
            clip_result = _clipboard_read()
            if clip_result["success"]:
                clipboard_text = clip_result.get("text", "")
                text_found = text in clipboard_text
                verification = {
                    "text_verified": text_found,
                    "clipboard_content": clipboard_text[:200],
                }

        session.log_action("smart_type", {
            "text_length": len(text),
            "target_field": target_field,
            "clear_first": clear_first,
        }, {"success": type_result["success"]})

        return json.dumps({
            "success": type_result["success"],
            "characters_typed": len(text),
            "field_targeting": field_result,
            "clear_first": clear_first,
            "verification": verification,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Smart type failed")})


def find_element_relative(
    anchor: str,
    direction: str,
    target_type: str = "",
    max_distance_px: int = 300,
) -> str:
    """Find UI elements by spatial relationship to a reference element.

    Args:
        anchor: Reference element label.
        direction: "above", "below", "left_of", "right_of", or "nearest".
        target_type: Optional element type filter.
        max_distance_px: Max pixel distance to search.

    Returns:
        JSON with matching elements sorted by distance.
    """
    try:
        from shouko_mcp.element_tools import _scan_screen
        session = get_session()
        screen_w, screen_h, text_map, _ = _scan_screen()
        all_elements = text_map.all_elements

        anchor_lower = anchor.lower()
        anchor_el = None
        for el in all_elements:
            if anchor_lower in el.text.lower():
                anchor_el = el
                break

        if not anchor_el:
            return json.dumps({
                "success": False,
                "error": f"Anchor element '{anchor}' not found on screen.",
            })

        ax, ay = anchor_el.center
        candidates = []
        for el in all_elements:
            if el.id == anchor_el.id:
                continue
            if target_type and el.element_type != target_type:
                continue

            ex, ey = el.center
            dx = ex - ax
            dy = ey - ay
            distance = (dx**2 + dy**2) ** 0.5

            if distance > max_distance_px:
                continue

            matches_direction = False
            if direction == "nearest":
                matches_direction = True
            elif direction == "below" and dy > 10:
                matches_direction = True
            elif direction == "above" and dy < -10:
                matches_direction = True
            elif direction == "right_of" and dx > 10:
                matches_direction = True
            elif direction == "left_of" and dx < -10:
                matches_direction = True

            if matches_direction:
                candidates.append({
                    "id": el.id,
                    "type": el.element_type,
                    "text": el.text,
                    "center": {"x": ex, "y": ey},
                    "bounds": {"left": el.bounds[0], "top": el.bounds[1], "right": el.bounds[2], "bottom": el.bounds[3]},
                    "clickable": el.clickable,
                    "editable": el.editable,
                    "distance_px": round(distance),
                    "direction_from_anchor": direction,
                })

        candidates.sort(key=lambda c: c["distance_px"])

        session.log_action("find_element_relative", {
            "anchor": anchor, "direction": direction, "target_type": target_type,
        }, {"success": True, "matches": len(candidates)})

        return json.dumps({
            "success": True,
            "anchor": {"name": anchor_el.text, "center": {"x": ax, "y": ay}},
            "direction": direction,
            "matches": len(candidates),
            "elements": candidates[:15],
            "tip": "Use click(x, y) with center coordinates of the best match.",
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Find relative failed")})


def find_element_near(
    x: int,
    y: int,
    radius_px: int = 150,
    element_type: str = "",
) -> str:
    """Find all UI elements near a specific screen coordinate.

    Args:
        x: X coordinate to search around.
        y: Y coordinate to search around.
        radius_px: Search radius in pixels.
        element_type: Optional element type filter.

    Returns:
        JSON with nearby elements sorted by distance from (x, y).
    """
    try:
        from shouko_mcp.element_tools import _scan_screen
        session = get_session()
        _, _, text_map, _ = _scan_screen()
        all_elements = text_map.all_elements

        nearby = []
        for el in all_elements:
            if element_type and el.element_type != element_type:
                continue
            ex, ey = el.center
            distance = ((ex - x)**2 + (ey - y)**2) ** 0.5
            if distance <= radius_px:
                nearby.append({
                    "id": el.id,
                    "type": el.element_type,
                    "text": el.text,
                    "center": {"x": ex, "y": ey},
                    "bounds": {"left": el.bounds[0], "top": el.bounds[1], "right": el.bounds[2], "bottom": el.bounds[3]},
                    "clickable": el.clickable,
                    "editable": el.editable,
                    "distance_px": round(distance),
                })

        nearby.sort(key=lambda n: n["distance_px"])

        session.log_action("find_element_near", {
            "x": x, "y": y, "radius": radius_px,
        }, {"success": True, "matches": len(nearby)})

        return json.dumps({
            "success": True,
            "search_center": {"x": x, "y": y},
            "radius_px": radius_px,
            "matches": len(nearby),
            "elements": nearby[:20],
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Find near failed")})


def get_system_info() -> str:
    """Get system hardware and OS information.

    Returns:
        JSON with system information.
    """
    try:
        import platform
        import psutil

        cpu_pct = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        screen_w, screen_h = get_screen_size()
        monitors = _list_monitors()

        return json.dumps({
            "success": True,
            "os": {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
            },
            "cpu": {
                "count": psutil.cpu_count(),
                "usage_percent": cpu_pct,
            },
            "memory": {
                "total_gb": round(mem.total / (1024**3), 1),
                "available_gb": round(mem.available / (1024**3), 1),
                "usage_percent": mem.percent,
            },
            "disk": {
                "total_gb": round(disk.total / (1024**3), 1),
                "free_gb": round(disk.free / (1024**3), 1),
                "usage_percent": round(disk.percent, 1),
            },
            "display": {
                "primary_width": screen_w,
                "primary_height": screen_h,
                "monitor_count": len(monitors),
            },
            "python_version": platform.python_version(),
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "System info failed")})


def list_processes(
    filter_name: str = "",
    sort_by: str = "memory",
    limit: int = 25,
) -> str:
    """List running processes with their resource usage.

    Args:
        filter_name: Optional process name filter.
        sort_by: Sort by "memory", "cpu", or "name".
        limit: Max processes to return.

    Returns:
        JSON with list of processes.
    """
    try:
        import psutil

        processes = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info", "status"]):
            try:
                info = proc.info
                name = info.get("name", "")
                if filter_name and filter_name.lower() not in name.lower():
                    continue

                mem_info = info.get("memory_info")
                mem_mb = round(mem_info.rss / (1024**2), 1) if mem_info else 0

                processes.append({
                    "pid": info["pid"],
                    "name": name,
                    "cpu_percent": info.get("cpu_percent", 0) or 0,
                    "memory_mb": mem_mb,
                    "status": info.get("status", "unknown"),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if sort_by == "memory":
            processes.sort(key=lambda p: p["memory_mb"], reverse=True)
        elif sort_by == "cpu":
            processes.sort(key=lambda p: p["cpu_percent"], reverse=True)
        elif sort_by == "name":
            processes.sort(key=lambda p: p["name"].lower())

        processes = processes[:limit]

        return json.dumps({
            "success": True,
            "count": len(processes),
            "filter": filter_name or "(all)",
            "sorted_by": sort_by,
            "processes": processes,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "List processes failed")})
