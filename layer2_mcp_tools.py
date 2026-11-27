#!/usr/bin/env python3
"""
Layer 2: Tool Integration & Model Context Protocol (MCP) Pattern
----------------------------------------------------------------
THE CORE LESSON:
In Layer 1, functions were hardcoded into a single file.
In Layer 2, we introduce the Model Context Protocol (MCP) concept:
- Agents don't need all tools inside their code.
- Instead, tools live in standalone "Servers" (MCP Servers).
- The agent queries the Server: "What tools do you have?", gets a standardized
  schema, calls tools via JSON-RPC, and stays decoupled.

This example builds an MCP-style Client & Tool Dispatcher with type-safe schemas.
"""

import json
from typing import Dict, Any, Callable

class MCPServer:
    """Simulates an MCP Server exposing local resources and tools."""
    def __init__(self, name: str):
        self.name = name
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.handlers: Dict[str, Callable] = {}

    def register_tool(self, name: str, description: str, input_schema: dict, handler: Callable):
        self.tools[name] = {
            "name": name,
            "description": description,
            "input_schema": input_schema
        }
        self.handlers[name] = handler

    def list_tools(self) -> list:
        return list(self.tools.values())

    def call_tool(self, name: str, arguments: dict) -> dict:
        if name not in self.handlers:
            return {"error": f"Tool '{name}' not found on server '{self.name}'"}
        try:
            result = self.handlers[name](**arguments)
            return {"result": result, "status": "success"}
        except Exception as e:
            return {"error": str(e), "status": "failed"}

# ============================================================================
# CREATE MCP TOOLS: Filesystem & Math Servers
# ============================================================================

fs_server = MCPServer("filesystem_server")

def read_workspace_file(file_path: str):
    """Safely reads content from workspace."""
    return f"[MOCK CONTENT of {file_path}]: Project initialized on 2026-11-24."

def write_workspace_file(file_path: str, content: str):
    return f"Successfully wrote {len(content)} characters to {file_path}"

fs_server.register_tool(
    name="read_file",
    description="Read file contents from local disk",
    input_schema={"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]},
    handler=read_workspace_file
)

fs_server.register_tool(
    name="write_file",
    description="Write file contents to local disk",
    input_schema={"type": "object", "properties": {"file_path": {"type": "string"}, "content": {"type": "string"}}, "required": ["file_path", "content"]},
    handler=write_workspace_file
)

# ============================================================================
# AGENT MCP CLIENT (How Antigravity & Claude Code talk to MCP servers)
# ============================================================================

class AgentMCPClient:
    def __init__(self):
        self.servers: Dict[str, MCPServer] = {}

    def connect(self, server: MCPServer):
        self.servers[server.name] = server
        print(f"🔌 Connected to MCP Server: {server.name} ({len(server.list_tools())} tools registered)")

    def get_all_tool_schemas(self) -> list:
        all_tools = []
        for server in self.servers.values():
            all_tools.extend(server.list_tools())
        return all_tools

    def execute_tool_call(self, tool_name: str, args: dict) -> dict:
        for server in self.servers.values():
            if tool_name in server.tools:
                return server.call_tool(tool_name, args)
        return {"error": f"Tool {tool_name} not found across connected servers."}

# ============================================================================
# DEMONSTRATION
# ============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("LAYER 2: MODEL CONTEXT PROTOCOL (MCP) INTERACTION DEMO")
    print("=" * 70)
    
    client = AgentMCPClient()
    client.connect(fs_server)
    
    print("\n📋 1. Agent asks: 'What tools are available?'")
    tools = client.get_all_tool_schemas()
    print(json.dumps(tools, indent=2))
    
    print("\n🚀 2. Agent invokes 'write_file' via MCP protocol:")
    result = client.execute_tool_call("write_file", {
        "file_path": "config/settings.json",
        "content": '{"theme": "dark", "model": "gemini-flash"}'
    })
    print("Result:", result)
