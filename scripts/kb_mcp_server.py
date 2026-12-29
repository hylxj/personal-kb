#!/usr/bin/env python3
"""
Zero-dependency MCP (Model Context Protocol) stdio server for personal-kb.
Works across Antigravity (work & home), Cursor, Claude Code, Cherry Studio (DeepSeek), etc.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kb_manager as km


TOOLS = [
    {
        "name": "kb_search",
        "description": (
            "Search the user's personal knowledge base (D:\\personal-kb) across company projects, "
            "foreign trade, personal notes, and other categories. ALWAYS call this BEFORE answering "
            "a recurring technical/business question or BEFORE creating/updating a KB document to avoid duplication."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keywords (Chinese or English)."},
                "category": {
                    "type": "string",
                    "description": "Optional category filter: 01-company | 02-foreign-trade | 03-personal | 04-other",
                    "default": "",
                },
                "limit": {"type": "integer", "description": "Max results (default 8).", "default": 8},
            },
            "required": ["query"],
        },
    },
    {
        "name": "kb_index",
        "description": "Return the full INDEX.md overview of all documents in the personal knowledge base.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "kb_read",
        "description": "Read the full Markdown content of an existing knowledge base document by relative path.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path such as 02-foreign-trade/google-seo-gsc.md"}
            },
            "required": ["path"],
        },
    },
    {
        "name": "kb_upsert",
        "description": (
            "Create or UPDATE/MERGE a Markdown knowledge document, automatically rebuild INDEX.md and SQLite index, "
            "and optionally commit & push to the user's personal GitHub repo (personal-kb). "
            "CRITICAL: Always search and read any existing document on the same topic first, then merge/revise "
            "outdated solutions instead of creating duplicate files."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path e.g. 01-company/keyence-sr-g100-scanner-pairing.md"},
                "title": {"type": "string", "description": "Concise document title"},
                "category": {
                    "type": "string",
                    "enum": ["01-company", "02-foreign-trade", "03-personal", "04-other"],
                },
                "tags": {"type": "array", "items": {"type": "string"}},
                "summary": {"type": "string", "description": "One-sentence summary for INDEX.md"},
                "content": {"type": "string", "description": "Full merged Markdown body (without YAML frontmatter)"},
                "sources": {"type": "array", "items": {"type": "string"}, "default": []},
                "push": {"type": "boolean", "description": "Auto git commit & push to personal GitHub (default true)", "default": True},
                "commit_message": {"type": "string", "default": ""},
            },
            "required": ["path", "title", "category", "tags", "summary", "content"],
        },
    },
    {
        "name": "kb_sync",
        "description": "Pull latest changes from personal GitHub (git pull --rebase) and rebuild local index.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def send(msg: dict):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle_tool(name: str, args: dict):
    if name == "kb_search":
        res = km.search_kb(args.get("query", ""), args.get("category", ""), int(args.get("limit", 8)))
        return json.dumps(res, ensure_ascii=False, indent=2)
    elif name == "kb_index":
        if not km.INDEX_PATH.exists():
            km.rebuild_index()
        return km.INDEX_PATH.read_text(encoding="utf-8", errors="replace")
    elif name == "kb_read":
        p = km.KB_ROOT / args["path"]
        if not p.exists():
            raise FileNotFoundError(f"Document not found: {args['path']}")
        return p.read_text(encoding="utf-8", errors="replace")
    elif name == "kb_upsert":
        res = km.upsert_doc(
            rel_path=args["path"],
            title=args["title"],
            category=args["category"],
            tags=args.get("tags", []),
            summary=args["summary"],
            content=args["content"],
            sources=args.get("sources", []),
            push=bool(args.get("push", True)),
            commit_msg=args.get("commit_message", ""),
        )
        return json.dumps(res, ensure_ascii=False, indent=2)
    elif name == "kb_sync":
        res = km.sync_pull()
        return json.dumps(res, ensure_ascii=False, indent=2)
    else:
        raise ValueError(f"Unknown tool: {name}")


def main():
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        req_id = req.get("id")
        method = req.get("method", "")

        if method == "initialize":
            send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "personal-kb", "version": "1.0.0"},
                    },
                }
            )
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            params = req.get("params", {})
            t_name = params.get("name", "")
            t_args = params.get("arguments", {}) or {}
            try:
                text = handle_tool(t_name, t_args)
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"content": [{"type": "text", "text": text}]},
                    }
                )
            except Exception as exc:
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "isError": True,
                            "content": [{"type": "text", "text": f"Error: {exc}"}],
                        },
                    }
                )
        elif req_id is not None:
            send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            )


if __name__ == "__main__":
    main()
