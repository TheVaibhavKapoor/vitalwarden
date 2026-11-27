"""A small Model Context Protocol server over stdio, using only the standard library.

The data folder is fixed when the server starts. Tools that change data are
available only with --allow-writes.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

from . import __version__, agent, core, report, store

PROTOCOL = "2025-06-18"
SUPPORTED = ("2024-11-05", "2025-03-26", PROTOCOL)
FILES = [t.file for t in agent.TABLES]
TEXT = {"type": "string"}
VALUES = {"type": "object", "additionalProperties": {"type": "string"}}


def schema(properties: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


def tools(writable: bool) -> list[dict]:
    file = {"type": "string", "enum": FILES}
    fields = "; ".join(f"{t.file}: {', '.join(t.names)}" for t in agent.TABLES)
    listed = [
        {"name": "get_brief", "description": f"Today's {agent.NAME} summary and prioritised actions.",
         "inputSchema": schema({}, [])},
        {"name": "list_rows", "description": f"Read rows from a data file. Fields: {fields}",
         "inputSchema": schema({"file": file, "limit": {"type": "integer", "minimum": 1, "maximum": 500}}, ["file"])},
    ]
    if writable:
        listed += [
            {"name": "add_row", "description": f"Add one row. Confirm values with the user first. Fields: {fields}",
             "inputSchema": schema({"file": file, "values": VALUES}, ["file", "values"])},
            {"name": "update_row", "description": "Change exactly one row matched by 'where'. Confirm first.",
             "inputSchema": schema({"file": file, "where": VALUES, "values": VALUES}, ["file", "where", "values"])},
            {"name": "snooze_action", "description": "Hide an action for some days.",
             "inputSchema": schema({"id": TEXT, "days": {"type": "integer", "minimum": 1}}, ["id"])},
        ]
    return listed


def call(name: str, args: dict, folder: Path, writable: bool, today: date) -> str:
    spec = next((t for t in tools(writable) if t["name"] == name), None)
    if spec is None:
        raise core.DataError(f"tool '{name}' is not available")
    if not isinstance(args, dict):
        raise core.DataError("arguments must be an object")
    allowed, required = spec["inputSchema"]["properties"], spec["inputSchema"]["required"]
    wrong = [k for k in args if k not in allowed] + [k for k in required if k not in args]
    if wrong:
        raise core.DataError(f"wrong or missing argument(s): {', '.join(wrong)}")
    for key in ("where", "values"):
        if key in args and not isinstance(args[key], dict):
            raise core.DataError(f"'{key}' must be an object")
        if key in args and not all(isinstance(v, (str, int, float)) and not isinstance(v, bool)
                                   for v in args[key].values()):
            raise core.DataError(f"every value in '{key}' must be text or a number")
    for key in ("limit", "days"):
        if key in args and (isinstance(args[key], bool) or not isinstance(args[key], int)):
            raise core.DataError(f"'{key}' must be a whole number")
    if name == "get_brief":
        return report.build(folder, today, "json")
    if name == "list_rows":
        rows = core.read_table(folder, store.table_for(args["file"]))
        limit = max(1, min(args.get("limit", 100), 500))
        clean = [{k: v for k, v in row.items() if k != "_where"} for row in rows[-limit:]]
        return json.dumps({"total": len(rows), "rows": clean}, ensure_ascii=False)
    if name == "add_row":
        return store.add(folder, args["file"], args["values"], today)
    if name == "update_row":
        return store.update(folder, args["file"], args["where"], args["values"], today)
    return store.snooze(folder, str(args["id"]), args.get("days", 7), today)


def handle(message, folder: Path, writable: bool, today: date | None):
    """Return a response dict, or None for notifications."""
    if not isinstance(message, dict) or not isinstance(message.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
    if "id" not in message:
        return None
    method, params = message["method"], message.get("params") or {}
    reply = {"jsonrpc": "2.0", "id": message["id"]}
    if not isinstance(params, dict):
        return {**reply, "error": {"code": -32602, "message": "Invalid params"}}
    if method == "initialize":
        wanted = params.get("protocolVersion")
        reply["result"] = {"protocolVersion": wanted if wanted in SUPPORTED else PROTOCOL,
                           "capabilities": {"tools": {}},
                           "serverInfo": {"name": agent.NAME, "version": __version__}}
    elif method == "ping":
        reply["result"] = {}
    elif method == "tools/list":
        reply["result"] = {"tools": tools(writable)}
    elif method == "tools/call":
        try:
            text = call(params.get("name"), params.get("arguments") or {}, folder, writable, today or date.today())
            reply["result"] = {"content": [{"type": "text", "text": text}], "isError": False}
        except (core.DataError, OSError) as error:
            reply["result"] = {"content": [{"type": "text", "text": f"error: {error}"}], "isError": True}
    else:
        reply["error"] = {"code": -32601, "message": f"Method not found: {method}"}
    return reply


def serve(folder: Path, writable: bool, today: date | None = None, source=None, sink=None) -> None:
    source, sink = source or sys.stdin, sink or sys.stdout
    for stream in (source, sink):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", newline="\n")
    for line in source:
        if not line.strip():
            continue
        try:
            reply = handle(json.loads(line), folder, writable, today)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        if reply is not None:
            sink.write(json.dumps(reply) + "\n")
            sink.flush()
