"""MCP server (plan 5c): the four company tools of tools.py over stdio, with the official
mcp SDK. The exposure agent can use them through pydantic-ai's MCP client instead of
in-process: sdm.agent.mcp_agent(), or the pipeline flag --mcp.

    uv run python -m sdm.mcp_server
    uv run python -m sdm.pipeline --split dev --cache record --mcp

The tools are read-only lookups: none of them sends, orders or contacts anyone.
"""
from mcp.server.mcpserver import MCPServer

from sdm import tools

INSTRUCTIONS = ("Read-only lookups of Talgrat Drive Systems' suppliers, sites, inbound lanes and exposure. "
                "No tool sends messages, places orders or contacts suppliers.")


def build_server(tool_functions=tools.AGENT_TOOLS) -> MCPServer:
    server = MCPServer(name="talgrat-supplier-tools", instructions=INSTRUCTIONS)
    for fn in tool_functions:
        server.add_tool(fn)
    return server


def main() -> None:
    build_server().run("stdio")


if __name__ == "__main__":
    main()
