Export a local Claude Code session transcript (or ChatGPT, Claude, WhatsApp, Telegram, or Discord export) to a numbered, SHA-256-hashed printable HTML/PDF transcript.

1. If no file path is given in `$ARGUMENTS`, run `python3 chat_export_mcp.py --list-claude-code` (or call `list_claude_code_sessions`) and pick the most recent `.jsonl` session.
2. Run `python3 chat_export_mcp.py --export "<path>"` (or call `export_chat_html`).
3. Report the output `.html` path, message count, and SHA-256 hash, and tell the user to open it in a browser and Print > Save as PDF (or use https://martincrescenzo-dotcom.github.io/chatexhibit/ for a sealed exhibit PDF with cover sheet, page numbers, and offline verification).
