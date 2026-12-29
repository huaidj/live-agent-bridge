"""JSON CLI over the same FastMCP tool registry and handlers as stdio."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import sys

from . import __version__

COMMANDS = ("list", "describe", "call", "session")
SESSION_TOOLS = {"observe", "unobserve", "poll_events"}
MAX_SESSION = {"observe", "poll", "unobserve"}


class UsageError(ValueError):
    """No request has been dispatched for this input."""


def emit(**data):
    print(json.dumps(data, allow_nan=False, separators=(",", ":")), flush=True)


def error(code, message, **context):
    emit(ok=False, error={"code": code, "message": str(message)}, **context)
    return 2 if code == "invalid_request" else 1


class ToolParser(argparse.ArgumentParser):
    def error(self, message):
        raise SystemExit(error("invalid_request", message))


def add_commands(sub):
    sub.add_parser("list", help="List MCP tools as JSON, offline")
    describe = sub.add_parser("describe", help="Show MCP schema and CLI policy")
    describe.add_argument("tool")
    for name, help_text in (("session", "Read JSON lines until EOF or first failure"),
                            ("call", "Run one MCP tool")):
        parser = sub.add_parser(name, help=help_text, allow_abbrev=False)
        parser.add_argument("--write", action="store_true", help="Permit changes for this invocation")
        if name == "call":
            parser.add_argument("tool")
            source = parser.add_mutually_exclusive_group()
            source.add_argument("--args", metavar="JSON")
            source.add_argument("--stdin", action="store_true", help="Read one UTF-8 JSON object")


def parse_object(raw):
    def pairs(items):
        data = {}
        for key, value in items:
            if key in data:
                raise ValueError(f"Duplicate key {key!r}")
            data[key] = value
        return data

    def number(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("Expected finite numbers")
        return parsed

    try:
        value = json.loads(raw, object_pairs_hook=pairs, parse_float=number, parse_constant=number)
    except (ValueError, RecursionError) as exc:
        raise UsageError(f"Invalid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise UsageError("Expected a JSON object")
    return value


def policy(tool):
    if tool.name == "m4l_bridge":
        return "preview"
    if tool.name in SESSION_TOOLS:
        return "session"
    # Auditioning changes audible output even though the Set stays unchanged.
    if tool.name != "preview" and tool.annotations and tool.annotations.readOnlyHint is True:
        return "read"
    return "write"


def check(tool, arguments, *, write, session):
    from jsonschema import Draft202012Validator

    schema = dict(tool.inputSchema, additionalProperties=False)
    issue = next(Draft202012Validator(schema).iter_errors(arguments), None)
    if issue:
        raise UsageError(f"{issue.json_path}: {issue.message}")
    kind = policy(tool)
    if kind == "session" or (kind == "preview" and arguments["action"] in MAX_SESSION):
        if not session:
            raise UsageError("Use session to keep the subscription owner alive")
    if kind == "write" and not write:
        raise UsageError(f"{tool.name} requires --write")
    if kind == "preview" and arguments.get("write"):
        if arguments["action"] not in ("set", "call") or not write:
            raise UsageError("M4L write=true requires set or call and --write")


def decode(reply):
    if isinstance(reply, tuple):
        return reply[1]
    if len(reply) != 1 or not hasattr(reply[0], "text"):
        raise RuntimeError("Unexpected MCP response")
    text = reply[0].text
    return json.loads(text) if text.lstrip().startswith(("{", "[")) else text


async def invoke(mcp, catalog, request, *, write, session):
    name = request.get("tool")
    context = {"tool": name}
    if "id" in request:
        context["id"] = request["id"]
    try:
        if request.keys() - {"id", "tool", "arguments"}:
            raise UsageError("Allowed fields are id, tool, arguments")
        if not isinstance(name, str) or name not in catalog:
            raise UsageError(f"Unknown tool {name!r}")
        arguments = request.get("arguments", {})
        check(catalog[name], arguments, write=write, session=session)
    except UsageError as exc:
        return error("invalid_request", exc, **context)
    try:
        value = decode(await mcp.call_tool(name, arguments))
        if isinstance(value, dict):
            failed = (value.get("ok") is False or value.get("verified") is False
                      or value.get("status") in ("error", "failed", "partial", "unsupported"))
            if name == "batch":
                failed |= value.get("completed") != value.get("total")
            if failed:
                return error("tool_error", value.get("detail") or "Inspect result before continuing",
                             result=value, **context)
        emit(ok=True, result=value, **context)
        return 0
    except Exception as exc:
        # Do not retry a lost reply, including after a possible write.
        return error("execution_failed", exc, **context)


async def run(args, mcp=None):
    clients = ()
    if mcp is None:
        from . import server, server_m4l

        mcp = server.mcp
        clients = (server_m4l, server)
    catalog = {tool.name: tool for tool in await mcp.list_tools()}
    if args.cmd == "list":
        emit(ok=True, version=__version__, count=len(catalog), result=sorted(catalog))
        return 0
    if args.cmd == "describe":
        if args.tool not in catalog:
            return error("invalid_request", f"Unknown tool {args.tool!r}")
        tool = catalog[args.tool]
        emit(ok=True, version=__version__, cliPolicy=policy(tool),
             result=tool.model_dump(mode="json", by_alias=True, exclude_none=True))
        return 0
    stream = getattr(sys.stdin, "buffer", sys.stdin)
    try:
        if args.cmd == "call":
            raw = stream.read() if args.stdin else ("{}" if args.args is None else args.args)
            request = {"tool": args.tool, "arguments": parse_object(raw)}
            return await invoke(mcp, catalog, request, write=args.write, session=False)
        # Reading from a pipe must not starve the event pumps while the client waits.
        while line := await asyncio.to_thread(stream.readline):
            if line.strip():
                code = await invoke(mcp, catalog, parse_object(line), write=args.write, session=True)
                if code:
                    return code
        return 0
    except UsageError as exc:
        return error("invalid_request", exc)
    finally:
        for module in clients:
            if module._client is not None:
                await module._client.close()
                module._client = None
