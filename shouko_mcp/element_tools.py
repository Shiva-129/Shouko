"""
Element Tools — Screen scanning, element location, OCR, VLM analysis, smart element targeting.
"""

from __future__ import annotations

import json
import logging

from shouko.actions.schema import ClickAction, MouseButton
from shouko.core.accessibility import get_ui_tree
from shouko.core.element_finder import (
    click_element_by_name,
    wait_for_element as _wait_for_element,
)
from shouko.core.screen_capture import capture_full, get_screen_size
from shouko.core.text_map import build_text_map
from shouko_mcp.utils import (
    format_error,
    get_executor,
    get_session,
)

logger = logging.getLogger(__name__)


def _scan_screen(
    include_ocr: bool = False,
) -> tuple:
    """Perform a full screen scan: accessibility tree + optional OCR.

    Returns (screen_w, screen_h, text_map, active_window).
    """
    screen_w, screen_h = get_screen_size()
    ui_elements = get_ui_tree()

    active_window = ""
    if ui_elements and ui_elements[0].name:
        active_window = ui_elements[0].name

    ocr_results = None
    if include_ocr:
        try:
            from shouko.core.ocr_engine import extract_text
            img = capture_full()
            ocr_results = extract_text(img)
            logger.info("OCR returned %d text regions", len(ocr_results))
        except ImportError:
            logger.debug("easyocr not installed — skipping OCR")
        except Exception as ocr_exc:
            logger.warning("OCR failed: %s", ocr_exc)

    text_map = build_text_map(
        screen_width=screen_w,
        screen_height=screen_h,
        ui_elements=ui_elements,
        ocr_results=ocr_results,
        active_window=active_window,
    )
    return screen_w, screen_h, text_map, active_window


def get_screen_info(include_non_interactive: bool = False, include_ocr: bool = False) -> str:
    """Analyse the current screen and return a structured text map of all UI elements.

    This is the PRIMARY tool for understanding the screen before acting. Call this
    BEFORE clicking or typing to discover what's on screen. Use screenshot
    (which returns a visual image) when you need visual confirmation of layout.

    The text map shows every interactive element (buttons, inputs, menus, tabs)
    with its type, label text, screen coordinates, and interactivity flags.
    Elements are numbered for cross-referencing with screenshot markers.

    Args:
        include_non_interactive: If True, include labels and static text.
                                  If False, only interactive elements (buttons, inputs, etc.).
        include_ocr: If True, also run OCR on a screenshot to detect text that the
                      accessibility tree misses (images, canvas, rendered text).
                      Slower (~200-500ms) but catches more text.

    Returns:
        JSON with screen dimensions, active window, element count, and text map.
    """
    try:
        screen_w, screen_h, text_map, active_window = _scan_screen(
            include_ocr=include_ocr,
        )

        session = get_session()
        session.screen_size = (screen_w, screen_h)
        element_dicts = [el.to_dict() for el in text_map.all_elements]
        for el, el_obj in zip(element_dicts, text_map.all_elements):
            el["text"] = el_obj.text
            el["element_type"] = el_obj.element_type
        session.cache_elements(element_dicts)

        compact = text_map.to_compact_text()
        interactive_count = sum(
            1 for el in text_map.all_elements
            if el.clickable or el.editable or el.expandable
        )

        from shouko.core.window_manager import is_security_dialog_open
        security_msg = is_security_dialog_open()

        result = {
            "success": True,
            "screen_width": screen_w,
            "screen_height": screen_h,
            "active_window": active_window,
            "total_elements": len(text_map.all_elements),
            "interactive_elements": interactive_count,
            "text_map": compact,
        }

        if security_msg:
            result["security_dialog_detected"] = True
            result["security_dialog_message"] = security_msg

        if include_non_interactive:
            result["full_yaml"] = text_map.to_yaml()

        session.log_action(
            "get_screen_info",
            {"include_non_interactive": include_non_interactive},
            {"success": True, "elements": len(text_map.all_elements)},
        )

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Screen info failed")})


def find_element(
    name: str | None = None,
    element_type: str | None = None,
    refresh: bool = True,
) -> str:
    """Find UI elements on the screen by name and/or type.

    Scans the accessibility tree and returns matching elements with their
    exact coordinates. Use this to find clickable targets before calling click().

    Args:
        name: Text to search for in element labels (case-insensitive substring match).
              Example: "File", "Save", "OK", "Cancel".
        element_type: Element type to filter by.
              Common types: "button", "menu_item", "text_input", "checkbox",
              "tab", "link", "dropdown", "list_item", "tree_item", "label".
        refresh: If True, re-scan the screen first. If False, use cached data.

    Returns:
        JSON with list of matching elements and their coordinates.
    """
    try:
        session = get_session()

        if refresh:
            screen_w, screen_h, text_map, _ = _scan_screen()

            element_dicts = [el.to_dict() for el in text_map.all_elements]
            for el_dict, el_obj in zip(element_dicts, text_map.all_elements):
                el_dict["text"] = el_obj.text
                el_dict["element_type"] = el_obj.element_type
            session.cache_elements(element_dicts)
            session.screen_size = (screen_w, screen_h)

        matches = session.find_elements(name=name, element_type=element_type)

        results = []
        for el in matches:
            results.append({
                "id": el.element_id,
                "name": el.name,
                "type": el.element_type,
                "center": {"x": el.center[0], "y": el.center[1]},
                "bounds": {
                    "left": el.bounds[0],
                    "top": el.bounds[1],
                    "right": el.bounds[2],
                    "bottom": el.bounds[3],
                },
                "clickable": el.clickable,
                "editable": el.editable,
                "expandable": el.expandable,
            })

        session.log_action(
            "find_element",
            {"name": name, "element_type": element_type, "refresh": refresh},
            {"success": True, "matches": len(results)},
        )

        return json.dumps({
            "success": True,
            "matches": len(results),
            "elements": results,
            "tip": "Use click(x, y) with the center coordinates to interact with an element.",
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Find element failed")})


def click_element(
    name: str,
    element_type: str | None = None,
    button: str = "left",
    reasoning: str = "",
) -> str:
    """Find a UI element by its visible label and click it.

    The PREFERRED way to click — uses fuzzy text matching so you don't
    need exact coordinates. For example, click_element("Save") will find
    the Save button wherever it is on screen.

    Args:
        name: Text to search for in element labels (case-insensitive fuzzy match).
        element_type: Optional type filter (button, menu_item, text_input, checkbox, etc.).
        button: Mouse button — "left", "right", or "middle".
        reasoning: Why you're clicking this element (logged for debugging).

    Returns:
        JSON with clicked element info, matched text, and coordinates.
    """
    try:
        find_result = click_element_by_name(
            name=name,
            element_type=element_type,
            button=button,
        )

        if not find_result["success"]:
            return json.dumps(find_result)

        click_x = find_result["click_x"]
        click_y = find_result["click_y"]

        action = ClickAction(
            x=click_x,
            y=click_y,
            button=MouseButton(button),
            count=1,
            reasoning=reasoning or f"Clicking element '{name}'",
        )

        executor = get_executor()
        exec_result = executor.execute(action)

        session = get_session()
        session.log_action(
            "click_element",
            {"name": name, "element_type": element_type, "reasoning": reasoning},
            {"success": exec_result["success"], "x": click_x, "y": click_y},
        )

        return json.dumps({
            "success": exec_result["success"],
            "message": f"Clicked '{find_result['element']['name']}' at ({click_x}, {click_y})",
            "element": find_result["element"],
            "coordinates": {"x": click_x, "y": click_y},
            "alternatives": find_result.get("alternatives", []),
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Click element failed")})


def wait_for_element(
    name: str,
    element_type: str | None = None,
    timeout_ms: int = 10000,
    poll_interval_ms: int = 500,
) -> str:
    """Wait until a UI element appears on screen.

    Polls the screen repeatedly until an element matching the name
    (and optionally type) appears. This is CRITICAL for reliability.

    Args:
        name: Text to search for in element labels (fuzzy match).
        element_type: Optional type filter (button, menu_item, text_input, etc.).
        timeout_ms: Maximum time to wait (default 10 seconds).
        poll_interval_ms: Time between screen scans (default 500ms).

    Returns:
        JSON with found element info or timeout message.
    """
    try:
        result = _wait_for_element(
            name=name,
            element_type=element_type,
            timeout_ms=timeout_ms,
            poll_interval_ms=poll_interval_ms,
        )

        session = get_session()
        session.log_action(
            "wait_for_element",
            {"name": name, "element_type": element_type, "timeout_ms": timeout_ms},
            {"success": True, "found": result.get("found", False)},
        )

        return json.dumps(result)

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Wait for element failed")})


def detect_elements_visual(
    region_x: int | None = None,
    region_y: int | None = None,
    width: int | None = None,
    height: int | None = None,
    min_confidence: float = 0.3,
) -> str:
    """Detect UI elements using computer vision (OCR + edge detection).

    Use this as a FALLBACK when get_screen_info returns few elements.

    Args:
        region_x: Optional left edge of scan region.
        region_y: Optional top edge of scan region.
        width: Width of scan region.
        height: Height of scan region.
        min_confidence: Minimum detection confidence (0.0–1.0).

    Returns:
        JSON with detected elements, their types, labels, and coordinates.
    """
    try:
        from shouko.core.screen_capture import capture_region
        from shouko.core.vision_detector import full_vision_detect

        if region_x is not None and region_y is not None and width and height:
            img = capture_region(region_x, region_y, width, height)
        else:
            img = capture_full()

        elements = full_vision_detect(img)

        results = []
        for el in elements:
            entry = {
                "id": el.id,
                "type": el.element_type,
                "text": el.text,
                "center": {"x": el.center[0], "y": el.center[1]},
                "bounds": {
                    "left": el.bounds[0], "top": el.bounds[1],
                    "right": el.bounds[2], "bottom": el.bounds[3],
                },
                "clickable": el.clickable,
                "editable": el.editable,
                "source": getattr(el, "source", "vision"),
            }
            if region_x is not None and region_y is not None:
                entry["center"]["x"] += region_x
                entry["center"]["y"] += region_y
                entry["bounds"]["left"] += region_x
                entry["bounds"]["top"] += region_y
                entry["bounds"]["right"] += region_x
                entry["bounds"]["bottom"] += region_y
            results.append(entry)

        session = get_session()
        session.log_action("detect_elements_visual", {
            "region": f"({region_x},{region_y},{width},{height})" if region_x is not None else "full",
        }, {"success": True, "elements": len(results)})

        return json.dumps({
            "success": True,
            "method": "vision (OCR + contour detection)",
            "element_count": len(results),
            "elements": results,
            "tip": "Use click(x, y) with center coordinates to interact.",
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Visual detection failed")})


def get_screen_info_enhanced(
    mode: str = "auto",
    include_ocr: bool = False,
) -> str:
    """Enhanced screen analysis that auto-selects the best detection method.

    Modes: "auto", "accessibility", "vision", "vlm", "hybrid".

    Args:
        mode: Detection mode — "auto", "accessibility", "vision", "vlm", or "hybrid".
        include_ocr: If True, also run OCR in accessibility mode.

    Returns:
        JSON with screen elements, method used, and element count.
    """
    try:
        from shouko.core.vision_detector import full_vision_detect

        session = get_session()
        screen_w, screen_h = get_screen_size()
        all_elements = []
        method_used = mode

        a11y_elements = []
        if mode in ("auto", "accessibility", "hybrid"):
            try:
                _, _, text_map, active_window = _scan_screen(include_ocr=include_ocr)
                a11y_elements = text_map.all_elements
            except Exception as exc:
                logger.warning("Accessibility scan failed: %s", exc)

        vlm_elements = []
        if mode == "vlm":
            try:
                from shouko.core.vlm_engine import get_vlm_engine
                engine = get_vlm_engine()
                if engine.is_available():
                    img = capture_full()
                    vlm_raw = engine.detect_elements(img)
                    from shouko.core.text_map import ScreenElement
                    for i, ve in enumerate(vlm_raw):
                        clickable = ve.element_type in ("button", "link", "tab", "menu_item", "checkbox", "radio", "icon", "dropdown", "combobox", "list_item")
                        editable = ve.element_type in ("text_input", "input", "combobox", "slider")
                        vlm_elements.append(ScreenElement(
                            id=f"vlm_{i}", element_type=ve.element_type,
                            text=ve.text, bounds=ve.bounds,
                            center=ve.center, clickable=clickable,
                            editable=editable, source="vlm",
                        ))
                    method_used = "vlm"
                else:
                    method_used = "vlm (not configured)"
            except Exception as exc:
                logger.warning("VLM scan failed: %s", exc)
                method_used = "vlm (failed)"

        vision_elements = []
        if mode == "vision" or mode == "hybrid" or (mode == "auto" and len(a11y_elements) < 5):
            try:
                img = capture_full()
                vision_elements = full_vision_detect(img)
                if mode == "auto":
                    method_used = "auto→vision (accessibility returned < 5 elements)"
            except Exception as exc:
                logger.warning("Vision scan failed: %s", exc)

        if mode == "vlm":
            all_elements = vlm_elements
        elif mode == "hybrid" or (mode == "auto" and vision_elements):
            a11y_bounds = set()
            for el in a11y_elements:
                a11y_bounds.add(el.bounds)
            for vel in vision_elements:
                if vel.bounds not in a11y_bounds:
                    a11y_elements.append(vel)
            all_elements = a11y_elements
            if mode == "hybrid":
                method_used = f"hybrid (a11y: {len(a11y_elements) - len(vision_elements)}, vision: {len(vision_elements)})"
        elif mode == "vision":
            all_elements = vision_elements
        else:
            all_elements = a11y_elements

        results = []
        for el in all_elements:
            results.append({
                "id": el.id,
                "type": el.element_type,
                "text": el.text,
                "center": {"x": el.center[0], "y": el.center[1]},
                "bounds": {
                    "left": el.bounds[0], "top": el.bounds[1],
                    "right": el.bounds[2], "bottom": el.bounds[3],
                },
                "clickable": el.clickable,
                "editable": el.editable,
                "source": getattr(el, "source", "accessibility"),
            })

        interactive_count = sum(1 for el in all_elements if el.clickable or el.editable)

        session.log_action("get_screen_info_enhanced", {
            "mode": mode,
        }, {"success": True, "method": method_used, "elements": len(results)})

        return json.dumps({
            "success": True,
            "method": method_used,
            "screen_width": screen_w,
            "screen_height": screen_h,
            "total_elements": len(results),
            "interactive_elements": interactive_count,
            "elements": results,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Enhanced screen info failed")})


def vlm_analyze(
    context: str = "",
    save_path: str | None = None,
) -> str:
    """Analyse the current screen using a Vision Language Model.

    Args:
        context: Optional task context string to help the VLM focus.
        save_path: Optional path to save screenshot.

    Returns:
        JSON with layout description, detected app, interactive elements.
    """
    try:
        from shouko.core.vlm_engine import get_vlm_engine

        engine = get_vlm_engine()
        if not engine.is_available():
            return json.dumps({
                "success": False,
                "error": "No VLM provider configured. Set SHOUKO_VLM_* env vars or LLM API keys.",
            })

        img = capture_full()

        if save_path:
            import os
            dir_name = os.path.dirname(os.path.abspath(save_path))
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)
            img.save(save_path)

        analysis = engine.analyze_screenshot(img, context=context)
        if analysis is None:
            return json.dumps({"success": False, "error": "VLM analysis returned no result"})

        session = get_session()
        session.log_action("vlm_analyze", {"context": context}, {"success": True})

        return json.dumps({
            "success": True,
            "provider": engine._provider.value if hasattr(engine, '_provider') else "unknown",
            "model": engine._model if hasattr(engine, '_model') else "",
            "summary": analysis.summary,
            "layout": analysis.layout_description,
            "detected_app": analysis.detected_app,
            "interactive_count": analysis.interactive_count,
            "detected_text": analysis.detected_text,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "VLM analysis failed")})


def vlm_locate_element(
    target: str,
) -> str:
    """Locate a specific UI element on screen using a Vision Language Model.

    Args:
        target: Natural language description of the element to find.

    Returns:
        JSON with found status, element type, confidence, and screen coordinates.
    """
    try:
        from shouko.core.vlm_engine import get_vlm_engine

        engine = get_vlm_engine()
        if not engine.is_available():
            return json.dumps({
                "success": False,
                "error": "No VLM provider configured. Set SHOUKO_VLM_* env vars or LLM API keys.",
            })

        img = capture_full()
        element = engine.locate_element(img, target)

        session = get_session()
        session.log_action("vlm_locate_element", {"target": target}, {
            "success": element is not None,
        })

        if element is None:
            return json.dumps({
                "success": True,
                "found": False,
                "target": target,
                "reason": "Element not visible on screen or could not be located",
            })

        return json.dumps({
            "success": True,
            "found": True,
            "target": target,
            "element_type": element.element_type,
            "confidence": element.confidence,
            "center": {"x": element.center[0], "y": element.center[1]},
            "bounds": {
                "left": element.bounds[0],
                "top": element.bounds[1],
                "right": element.bounds[2],
                "bottom": element.bounds[3],
            },
            "tip": "Use click(x, y) with the center coordinates to interact.",
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "VLM locate element failed")})
