"""
Clipboard Tools — read and write system clipboard text.
"""

from __future__ import annotations

import json
import logging

from shouko.core.clipboard import (
    read_clipboard as _clipboard_read,
    write_clipboard as _clipboard_write,
)
from shouko_mcp.utils import format_error, get_session

logger = logging.getLogger(__name__)


def clipboard_read() -> str:
    """Read the current text content of system clipboard.

    Returns:
        JSON with success status, text, character count.
    """
    try:
        result = _clipboard_read()
        session = get_session()
        session.log_action("clipboard_read", {}, result)
        return json.dumps(result)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Clipboard read failed")})


def clipboard_write(text: str) -> str:
    """Write text string into system clipboard.

    Args:
        text: Text to copy.

    Returns:
        JSON with success status and text length.
    """
    try:
        result = _clipboard_write(text)
        session = get_session()
        session.log_action("clipboard_write", {"text_length": len(text)}, result)
        return json.dumps(result)
    except Exception as exc:
        return json.dumps({"success": False, "error": format_error(exc, "Clipboard write failed")})
