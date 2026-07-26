"""
Unit tests for the modular Shouko MCP Server and tool registry.
"""

import json
from unittest.mock import patch, MagicMock

import pytest

from shouko.tools import ToolRegistry
from shouko_mcp.server import ALL_TOOLS, mcp
from shouko_mcp.screenshot_tools import list_monitors
from shouko_mcp.mouse_tools import type_text, hotkey
from shouko_mcp.window_tools import list_windows
from shouko_mcp.element_tools import find_element
from shouko_mcp.action_tools import get_system_info
from shouko_mcp.clipboard_tools import clipboard_read, clipboard_write
from shouko_mcp.planner_tool import shouko_planner
from shouko_mcp.workflow_tools import list_workflows


def test_tool_registry_populated():
    """Verify that all tools in ALL_TOOLS are registered in ToolRegistry."""
    assert len(ALL_TOOLS) >= 60
    for fn in ALL_TOOLS:
        tool_def = ToolRegistry.get(fn.__name__)
        assert tool_def is not None
        assert tool_def.handler == fn


def test_planner_tool():
    """Test shouko_planner tool output format."""
    res_str = shouko_planner("Launch Notepad and write Hello World", target_app="Notepad")
    res = json.loads(res_str)
    assert res["success"] is True
    assert res["goal"] == "Launch Notepad and write Hello World"
    assert "plan" in res


def test_clipboard_tools():
    """Test clipboard read and write tools."""
    with patch("shouko_mcp.clipboard_tools._clipboard_write", return_value={"success": True, "length": 12}), \
         patch("shouko_mcp.clipboard_tools._clipboard_read", return_value={"success": True, "text": "Hello World", "length": 11}):
        w_res = json.loads(clipboard_write("Hello World"))
        assert w_res["success"] is True

        r_res = json.loads(clipboard_read())
        assert r_res["success"] is True
        assert r_res["text"] == "Hello World"


def test_system_info_tool():
    """Test get_system_info tool output."""
    with patch("psutil.virtual_memory") as mock_vm, \
         patch("psutil.cpu_percent", return_value=15.0):
        mock_vm.return_value = MagicMock(total=16000000000, available=8000000000, percent=50.0)
        res_str = get_system_info()
        res = json.loads(res_str)
        assert res["success"] is True
        assert "cpu" in res
        assert "memory" in res


def test_list_workflows_tool():
    """Test workflow listing tool."""
    with patch("shouko_mcp.workflow_tools.get_store") as mock_store:
        mock_store.return_value.list.return_value = []
        res_str = list_workflows()
        res = json.loads(res_str)
        assert res["success"] is True
        assert res["count"] == 0
