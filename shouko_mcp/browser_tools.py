"""
Browser DOM Bridge Tools — Chrome DevTools Protocol (CDP) web automation.
"""

from __future__ import annotations

import json
import logging

from shouko_mcp.utils import format_error

logger = logging.getLogger(__name__)


def browser_query(
    selector: str,
    all_matches: bool = False,
    limit: int = 25,
) -> str:
    """Find DOM element(s) by CSS selector in active browser tab via CDP.

    Args:
        selector: CSS selector (e.g. "input[type='email']", "#submit-btn", "a.nav-link").
        all_matches: If True, return all matching elements (up to limit). Default False.
        limit: Maximum number of elements to return when all_matches=True.

    Returns:
        JSON with matching DOM element(s) and their screen coordinates.
    """
    try:
        from shouko.core.cdp_bridge import auto_connect
        bridge = auto_connect()
        if not bridge.connected:
            return json.dumps({
                "success": False,
                "error": "No browser with remote debugging detected. Launch Chrome/Edge with --remote-debugging-port=9222",
            })

        if all_matches:
            elements = bridge.query_selector_all(selector, limit=limit)
            return json.dumps({
                "success": True,
                "selector": selector,
                "count": len(elements),
                "elements": [e.to_dict() for e in elements],
            })
        else:
            element = bridge.query_selector(selector)
            if not element:
                return json.dumps({
                    "success": False,
                    "error": f"No element found matching CSS selector '{selector}'",
                })
            return json.dumps({
                "success": True,
                "selector": selector,
                "element": element.to_dict(),
            })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Browser query failed")})


def browser_get_page_info() -> str:
    """Get rich metadata and structural summary of the active browser tab via CDP.

    Returns:
        JSON with comprehensive browser page state.
    """
    try:
        from shouko.core.cdp_bridge import auto_connect
        bridge = auto_connect()
        if not bridge.connected:
            return json.dumps({
                "success": False,
                "error": "No browser with remote debugging detected. Launch Chrome/Edge with --remote-debugging-port=9222",
            })

        info = bridge.get_page_info()
        return json.dumps({
            "success": True,
            "page": info,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Browser page info failed")})


def browser_execute_js(expression: str) -> str:
    """Execute arbitrary JavaScript expression in active browser tab via CDP.

    Args:
        expression: The JavaScript code/expression to evaluate.

    Returns:
        JSON with execution result or error.
    """
    try:
        from shouko.core.cdp_bridge import auto_connect
        bridge = auto_connect()
        if not bridge.connected:
            return json.dumps({
                "success": False,
                "error": "No browser with remote debugging detected. Launch Chrome/Edge with --remote-debugging-port=9222",
            })

        val = bridge.evaluate_js(expression)
        return json.dumps({
            "success": True,
            "result": val,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Browser execute JS failed")})


def browser_wait_for(
    selector: str,
    timeout_ms: int = 10000,
) -> str:
    """Poll until a CSS selector matches an element in active browser tab via CDP.

    Args:
        selector: CSS selector to wait for.
        timeout_ms: Maximum wait time in milliseconds (default 10,000ms).

    Returns:
        JSON with found element or timeout error.
    """
    try:
        from shouko.core.cdp_bridge import auto_connect
        bridge = auto_connect()
        if not bridge.connected:
            return json.dumps({
                "success": False,
                "error": "No browser with remote debugging detected. Launch Chrome/Edge with --remote-debugging-port=9222",
            })

        el = bridge.wait_for_selector(selector, timeout_ms=timeout_ms)
        if not el:
            return json.dumps({
                "success": False,
                "error": f"Timeout ({timeout_ms}ms) waiting for CSS selector '{selector}'",
            })

        return json.dumps({
            "success": True,
            "selector": selector,
            "element": el.to_dict(),
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Browser wait for failed")})


def browser_click(selector: str) -> str:
    """Click a DOM element in active browser tab by CSS selector via CDP.

    Args:
        selector: CSS selector of element to click.

    Returns:
        JSON with click success status.
    """
    try:
        from shouko.core.cdp_bridge import auto_connect
        bridge = auto_connect()
        if not bridge.connected:
            return json.dumps({
                "success": False,
                "error": "No browser with remote debugging detected. Launch Chrome/Edge with --remote-debugging-port=9222",
            })

        ok = bridge.click_element(selector)
        return json.dumps({
            "success": ok,
            "selector": selector,
            "message": f"Clicked '{selector}' via DOM" if ok else f"Element '{selector}' not found",
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Browser click failed")})


def browser_type(
    selector: str,
    text: str,
    clear_first: bool = False,
) -> str:
    """Type text into a DOM input/textarea element by CSS selector via CDP.

    Args:
        selector: CSS selector of target input field.
        text: Text string to type.
        clear_first: If True, clears existing input value before typing.

    Returns:
        JSON with typing success status.
    """
    try:
        from shouko.core.cdp_bridge import auto_connect
        bridge = auto_connect()
        if not bridge.connected:
            return json.dumps({
                "success": False,
                "error": "No browser with remote debugging detected. Launch Chrome/Edge with --remote-debugging-port=9222",
            })

        ok = bridge.type_in_element(selector, text, clear_first=clear_first)
        return json.dumps({
            "success": ok,
            "selector": selector,
            "text_typed": text,
            "clear_first": clear_first,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Browser type failed")})


def browser_navigate(url: str) -> str:
    """Navigate active browser tab to a URL via CDP.

    Args:
        url: Destination URL.

    Returns:
        JSON with navigation status.
    """
    try:
        from shouko.core.cdp_bridge import auto_connect
        bridge = auto_connect()
        if not bridge.connected:
            return json.dumps({
                "success": False,
                "error": "No browser with remote debugging detected. Launch Chrome/Edge with --remote-debugging-port=9222",
            })

        res = bridge.navigate(url)
        return json.dumps({
            "success": True,
            "url": url,
            "result": res,
        })

    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Browser navigate failed")})
