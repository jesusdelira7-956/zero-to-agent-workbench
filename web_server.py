from __future__ import annotations

import argparse
import http.server
import json
import re
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import brand  # noqa: E402
import model_gateway  # noqa: E402

WORKSPACE_ROOT = brand.WORKSPACE_ROOT
STANDALONE_HTML = PROJECT_DIR / "ui" / "zero_to_agent_workbench.html"
WORKSPACE_HTML = WORKSPACE_ROOT / "dashboard" / "zero_to_agent_workbench.html"
RESOURCES_FILE = PROJECT_DIR / "external_resources.json"
_RESOURCES_LOCK = threading.Lock()


def _validate_http_url(raw_url: str) -> str:
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must start with http:// or https:// and include a valid host.")
    return cleaned


def _load_resources() -> list[Dict[str, Any]]:
    with _RESOURCES_LOCK:
        if not RESOURCES_FILE.is_file():
            return []
        raw = json.loads(RESOURCES_FILE.read_text(encoding="utf-8"))
        return raw if isinstance(raw, list) else []


def _save_resources(resources: list[Dict[str, Any]]) -> None:
    with _RESOURCES_LOCK:
        RESOURCES_FILE.write_text(json.dumps(resources, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _resolve_dashboard_html() -> Path:
    if STANDALONE_HTML.is_file():
        return STANDALONE_HTML
    return WORKSPACE_HTML


class WorkbenchHTTPServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[http.server.BaseHTTPRequestHandler],
        ollama_url: str = model_gateway.DEFAULT_OLLAMA_URL,
    ) -> None:
        self.ollama_url = ollama_url
        super().__init__(server_address, RequestHandlerClass)


class WorkbenchHTTPHandler(http.server.BaseHTTPRequestHandler):
    server: WorkbenchHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_bytes(self, status: int, body: bytes, content_type: str, cache_control: str = "no-store") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache_control)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, raw, "application/json; charset=utf-8")

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        if length > 2 * 1024 * 1024:
            raise ValueError("Request body exceeds 2 MB limit.")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        if not raw.strip():
            return {}
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object.")
        return data

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        ollama_url = getattr(self.server, "ollama_url", model_gateway.DEFAULT_OLLAMA_URL)

        try:
            if path in ("/", "/dashboard/zero_to_agent_workbench.html", "/zero_to_agent_workbench.html", "/workbench.html"):
                html_path = _resolve_dashboard_html()
                if not html_path.is_file():
                    self._send_json(404, {"error": f"Dashboard HTML not found: {html_path}"})
                    return
                html_bytes = html_path.read_bytes()
                self._send_bytes(200, html_bytes, "text/html; charset=utf-8")
                return

            if path == "/favicon.ico":
                if not brand.ICO_PATH.is_file():
                    brand.generate_workbench_icon()
                self._send_bytes(200, brand.ICO_PATH.read_bytes(), "image/x-icon", cache_control="public, max-age=3600")
                return

            if path == "/assets/workbench.png":
                if not brand.PNG_PATH.is_file():
                    brand.generate_workbench_icon()
                self._send_bytes(200, brand.PNG_PATH.read_bytes(), "image/png", cache_control="public, max-age=3600")
                return

            if path == "/assets/workbench_bg.jpg":
                if not brand.BG_JPG_PATH.is_file():
                    self._send_json(404, {"error": "Background artwork not found."})
                    return
                self._send_bytes(200, brand.BG_JPG_PATH.read_bytes(), "image/jpeg", cache_control="public, max-age=3600")
                return

            if path == "/api/health":
                ollama_info = model_gateway.probe_ollama(ollama_url=ollama_url)
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "app": brand.APP_NAME,
                        "publisher": brand.PUBLISHER,
                        "version": brand.APP_VERSION,
                        "port": self.server.server_address[1],
                        "ollama": ollama_info,
                    },
                )
                return

            if path == "/api/models":
                self._send_json(200, model_gateway.list_models(ollama_url=ollama_url))
                return

            if path == "/api/models/preflight":
                self._send_json(
                    200,
                    model_gateway.preflight_model(
                        model_id="builtin:simulator",
                        ollama_url=ollama_url,
                    ),
                )
                return

            if path == "/api/code-layers":
                layers = {}
                files = {
                    "1": ("projects/zero_to_agent_workbench/layer1_vanilla_loop.py", PROJECT_DIR / "layer1_vanilla_loop.py"),
                    "2": ("projects/zero_to_agent_workbench/layer2_mcp_tools.py", PROJECT_DIR / "layer2_mcp_tools.py"),
                    "3": ("projects/zero_to_agent_workbench/layer3_orchestrator_blueprint.py", PROJECT_DIR / "layer3_orchestrator_blueprint.py"),
                }
                for key, (rel_path, full_path) in files.items():
                    code_text = full_path.read_text(encoding="utf-8") if full_path.is_file() else "# File not found"
                    layers[key] = {"filename": rel_path, "code": code_text}
                self._send_json(200, {"layers": layers})
                return

            if path == "/api/debug-cases":
                self._send_json(200, {"cases": model_gateway.list_debug_cases()})
                return

            if path == "/api/resources":
                self._send_json(200, {"resources": _load_resources()})
                return

            self._send_json(404, {"error": f"Unknown endpoint: {path}"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        default_ollama = getattr(self.server, "ollama_url", model_gateway.DEFAULT_OLLAMA_URL)

        try:
            data = self._read_json_body()
            ollama_url = str(data.get("ollama_url") or default_ollama)

            if path == "/api/agent/run":
                result = model_gateway.run_agent_mission(
                    goal=str(data.get("goal") or ""),
                    model_id=str(data.get("model_id") or "builtin:simulator"),
                    api_key=str(data.get("api_key") or ""),
                    ollama_url=ollama_url,
                    max_turns=int(data.get("max_turns") or 4),
                )
                self._send_json(200, result)
                return

            if path == "/api/learner/challenge":
                challenge = model_gateway.get_learner_challenge(
                    layer=int(data.get("layer") if data.get("layer") is not None else 1),
                    mode=str(data.get("mode") or "quiz"),
                    model_id=str(data.get("model_id") or "builtin:simulator"),
                    api_key=str(data.get("api_key") or ""),
                    ollama_url=ollama_url,
                    generate_dynamic=bool(data.get("generate_dynamic", False)),
                    challenge_index=int(data.get("challenge_index") or 0),
                )
                self._send_json(200, challenge)
                return

            if path == "/api/learner/grade":
                graded = model_gateway.grade_learner_response(
                    challenge_id=str(data.get("challenge_id") or ""),
                    layer=int(data.get("layer") if data.get("layer") is not None else 1),
                    mode=str(data.get("mode") or "quiz"),
                    question=str(data.get("question") or ""),
                    expected_keywords=data.get("expected_keywords") if isinstance(data.get("expected_keywords"), list) else None,
                    selected_option=data.get("selected_option"),
                    correct_option=data.get("correct_option"),
                    learner_answer=str(data.get("learner_answer") or ""),
                    model_id=str(data.get("model_id") or "builtin:simulator"),
                    api_key=str(data.get("api_key") or ""),
                    ollama_url=ollama_url,
                    reference_answer=str(data.get("reference_answer") or ""),
                )
                self._send_json(200, graded)
                return

            if path == "/api/debug/check":
                checked = model_gateway.check_debug_fix(
                    case_id=str(data.get("case_id") or ""),
                    selected_option=data.get("selected_option"),
                    learner_explanation=str(data.get("learner_explanation") or ""),
                    model_id=str(data.get("model_id") or "builtin:simulator"),
                    api_key=str(data.get("api_key") or ""),
                    ollama_url=ollama_url,
                )
                self._send_json(200, checked)
                return

            if path == "/api/models/preflight":
                preflight = model_gateway.preflight_model(
                    model_id=str(data.get("model_id") or "builtin:simulator"),
                    api_key=str(data.get("api_key") or ""),
                    ollama_url=ollama_url,
                    live_ping=bool(data.get("live_ping", False)),
                )
                self._send_json(200, preflight)
                return

            if path == "/api/security/scan":
                scanned = model_gateway.scan_prompt_injection(
                    untrusted_text=str(data.get("untrusted_text") or ""),
                )
                self._send_json(200, scanned)
                return

            if path == "/api/resources":
                title = str(data.get("title") or "").strip()
                if not title:
                    raise ValueError("Title is required.")
                valid_url = _validate_http_url(str(data.get("url") or ""))
                provider = str(data.get("provider") or "Custom").strip() or "Custom"
                level = str(data.get("level") or "All Levels").strip() or "All Levels"
                description = str(data.get("description") or "").strip()
                raw_tags = data.get("tags") or []
                if isinstance(raw_tags, str):
                    tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
                elif isinstance(raw_tags, list):
                    tags = [str(t).strip() for t in raw_tags if str(t).strip()]
                else:
                    tags = []

                slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "site"
                resources = _load_resources()
                existing_ids = {str(r.get("id", "")) for r in resources}
                candidate_id = slug
                suffix = 2
                while candidate_id in existing_ids:
                    candidate_id = f"{slug}-{suffix}"
                    suffix += 1

                entry: Dict[str, Any] = {
                    "id": candidate_id,
                    "title": title,
                    "url": valid_url,
                    "provider": provider,
                    "level": level,
                    "tags": tags[:6],
                    "description": description or f"External learning resource on {provider}.",
                    "custom": True,
                }
                resources.append(entry)
                _save_resources(resources)
                self._send_json(201, {"status": "ok", "resource": entry, "resources": resources})
                return

            if path == "/api/resources/delete":
                target_id = str(data.get("id") or "").strip()
                if not target_id:
                    raise ValueError("Resource id is required.")
                resources = _load_resources()
                filtered = [r for r in resources if str(r.get("id", "")) != target_id]
                if len(filtered) == len(resources):
                    self._send_json(404, {"error": f"Resource not found: {target_id}"})
                    return
                _save_resources(filtered)
                self._send_json(200, {"status": "ok", "deleted_id": target_id, "resources": filtered})
                return

            self._send_json(404, {"error": f"Unknown API endpoint: {path}"})
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception as exc:
            self._send_json(400, {"error": str(exc)})


def run_server(
    host: str = "127.0.0.1",
    port: int = brand.DEFAULT_PORT,
    ollama_url: str = model_gateway.DEFAULT_OLLAMA_URL,
    open_browser: bool = False,
) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    brand.generate_workbench_icon()
    server = WorkbenchHTTPServer((host, port), WorkbenchHTTPHandler, ollama_url=ollama_url)
    url = f"http://{host}:{port}"
    print(f"=== {brand.APP_NAME} v{brand.APP_VERSION} ({brand.PUBLISHER}) running at {url} ===")
    print(f"Dashboard HTML : {_resolve_dashboard_html()}")
    print(f"Ollama URL     : {ollama_url}")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Workbench] Shutting down...")
    finally:
        server.server_close()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=f"{brand.APP_NAME} Web UI Server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=brand.DEFAULT_PORT, help=f"Port number (default {brand.DEFAULT_PORT})")
    parser.add_argument("--ollama-url", default=model_gateway.DEFAULT_OLLAMA_URL, help="Local Ollama URL")
    parser.add_argument("--open", action="store_true", help="Open browser automatically")
    args = parser.parse_args(argv)
    run_server(host=args.host, port=args.port, ollama_url=args.ollama_url, open_browser=args.open)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
