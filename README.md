<div align="center">

<img src="assets/workbench.png" alt="Zero-to-Agent Workbench — JesseInTheLab" width="140" />

# ⚡ Zero-to-Agent Workbench (`v2.0.0`)

**Beginner-to-Builder AI Agent Workshop • Live Model Selection (`0 MB` Simulator, Ollama, Claude, ChatGPT, Gemini) • Break & Fix Debug Lab • Local Security Guardrails**

[![Buy Me A Coffee](https://img.shields.io/badge/☕_Buy_Me_A_Coffee-Support_JesseInTheLab-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/JesseInTheLab)

[![GitHub CI](https://img.shields.io/github/actions/workflow/status/jesusdelira7-956/zero-to-agent-workbench/ci.yml?style=flat-square&label=CI%20Tests)](https://github.com/jesusdelira7-956/zero-to-agent-workbench/actions)
[![Zero Dependencies](https://img.shields.io/badge/Core%20Runtime-100%25%20Python%20Stdlib-success?style=flat-square)](requirements.txt)
[![Platform: Windows | macOS | Linux](https://img.shields.io/badge/Platform-Windows%2010%2F11%20%7C%20macOS%20%7C%20Linux-0078D6?style=flat-square)](Install.cmd)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

</div>

---

An interactive, local-first **AI Agents Learning Workbench** built on **100% Python Standard Library (zero third-party `pip` packages required)**. Designed to help anyone escape *"tutorial hell"* by moving step-by-step from plain-English mental models to running real tool-calling loops, diagnosing broken agent traces, and comparing **Built-in Offline Simulator**, **Local Ollama**, **ChatGPT**, **Claude**, **Gemini**, and **Antigravity IDE / 2.0**.

> [!NOTE]
> **Built for Learning by Doing:** Start with **zero API keys and zero GPU setup** using the instant Built-in Simulator & AI Coach, or connect your own local Ollama models (`:11434`) and cloud APIs anytime.

---

## ⚡ Why Zero-to-Agent Workbench Instead of Another Video Tutorial?

| Challenge | Traditional Video / Heavy Frameworks | ⚡ Zero-to-Agent Workbench (`v2.0.0`) |
| :--- | :---: | :--- |
| **Understanding the Loop** | Hidden behind 1,000-line framework abstractions | **Interactive Stepper + 25-Line Vanilla Python Loop** (no frameworks) |
| **First-Run Friction** | Fails immediately without paid API keys | **Instant Built-in Simulator & Coach** (`0 MB` VRAM, `$0`, offline-ready) |
| **Local vs. Cloud Choice** | Confusing tribal debates | **Live Model Selector + `🩺 Check Connection` Preflight** (Ollama, Claude, ChatGPT, Gemini) |
| **Debugging Real Failures** | Tutorials only show polished happy paths | **Break & Fix It! Debug Lab** (5 real broken traces: bad args, context overflow, infinite loop, prompt injection, fake tools) |
| **Cost & Token Awareness** | Hidden token/latency surprises | **Live Telemetry Strip** (Loop Steps, `ContextGuard` tokens, Latency, Est. Cost) |
| **Security & Guardrails** | Rarely taught to beginners | **Layer 8 Sandbox & Prompt Injection Scanner** (`<untrusted_input>` isolation + allowlists) |

---

## 🚀 Quick Start

### Option 1: Windows 1-Click Installer (Recommended)
1. Clone or download this repository (or run `Install.cmd` after downloading):
   ```powershell
   git clone https://github.com/jesusdelira7-956/zero-to-agent-workbench.git
   cd zero-to-agent-workbench
   Install.cmd
   ```
   Or double-click **`Install_Desktop_Shortcut.bat`** to place **`Zero-to-Agent Workbench`** right on your Windows Desktop with its custom icon.

### Option 2: Run Directly on Windows, macOS, or Linux (Python 3.10+)
```bash
git clone https://github.com/jesusdelira7-956/zero-to-agent-workbench.git
cd zero-to-agent-workbench
python launcher.py --port 8898
```
Then open **`http://127.0.0.1:8898`** in your browser!

### Option 3: Run the 3 Progressive Python Scripts in Terminal
```bash
python layer1_vanilla_loop.py             # 25-line pure Python agent while-loop
python layer2_mcp_tools.py                # Model Context Protocol (MCP) server/client demo
python layer3_orchestrator_blueprint.py   # 3-Pillar Planner -> Coder -> Critic pipeline
```

---

## 🗺️ Inside the 8 Progressive Layers

1. **Layer 1 — The Epiphany:** Chatbot vs. Autonomous Agent + clickable plain-English keyword flashcards (`Goal`, `Tool Call`, `Observation`, `MCP`, `Sandbox`).
2. **Layer 2 — Live Loop & Model Lab:** Slow-motion 6-stage loop stepper, everyday "boring task" presets (`extract_action_items`, `summarize_expenses`), live Telemetry Strip, and the **5-Case Break & Fix It! Debug Lab**.
3. **Layer 3 — Big 4 + Antigravity:** Honest side-by-side matrix comparing ChatGPT, Claude, Gemini, Antigravity IDE / 2.0, and Local Ollama.
4. **Layer 4 — Code Evolution:** Live viewer comparing Tier 1 (Vanilla Python), Tier 2 (MCP Server), and Tier 3 (Planner/Coder/Critic).
5. **Layer 5 — Stack Finder:** 3-question interactive wizard recommending your ideal stack and Day-1 project.
6. **Layer 6 — Test Yourself! (AI Coach):** Multiple-choice and plain-words scenario testing across all 8 layers with keyword feedback and **8/8 Mastery Badges**.
7. **Layer 7 — 5-Min SOPs:** Quick-start recipes and the *"Stop Watching Tutorials"* Just-in-Time Playbook.
8. **Layer 8 — Sandbox & Security:** VRAM headroom rules, key hygiene, and an interactive **Prompt Injection & `<untrusted_input>` Isolation Tester**.
9. **Tab 9 — External Sites:** Curated directory of official external academies (`Claude Academy`, `Google Skills`) backed by `external_resources.json` — add or manage your own links right from the UI.

---

## 🧪 Running Verification Tests

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

---

## 📂 Project Structure

```
zero-to-agent-workbench/
├── README.md                              <- Workshop documentation
├── LICENSE                                <- MIT License
├── Install.cmd / install.ps1              <- Windows 1-click installer
├── Install_Desktop_Shortcut.bat           <- Desktop shortcut installer
├── Run_Zero_to_Agent_Workbench.bat        <- Windows batch launcher
├── launch_workbench.ps1                   <- PowerShell launcher
├── brand.py                               <- Icon & branding asset helper
├── context_guard.py                       <- Offline Context Window pre-flight validator
├── model_gateway.py                       <- Simulator, Ollama/Cloud gateway, Debug Lab & Scanner
├── web_server.py                          <- Threading HTTP server & API (:8898)
├── launcher.py                            <- Bootstrapper (Ollama check + browser launch)
├── create_desktop_shortcut.py             <- Windows .lnk Desktop shortcut creator
├── layer1_vanilla_loop.py                 <- Tier 1: Zero-framework Python while-loop
├── layer2_mcp_tools.py                    <- Tier 2: Model Context Protocol (MCP) pattern
├── layer3_orchestrator_blueprint.py       <- Tier 3: Planner / Coder / Critic pipeline
├── ui/
│   └── zero_to_agent_workbench.html       <- Single-page interactive Web UI
├── assets/
│   ├── workbench.ico                      <- Multi-resolution Windows icon
│   ├── workbench.png                      <- 512x512 circular JesseInTheLab emblem
│   └── workbench_bg.jpg                   <- Widescreen dark AI lab background
└── tests/
    └── test_zero_to_agent_workbench.py    <- Automated unittest suite
```

---

## ☕ Support the Project

If **Zero-to-Agent Workbench** helped AI agents click for you, consider supporting development:

[![Buy Me A Coffee](https://img.shields.io/badge/☕_Buy_Me_A_Coffee-JesseInTheLab-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/JesseInTheLab)
