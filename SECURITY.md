# Security Policy

**Zero-to-Agent Workbench** (`JesseInTheLab`) is designed for safe local learning, debugging, and experimentation with both offline simulators/Ollama and optional cloud APIs.

---

## Supported Versions

| Version | Supported | Notes |
| :--- | :---: | :--- |
| **v2.0.x** | :white_check_mark: Yes | Active release & security updates |

---

## Security & Privacy Guarantees

1. **Zero Disk Persistence for Browser API Keys:** Cloud API keys entered in the `🔑 API Keys` modal are stored strictly in browser tab `sessionStorage` and are never written to disk or telemetry logs.
2. **Localhost-Only Default Binding:** The web server binds to `127.0.0.1:8898` by default so your local model playground is never exposed to your LAN (`0.0.0.0`).
3. **Zero Third-Party Runtime Dependencies:** Core execution relies strictly on the Python 3.10+ Standard Library (`http.server`, `ast`, `json`, `urllib`), minimizing supply-chain attack surface.
4. **Safe Tool Allowlist & AST Guardrails:** `model_gateway.py` rejects unregistered tool names cleanly and checks Python snippets via `ast.parse()` without executing untrusted user strings via `eval()`/`exec()`.
5. **Context Window Protection:** `ContextGuard` validates token budgets (`num_ctx=8192`) before model calls so long inputs cannot silently truncate system rules.
6. **Indirect Prompt Injection Education:** Layer 8 (`Sandbox & Security`) includes an interactive `<untrusted_input>` isolation scanner and `dbg_prompt_injection` walkthrough.

---

## Reporting a Vulnerability

Please **do not** disclose security vulnerabilities in public issues. Report concerns privately via [GitHub Private Vulnerability Reporting](https://github.com/jesusdelira7-956/zero-to-agent-workbench/security/advisories/new).
