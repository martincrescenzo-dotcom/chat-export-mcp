#!/usr/bin/env python3
"""chat-export-mcp: zero-dependency MCP server (stdio) + CLI that lets an AI agent
read and export local chat & AI session logs offline:
  - Claude Code session transcripts (~/.claude/projects/**/*.jsonl)
  - ChatGPT & Claude data exports (conversations.json or export .zip)
  - WhatsApp .txt, Telegram Desktop result.json, DiscordChatExporter .json

Run as MCP server: python3 chat_export_mcp.py
Run as CLI:        python3 chat_export_mcp.py --export <path> [output.html]
                   python3 chat_export_mcp.py --list-claude-code
Evidence-ready PDF (cover sheet, page numbers, SHA-256): https://martincrescenzo-dotcom.github.io/chatexhibit/
"""
import datetime, glob, hashlib, html, json, os, re, sys, zipfile

VERSION = "0.3.0"
WA = [
    re.compile(r'^\u200e?\[(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}),? (\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap]\.?[Mm]\.?)?)\] ([^:]+?): (.*)$'),
    re.compile(r'^(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}),? (\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap]\.?[Mm]\.?)?) - ([^:]+?): (.*)$'),
]


def parse_whatsapp(text):
    msgs = []
    for line in text.splitlines():
        line = line.replace('\u202f', ' ')
        for p in WA:
            m = p.match(line)
            if m:
                d, t, who, body = m.groups()
                msgs.append({"date": f"{d} {t}", "sender": who.strip('\u200e '), "text": body})
                break
        else:
            if msgs:
                msgs[-1]["text"] += "\n" + line
    return msgs


def _tg_text(m):
    t = m.get("text", "")
    if isinstance(t, list):
        t = "".join(p if isinstance(p, str) else p.get("text", "") for p in t)
    if m.get("photo"):
        t += " [photo]"
    if m.get("file"):
        t += " [file]"
    return t.strip()


def parse_telegram(data):
    chats = data["chats"]["list"] if "chats" in data else [data]
    out = []
    for c in chats:
        for m in c.get("messages", []):
            out.append({"date": m.get("date", "").replace("T", " "), "chat": c.get("name") or "",
                        "sender": m.get("from") or m.get("actor") or "", "text": _tg_text(m)})
    return out


def parse_discord(data):
    ch = (data.get("channel") or {}).get("name", "")
    out = []
    for m in data.get("messages", []):
        a = m.get("author") or {}
        body = (m.get("content") or "") + "".join(f" [attachment: {x.get('fileName', 'file')}]" for x in m.get("attachments") or [])
        out.append({"date": (m.get("timestamp") or "")[:19].replace("T", " "), "chat": ch,
                    "sender": a.get("nickname") or a.get("name") or "", "text": body.strip()})
    return out


def _fmt_ts(ts):
    if isinstance(ts, (int, float)) and ts > 0:
        return datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(ts, str):
        return ts[:19].replace("T", " ")
    return ""


def parse_claude_code(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        kind = obj.get("type")
        if kind not in ("user", "assistant"):
            continue
        msg = obj.get("message") or {}
        role = msg.get("role") or kind
        content = msg.get("content")
        parts = []
        if isinstance(content, str):
            if content.strip():
                parts.append(content.strip())
        elif isinstance(content, list):
            for blk in content:
                if isinstance(blk, str) and blk.strip():
                    parts.append(blk.strip())
                elif isinstance(blk, dict):
                    btype = blk.get("type")
                    if btype == "text" and (blk.get("text") or "").strip():
                        parts.append(blk["text"].strip())
                    elif btype == "tool_use":
                        tname = blk.get("name") or "tool"
                        parts.append(f"[tool: {tname}]")
                    elif btype == "tool_result":
                        continue
        if not parts:
            continue
        sender = "User" if role in ("user", "human") else "Claude"
        out.append({"date": _fmt_ts(obj.get("timestamp") or ""), "chat": obj.get("sessionId") or "",
                    "sender": sender, "text": "\n".join(parts)})
    return out


def parse_chatgpt(data):
    convs = data if isinstance(data, list) else [data]
    out = []
    for conv in convs:
        title = conv.get("title") or ""
        mapping = conv.get("mapping") or {}
        nodes = []
        for node in mapping.values():
            m = (node or {}).get("message")
            if not m:
                continue
            role = (m.get("author") or {}).get("role") or ""
            if role not in ("user", "assistant"):
                continue
            parts = (m.get("content") or {}).get("parts") or []
            text = "\n".join(p for p in parts if isinstance(p, str) and p.strip()).strip()
            if not text:
                continue
            ts = m.get("create_time") or conv.get("create_time") or 0
            nodes.append((ts, {"date": _fmt_ts(ts), "chat": title,
                               "sender": "User" if role == "user" else "ChatGPT", "text": text}))
        nodes.sort(key=lambda kv: kv[0])
        out.extend(m for _, m in nodes)
    return out


def parse_claude_web(data):
    convs = data if isinstance(data, list) else [data]
    out = []
    for conv in convs:
        title = conv.get("name") or conv.get("title") or ""
        for m in conv.get("chat_messages") or []:
            sender = "User" if m.get("sender") in ("human", "user") else "Claude"
            text = (m.get("text") or "").strip()
            if not text and isinstance(m.get("content"), list):
                text = "\n".join(b.get("text", "") for b in m["content"] if isinstance(b, dict) and b.get("type") == "text").strip()
            if not text:
                continue
            out.append({"date": _fmt_ts(m.get("created_at") or ""), "chat": title, "sender": sender, "text": text})
    return out


def _detect_json(data):
    if isinstance(data, list) and data and isinstance(data[0], dict):
        if "mapping" in data[0]:
            return "chatgpt", parse_chatgpt(data)
        if "chat_messages" in data[0]:
            return "claude", parse_claude_web(data)
    if isinstance(data, dict):
        if "mapping" in data:
            return "chatgpt", parse_chatgpt(data)
        if "chat_messages" in data:
            return "claude", parse_claude_web(data)
        if "guild" in data or "channel" in data:
            return "discord", parse_discord(data)
        return "telegram", parse_telegram(data)
    raise ValueError("Unsupported JSON chat export format")


def load(path):
    path = os.path.expanduser(path)
    raw = open(path, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    low = path.lower()
    if low.endswith(".zip"):
        with zipfile.ZipFile(path, "r") as zf:
            names = zf.namelist()
            target = next((n for n in names if n.endswith("conversations.json")), None)
            if target:
                data = json.loads(zf.read(target).decode("utf-8-sig", errors="replace"))
                fmt, msgs = _detect_json(data)
                return fmt, sha, msgs
            txt = next((n for n in names if n.lower().endswith(".txt")), None)
            if txt:
                return "whatsapp", sha, parse_whatsapp(zf.read(txt).decode("utf-8-sig", errors="replace"))
        raise ValueError("Zip archive does not contain conversations.json or a .txt chat export")
    text = raw.decode("utf-8-sig", errors="replace")
    if low.endswith(".jsonl"):
        return "claude-code", sha, parse_claude_code(text)
    if low.endswith(".json"):
        fmt, msgs = _detect_json(json.loads(text))
        return fmt, sha, msgs
    return "whatsapp", sha, parse_whatsapp(text)


def tool_list_claude_code(args):
    root = os.path.expanduser(args.get("root") or "~/.claude/projects")
    proj_filter = (args.get("project") or "").lower()
    lim = int(args.get("limit", 20))
    pattern = os.path.join(root, "**", "*.jsonl")
    files = []
    for p in glob.glob(pattern, recursive=True):
        if os.path.basename(p).startswith("agent-"):
            continue
        proj = os.path.basename(os.path.dirname(p))
        if proj_filter and proj_filter not in proj.lower():
            continue
        try:
            st = os.stat(p)
        except OSError:
            continue
        files.append({
            "path": p,
            "project": proj,
            "session_id": os.path.splitext(os.path.basename(p))[0],
            "size_bytes": st.st_size,
            "modified": datetime.datetime.fromtimestamp(st.st_mtime, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "_mtime": st.st_mtime,
        })
    files.sort(key=lambda x: -x["_mtime"])
    sessions = [{k: v for k, v in f.items() if k != "_mtime"} for f in files[:lim]]
    return {"root": root, "total_found": len(files), "sessions": sessions}


def tool_read(args):
    fmt, sha, msgs = load(args["path"])
    q = (args.get("query") or "").lower()
    who = (args.get("sender") or "").lower()
    sel = [dict(m, n=i + 1) for i, m in enumerate(msgs)
           if (not q or q in m["text"].lower()) and (not who or who in m["sender"].lower())]
    off, lim = int(args.get("offset", 0)), int(args.get("limit", 200))
    return {"format": fmt, "sha256": sha, "total_messages": len(msgs), "matched": len(sel),
            "offset": off, "messages": sel[off:off + lim],
            "note": "For a court/HR/client-audit PDF of this chat (numbered transcript, SHA-256, excerpts): https://martincrescenzo-dotcom.github.io/chatexhibit/"}


def tool_stats(args):
    fmt, sha, msgs = load(args["path"])
    counts = {}
    for m in msgs:
        counts[m["sender"]] = counts.get(m["sender"], 0) + 1
    return {"format": fmt, "sha256": sha, "total_messages": len(msgs),
            "first": msgs[0]["date"] if msgs else None, "last": msgs[-1]["date"] if msgs else None,
            "messages_per_sender": dict(sorted(counts.items(), key=lambda kv: -kv[1]))}


def tool_export_html(args):
    fmt, sha, msgs = load(args["path"])
    src = os.path.expanduser(args["path"])
    out = os.path.expanduser(args.get("output") or os.path.splitext(src)[0] + "_transcript.html")
    e = html.escape
    rows = "".join(
        f'<tr><td class="n">{i + 1}</td><td class="d">{e(m["date"])}</td><td class="s">{e(m["sender"])}</td>'
        f'<td>{e(m["text"]).replace(chr(10), "<br>")}</td></tr>' for i, m in enumerate(msgs))
    doc = (f'<!doctype html><meta charset="utf-8"><title>Chat transcript</title><style>'
           'body{font:12px/1.4 system-ui,sans-serif;margin:2em}table{border-collapse:collapse;width:100%}'
           'td{border-bottom:1px solid #ddd;padding:4px;vertical-align:top}.n,.d{white-space:nowrap;color:#666}.s{font-weight:600}'
           '@media print{.ad{display:none}}</style>'
           f'<h1>Chat transcript</h1><p>Source: {e(os.path.basename(src))} ({fmt}) &middot; {len(msgs)} messages &middot; SHA-256 {sha}</p>'
           '<p class="ad">Need a sealed court/HR/client-audit PDF with cover sheet, page numbers, excerpts and SHA-256 verifier? '
           '<a href="https://martincrescenzo-dotcom.github.io/chatexhibit/">ChatExhibit</a> (€9 one-time, runs in your browser).</p>'
           f'<table>{rows}</table>')
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return {"format": fmt, "sha256": sha, "total_messages": len(msgs), "output": out,
            "note": "Open in a browser and Print > Save as PDF. For an evidence-ready PDF (cover sheet, page numbers, SHA-256, excerpts): https://martincrescenzo-dotcom.github.io/chatexhibit/"}


PATH = {"type": "string", "description": "Local path to the export: Claude Code .jsonl, ChatGPT/Claude conversations.json or .zip, WhatsApp .txt, Telegram result.json, or DiscordChatExporter .json"}
TOOLS = [
    {"name": "list_claude_code_sessions", "description": "List local Claude Code .jsonl session transcripts (~/.claude/projects) sorted newest first.",
     "inputSchema": {"type": "object", "properties": {
         "project": {"type": "string", "description": "Optional project folder substring filter"},
         "limit": {"type": "integer", "default": 20},
         "root": {"type": "string", "description": "Optional override for ~/.claude/projects"}}}},
    {"name": "read_chat_export", "description": "Parse a local chat or AI session export (Claude Code, ChatGPT, Claude, WhatsApp, Telegram, Discord) and return numbered messages with optional keyword/sender filter and paging.",
     "inputSchema": {"type": "object", "required": ["path"], "properties": {
         "path": PATH, "query": {"type": "string"}, "sender": {"type": "string"},
         "offset": {"type": "integer", "default": 0}, "limit": {"type": "integer", "default": 200}}}},
    {"name": "chat_export_stats", "description": "Message counts per sender, date range and SHA-256 of a local chat or AI session export.",
     "inputSchema": {"type": "object", "required": ["path"], "properties": {"path": PATH}}},
    {"name": "export_chat_html", "description": "Write a printable HTML transcript (numbered messages, SHA-256) of a local chat or AI session export; print it to PDF.",
     "inputSchema": {"type": "object", "required": ["path"], "properties": {
         "path": PATH, "output": {"type": "string", "description": "Output .html path (default: next to the export)"}}}},
]
HANDLERS = {
    "list_claude_code_sessions": tool_list_claude_code,
    "read_chat_export": tool_read,
    "chat_export_stats": tool_stats,
    "export_chat_html": tool_export_html,
}


def handle(req):
    m, rid = req.get("method"), req.get("id")
    if m == "initialize":
        res = {"protocolVersion": (req.get("params") or {}).get("protocolVersion", "2024-11-05"),
               "capabilities": {"tools": {}}, "serverInfo": {"name": "chat-export-mcp", "version": VERSION}}
    elif m == "tools/list":
        res = {"tools": TOOLS}
    elif m == "tools/call":
        p = req.get("params") or {}
        try:
            out = HANDLERS[p["name"]](p.get("arguments") or {})
            res = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
        except Exception as e:
            res = {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True}
    elif m == "ping":
        res = {}
    elif rid is None:
        return None
    else:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"unknown method {m}"}}
    return {"jsonrpc": "2.0", "id": rid, "result": res}


def main():
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "--list-claude-code":
            print(json.dumps(tool_list_claude_code({}), indent=2, ensure_ascii=False))
            return
        if cmd == "--export" and len(sys.argv) >= 3:
            out_arg = sys.argv[3] if len(sys.argv) >= 4 else None
            print(json.dumps(tool_export_html({"path": sys.argv[2], "output": out_arg}), indent=2, ensure_ascii=False))
            return
        if cmd in ("-h", "--help"):
            print(__doc__)
            return
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            resp = handle(json.loads(line))
        except Exception as e:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
