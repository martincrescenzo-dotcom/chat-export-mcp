# chat-export-mcp

Zero-dependency **MCP server, CLI & Agent Skill** that lets Claude Code, Claude Desktop, Cursor, or any MCP client read and export your **local chat and AI session logs** offline:

- **Claude Code sessions** (`~/.claude/projects/**/*.jsonl`)
- **ChatGPT & Claude data exports** (`conversations.json` or export `.zip`)
- **WhatsApp** `.txt`, **Telegram Desktop** `result.json`, **DiscordChatExporter** `.json`

One Python file, standard library only, 100% offline. Nothing is uploaded.

Ask your agent things like *"export my latest Claude Code session to PDF"*, *"summarize what Bob said about the deposit in this WhatsApp export"*, *"find every message mentioning 'invoice'"*, or *"who sent the most messages and when did the chat start"*.

Need a sealed PDF for a lawyer, HR, client audit, insurer, or court file? [ChatExhibit](https://martincrescenzo-dotcom.github.io/chatexhibit/) makes one in your browser from the same export: free chat-style PDF, or a numbered, SHA-256-hashed Exhibit edition for **EUR 9 one-time**.

## Tools
- `list_claude_code_sessions(project?, limit?)`: lists local `~/.claude/projects/**/*.jsonl` Claude Code sessions newest first.
- `read_chat_export(path, query?, sender?, offset?, limit?)`: numbered messages (date, sender, text), keyword/sender filter, paging, plus the SHA-256 of the file.
- `chat_export_stats(path)`: messages per sender, first/last date, SHA-256.
- `export_chat_html(path, output?)`: writes a printable HTML transcript (numbered messages, SHA-256) next to the export; open it and Print > Save as PDF. For an evidence-ready PDF with cover sheet and page numbers, use [ChatExhibit](https://martincrescenzo-dotcom.github.io/chatexhibit/) (€9).

## Hand a transcript to someone else, and let them check it
- `export_chat_markdown(path, output?, footer?)`: writes a numbered Markdown transcript with a footer that holds its SHA-256.
- `verify_transcript(path, source?)`: checks that transcript. Give it the original export and it lists every message that was changed, added or removed.

The person or agent who gets the file can check it with one command, with nothing to install first if they have `uvx`. See [how to check a transcript](https://martincrescenzo-dotcom.github.io/chatexhibit/verify-transcript/) for the command and for what a match does not show. `footer=false` leaves the footer out.

## Install
### Agent Skill (Claude Code, Cursor, Windsurf, Codex — via `skills.sh`)
```bash
npx skills add martincrescenzo-dotcom/chat-export-mcp
```

### Claude Code Plugin Marketplace
```bash
/plugin marketplace add martincrescenzo-dotcom/chat-export-mcp
/plugin install chat-export-pdf@chat-export-mcp
```

### Zero-install Browser Tool (Claude Code & Codex CLI `.jsonl` -> Markdown / PDF)
Open [ChatExhibit Claude Code & Codex Transcript Exporter](https://martincrescenzo-dotcom.github.io/chatexhibit/claude-code-transcript-to-pdf/) — 100% offline in your browser (free Markdown `.md` & chat PDF; €9 one-time sealed Exhibit PDF with SHA-256 verification).

[![Add to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/en/install-mcp?name=chat-export&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyItLWZyb20iLCJnaXQraHR0cHM6Ly9naXRodWIuY29tL21hcnRpbmNyZXNjZW56by1kb3Rjb20vY2hhdC1leHBvcnQtbWNwIiwiY2hhdC1leHBvcnQtbWNwIl19) [![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_MCP-0098FF?logo=visualstudiocode)](https://insiders.vscode.dev/redirect/mcp/install?name=chat-export&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22--from%22%2C%22git%2Bhttps%3A%2F%2Fgithub.com%2Fmartincrescenzo-dotcom%2Fchat-export-mcp%22%2C%22chat-export-mcp%22%5D%7D)

One-click: download [chat-export-mcp.mcpb](https://github.com/martincrescenzo-dotcom/chat-export-mcp/releases/latest/download/chat-export-mcp.mcpb) and open it in Claude Desktop. Or with [uv](https://docs.astral.sh/uv/) (no clone):
```json
{"mcpServers": {"chat-export": {"command": "uvx", "args": ["--from", "git+https://github.com/martincrescenzo-dotcom/chat-export-mcp", "chat-export-mcp"]}}}
```

### One-command CLI (Claude Code / ChatGPT / WhatsApp to printable HTML/PDF)
```bash
uvx --from git+https://github.com/martincrescenzo-dotcom/chat-export-mcp chat-export-mcp --list-claude-code
uvx --from git+https://github.com/martincrescenzo-dotcom/chat-export-mcp chat-export-mcp --export ~/.claude/projects/<project>/<session>.jsonl
```

### Claude Code Skill & `/export-pdf` command
Includes `SKILL.md` and `.claude/commands/export-pdf.md` for Claude Code / Cursor Agent Skills.

Or manually:
```bash
curl -O https://raw.githubusercontent.com/martincrescenzo-dotcom/chat-export-mcp/main/chat_export_mcp.py
```
Claude Desktop (`claude_desktop_config.json`) or Cursor (`.cursor/mcp.json`):
```json
{"mcpServers": {"chat-export": {"command": "python3", "args": ["/full/path/to/chat_export_mcp.py"]}}}
```

## Need a sealed PDF for a lawyer, HR, client audit, or court?
[ChatExhibit](https://martincrescenzo-dotcom.github.io/chatexhibit/) turns the same exports into a PDF in your browser. Free: chat-style PDF. **Exhibit edition (EUR 9 one-time):** numbered transcript with exhibit label, SHA-256 of the export, date/keyword/sender excerpts with visible gaps, independent offline verifier ([verify.html](https://martincrescenzo-dotcom.github.io/chatexhibit/verify.html)), no branding. Agents can find purchase details in its [llms.txt](https://martincrescenzo-dotcom.github.io/chatexhibit/llms.txt). Not legal advice.

See also: [chatgpt-claude-to-pdf](https://github.com/martincrescenzo-dotcom/chatgpt-claude-to-pdf) · [whatsapp-chat-to-pdf](https://github.com/martincrescenzo-dotcom/whatsapp-chat-to-pdf) · [telegram-chat-to-pdf](https://github.com/martincrescenzo-dotcom/telegram-chat-to-pdf) · [discord-chat-to-pdf](https://github.com/martincrescenzo-dotcom/discord-chat-to-pdf)

MCP Registry name: `mcp-name: io.github.martincrescenzo-dotcom/chat-export-mcp`

MIT License.
