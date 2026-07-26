<p align="center">
  <img src="assets/hero_banner.png" alt="Shouko — Universal AI Computer Control" width="100%">
</p>

<h1 align="center">✨ Shouko (硝子) — Universal AI Computer Control</h1>

<p align="center">
  <strong>Unleash true OS-level agency. Give any AI agent the eyes, hands, and brain to control your entire computer.</strong><br>
  <em>63 Native MCP Tools • Cross-Platform • Vision Optional • Canvas Art & Human Mouse Mimicry</em>
</p>

<p align="center">
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/MCP-Native_63_Tools-8A2BE2?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDJMMiA3bDEwIDUgMTAtNS0xMC01eiIvPjxwYXRoIGQ9Ik0yIDE3bDEwIDUgMTAtNSIvPjxwYXRoIGQ9Ik0yIDEybDEwIDUgMTAtNSIvPjwvc3ZnPg==" alt="MCP Native"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License: MIT"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/version-1.0.0-ff69b4?style=for-the-badge" alt="Version"></a>
  <a href="https://github.com/Shiva-129/Shouko/stargazers"><img src="https://img.shields.io/github/stars/Shiva-129/Shouko?style=for-the-badge&color=yellow" alt="Stars"></a>
</p>

<p align="center">
  <a href="#-mind-blowing-demos">Demos</a> •
  <a href="#-what-makes-shouko-different">Why Shouko?</a> •
  <a href="#-superpowers">Superpowers</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-63-mcp-tools">63 MCP Tools</a> •
  <a href="#-agent-integrations">Integrations</a> •
  <a href="AGENTS.md">Agent Prompting</a>
</p>

---

## 🎨 Mind-Blowing Demos

> What happens when an AI model gets pixel-level physical control over your operating system?

<table>
  <tr>
    <td width="50%">
      <h3>🖌️ AI Paints Masterpieces in MS Paint</h3>
      <p>Watch Shouko convert image contours into fluid, physical Bézier curve mouse strokes on screen — rendering roses, landscapes, and intricate vector art in real-time.</p>
      <code>paint_preset(shape="rose")</code>
    </td>
    <td width="50%">
      <h3>🎮 AI Plays Desktop Games (Soon)</h3>
      <p>From Minesweeper and Solitaire to retro games, Shouko combines high-speed UI text maps, OCR, and vision fallback to read screen state and click with millisecond precision.</p>
      <code>smart_click(target="Unrevealed Cell")</code>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <h3>📊 Web Data directly to Excel (Soon)</h3>
      <p>Bridge the gap between browser DOM and native apps! Shouko scrapes live web dashboards via CDP and types structured tables right into Microsoft Excel or Google Sheets.</p>
      <code>execute_actions(workflow="web_to_excel")</code>
    </td>
    <td width="50%">
      <h3>🔄 Reusable Automation Workflows</h3>
      <p>Teach Shouko a complex task once (launch app, log in, export CSV, organize folders). Save it to persistent memory and trigger it anywhere with zero prompt repetition.</p>
      <code>run_workflow(name="daily_standup_report")</code>
    </td>
  </tr>
</table>

---

## ⚡ What Makes Shouko Different?

Most computer-use agents are restricted to isolated headless web browsers. **Shouko controls your ENTIRE Operating System** natively through standard Model Context Protocol (MCP).

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          BROWSER-ONLY MCPs vs SHOUKO                        │
├───────────────────────────────┬─────────────────────────────────────────────┤
│ Feature                       │ Traditional MCPs    │ 💖 Shouko OS Agent   │
├───────────────────────────────┼─────────────────────┼───────────────────────┤
│ Scope                         │ Web Browser Only    │ Entire Desktop & OS   │
│ Native Apps (Excel, Paint...) │ ❌ Unsupported      │ ✅ Full Control       │
│ Mouse Physics & Curves        │ ❌ Instant Teleport │ ✅ Human Bézier Paths │
│ Vision Optional Text-Maps     │ ❌ Raw Screenshots  │ ✅ Structured 100x Fast│
│ Canvas Drawing Capabilities   │ ❌ Impossible       │ ✅ Physical Painting  │
│ Self-Healing Target Fallback  │ ❌ Fails on UI moves│ ✅ UI Tree → OCR → VLM│
│ Reusable Persistent Workflows │ ❌ Forgetful        │ ✅ Saved JSON Memory  │
└───────────────────────────────┴─────────────────────┴───────────────────────┘
```

---

## 🚀 Superpowers

### 🎨 1. Physical Screen Drawing
Shouko doesn't just send synthetic events — it mimics human physics! Generate stroke vectors and physically move the mouse using Bézier curves to draw presets (roses, mountains, galaxies) or custom raster images directly into drawing canvases like MS Paint, Photoshop, or Excalidraw.

### 🛡️ 2. Self-Healing Element Targeting
Never worry about broken click targets again! `smart_click` uses an automated 3-stage fallback:
1. **Accessibility API (UI Tree)** for sub-10ms instant text & control lookup.
2. **Local OCR Engine** to match unlabelled button text visually.
3. **Vision Language Model (VLM)** grid encoding for complex graphical interfaces.

### 🖱️ 3. Human Mimicry & Antidetect Mouse Paths
Curved cursor paths with realistic acceleration, variable typing speeds, and human micro-pauses ensure natural interaction without triggering bot-detection software or unnatural erratic jumps.

### 💾 4. Persistent Workflow Memory
Save any multi-step automation sequence (app launches, keystrokes, form fills) to disk in `~/.shouko/workflows/`. Any agent across your system can discover, inspect, and execute saved workflows with a single tool call.

---

## 🛠️ Quick Start

Get Shouko running as an MCP server in under 60 seconds:

```bash
# 1. Clone & install editable
git clone https://github.com/Shiva-129/Shouko.git
cd Shouko
pip install -e .

# 2. Test CLI MCP launcher (stdio mode)
shouko-mcp

# Or launch via python module
python -m shouko
```

---

## 🔌 63 MCP Tools Overview

When an AI agent connects to Shouko, it gains instant access to **63 powerful native tools**:

### 🎯 Vision & Screen Understanding (14 Tools)
- `get_screen_info` / `get_screen_info_enhanced`: Structured accessibility text map of all screen elements.
- `screenshot`: High-res full desktop or bounding region captures.
- `list_monitors`, `take_snapshot`, `compare_snapshots`, `get_screen_diff`: Screen snapshot state tracking.
- `detect_elements_visual`, `find_element`, `find_element_relative`, `find_element_near`: Multi-modal element search.
- `vlm_analyze`, `vlm_locate_element`: AI Vision Language Model spatial reasoning and coordinate pinpointing.

### 🖱️ Mouse & Keyboard Control (11 Tools)
- `click`, `smart_click`, `click_element`: Precise coordinate and text-targeted clicking with self-healing fallbacks.
- `type_text`, `smart_type`: Human-like typing simulation with key stroke variations.
- `hotkey`: Global keyboard shortcuts (`['ctrl', 'shift', 's']`).
- `scroll`, `drag`, `hover`: Smooth scrolling, dragging, and hover effects.
- `execute_actions`: Execute high-speed batch mouse/keyboard sequences in a single transaction.

### 🪟 App & Window Management (8 Tools)
- `launch_app`: Launch applications by process name, path, or start menu query.
- `open_url`: Open links in system default browser.
- `list_windows`, `get_active_window`, `focus_window`: Window discovery and window focus.
- `resize_window`, `move_window`, `minimize_maximize`: Full window layout management.

### 🌐 Browser CDP Bridge (7 Tools)
- `browser_query`, `browser_get_page_info`, `browser_execute_js`: Chrome DevTools Protocol DOM execution.
- `browser_wait_for`, `browser_click`, `browser_type`, `browser_navigate`: Fast DOM-level web interactions.

### 🎨 Creative Art & Canvas (2 Tools)
- `paint_preset`: Draw preset vector art (roses, peacocks, mountains, galaxies).
- `paint_image`: Convert image contours to mouse strokes in MS Paint or drawing apps.

### 💾 Workflow Memory & Planning (11 Tools)
- `shouko_planner`: Mandatory safety & tool execution sequence planning tool.
- `create_workflow`, `list_workflows`, `get_workflow`, `delete_workflow`, `run_workflow`: Persistent workflow lifecycle management.
- `remember_action`, `query_knowledge`, `recall_related_apps`, `memory_summary`, `app_action_history`: Semantic agent memory graph.

### 🖥️ System & Clipboard Utilities (10 Tools)
- `get_system_info`, `list_processes`: CPU/RAM and active process metrics.
- `clipboard_read`, `clipboard_write`: System clipboard control.
- `get_action_history`, `verify_action`: Action execution logging & screen change verification.
- `start_task`, `get_task_status`, `cancel_task`, `list_tasks`: Background task execution manager.

---

## 🤖 Agent Integrations

Shouko connects effortlessly with any MCP-compliant host. Check [AGENTS_INTEGRATION.md](AGENTS_INTEGRATION.md) for full configuration guides.

### 1-Line Integrations:

#### Claude Code (CLI)
```bash
claude mcp add shouko python -m shouko.mcp
```

#### Hermes Agent
```bash
hermes mcp add shouko -- python -m shouko.mcp
```

#### Cursor / Claude Desktop
Add to your `mcpServers` JSON config (`mcp.json` or `claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "shouko": {
      "command": "shouko-mcp",
      "args": []
    }
  }
}
```

---

## 🏗️ Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                      AI Host / Agent                           │
│   Claude Code │ Hermes │ OpenCode │ Cursor │ Claude Desktop    │
├────────────────────────────────────────────────────────────────┤
│                    Model Context Protocol                      │
│                  stdio  │  SSE  │  HTTP                        │
├────────────────────────────────────────────────────────────────┤
│                     Shouko MCP Server                          │
│     63 Native Tools │ Screen Resources │ Workflow Engine       │
├────────────────────────────────────────────────────────────────┤
│                     Shouko Core Engine                         │
│  Accessibility Tree │ Text Map │ OCR Engine │ VLM Grid Encoder │
│  Bézier Physics Engine │ Window Manager │ Safe Mode Guard      │
└────────────────────────────────────────────────────────────────┘
```

---

## 🧪 Testing & Verification

Run the full pytest suite to verify all 63 tools and core engines:

```bash
# Install test dependencies
pip install -e ".[dev]"

# Run test suite
pytest tests/ -v
```

---

## 🌟 Contributing & Community

Contributions are what make the open-source AI community such an incredible place to learn, inspire, and create.
- Read our [CONTRIBUTING.md](CONTRIBUTING.md) to get started.
- Report issues or request tools on [GitHub Issues](https://github.com/Shiva-129/Shouko/issues).

---

<p align="center">
  Crafted with ❤️ by the Shouko Team • Released under the <a href="LICENSE">MIT License</a>
</p>
