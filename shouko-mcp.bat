@echo off
REM Shouko MCP Server launcher — uses PATH python or local venv
set PYTHONPATH=
set VENV_DIR=%~dp0.venv
if exist "%VENV_DIR%\Scripts\python.exe" (
    "%VENV_DIR%\Scripts\python.exe" -m shouko_mcp.server %*
) else (
    python -m shouko_mcp.server %*
)
