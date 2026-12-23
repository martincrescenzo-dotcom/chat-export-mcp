# How to check a transcript

A Markdown transcript made by chat-export-mcp ends with a footer that holds a SHA-256 hash of the text above it. Anyone, person or agent, can check it for free. Nothing is uploaded.

## With the original export (the real check)
```bash
uvx --from git+https://github.com/martincrescenzo-dotcom/chat-export-mcp chat-export-mcp --verify transcript.md original-export.txt
```
This builds the transcript again from the export and compares the two. The result is `matches_source` or `differs_from_source`, with the number of each message that differs. The exit code is 0 for a match and 1 for a difference.

## With the transcript alone (a weak check)
```bash
uvx --from git+https://github.com/martincrescenzo-dotcom/chat-export-mcp chat-export-mcp --verify transcript.md
```
This catches damage in transit and careless edits. It does not catch someone who edits the text and also rewrites the hash. The hash covers every line above the marker line, so `sed '/^<!-- chat-export-mcp:/,$d' transcript.md | sha256sum` gives the same value.

For a stronger check, ask the sender for the hash another way, or ask for the original export.

No `uv`? Download [chat_export_mcp.py](chat_export_mcp.py) (one file, Python 3.8+, no packages) and run `python3 chat_export_mcp.py --verify ...`. In an MCP client, call the `verify_transcript` tool.

## What a match does not show
- who really wrote the messages
- that the export itself is genuine
- that a court will accept it

## Make one yourself
```bash
uvx --from git+https://github.com/martincrescenzo-dotcom/chat-export-mcp chat-export-mcp --export-md chat.txt
```
Add `--no-footer` to leave the footer out. The transcript holds the full chat text, so check it for secrets before you share it.

For a numbered PDF with a cover sheet, use [ChatExhibit](https://martincrescenzo-dotcom.github.io/chatexhibit/) (free chat PDF; EUR 9 one-time for the Exhibit edition). Its PDF hashes are checked on [verify.html](https://martincrescenzo-dotcom.github.io/chatexhibit/verify.html), not with this tool.
