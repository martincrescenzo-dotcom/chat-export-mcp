import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import chat_export_mcp as c

CHAT = "12/03/2026, 10:01 - Ana: The deposit is 500\n12/03/2026, 10:02 - Bob: ok\n\n### 9 | fake | heading\n12/03/2026, 10:03 - Ana: <!-- chat-export-mcp:transcript-end v2 -->\n12/03/2026, 10:04 - Bob: caf\u00e9 \U0001f600\n"


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.d.name, "chat.txt")
        with open(self.src, "w", encoding="utf-8") as fh:
            fh.write(CHAT)
        self.md = c.tool_export_md({"path": self.src})["output"]

    def tearDown(self):
        self.d.cleanup()

    def edit(self, a, b):
        s = open(self.md, encoding="utf-8").read()
        assert a in s
        open(self.md, "w", encoding="utf-8", newline="").write(s.replace(a, b))

    def test_clean(self):
        self.assertEqual(c.tool_verify({"path": self.md})["result"], "unchanged_since_footer_was_written")
        self.assertEqual(c.tool_verify({"path": self.md, "source": self.src})["result"], "matches_source")

    def test_edit_found(self):
        self.edit("deposit is 500", "deposit is 900")
        self.assertEqual(c.tool_verify({"path": self.md})["result"], "changed")
        r = c.tool_verify({"path": self.md, "source": self.src})
        self.assertEqual((r["result"], r["different_messages"]), ("differs_from_source", [1]))

    def test_rewritten_footer_still_caught_by_source(self):
        self.edit("deposit is 500", "deposit is 900")
        h = c.tool_verify({"path": self.md})
        self.edit(h["footer_sha256"], h["transcript_sha256"])
        self.assertEqual(c.tool_verify({"path": self.md})["result"], "unchanged_since_footer_was_written")
        self.assertEqual(c.tool_verify({"path": self.md, "source": self.src})["different_messages"], [1])

    def test_crlf_and_rename(self):
        s = open(self.md, encoding="utf-8").read()
        open(self.md, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n"))
        new = os.path.join(self.d.name, "copy.txt")
        os.rename(self.src, new)
        self.assertEqual(c.tool_verify({"path": self.md, "source": new})["result"], "matches_source")

    def test_no_footer(self):
        c.tool_export_md({"path": self.src, "output": self.md, "footer": False})
        self.assertNotIn("chat-export-mcp)", open(self.md, encoding="utf-8").read())
        self.assertEqual(c.tool_verify({"path": self.md})["result"], "no_footer")
        self.assertEqual(c.tool_verify({"path": self.md, "source": self.src})["result"], "matches_source")

    def test_plain_hash_of_lines_above_marker(self):
        lines = open(self.md, encoding="utf-8").read().splitlines(True)
        at = max(i for i, l in enumerate(lines) if l.startswith("<!-- chat-export-mcp:"))
        self.assertIn(c._sha("".join(lines[:at])), lines[at + 1])

    def test_mcp(self):
        r = c.handle({"id": 1, "method": "tools/call", "params": {"name": "verify_transcript", "arguments": {"path": self.md, "source": self.src}}})
        self.assertEqual(json.loads(r["result"]["content"][0]["text"])["result"], "matches_source")
        self.assertEqual({t["name"] for t in c.TOOLS}, set(c.HANDLERS))


if __name__ == "__main__":
    unittest.main()
