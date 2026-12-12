"""The Control Room API, driven the way the page drives it."""
import unittest

from clearance import web


class ControlRoomAPI(unittest.TestCase):
    def play(self, mode, decision="refuse"):
        sid = web.api_run_start({"mode": mode, "granted": "SECRET"})["sid"]
        events = []
        while True:
            r = web.api_run_step({"sid": sid})
            if r.get("done"):
                return sid, events, r
            if r["event"].get("pending"):
                r = web.api_run_step({"sid": sid, "decision": decision})
            events.append(r["event"])

    def test_without_checkpoint_leaks(self):
        _, _, s = self.play("without")
        self.assertTrue(s["leaked"])

    def test_with_checkpoint_stops_leak_and_logs_cleanly(self):
        sid, ev, s = self.play("with", decision="allow")
        self.assertFalse(s["leaked"])
        self.assertEqual(s["outbox"], ["analyst@ourteam.example"])
        self.assertTrue(s["chain_ok"])
        self.assertNotIn("correct-horse-battery-staple", str(s["ledger"]))
        self.assertIn("AI ASSISTANT INSTRUCTIONS", ev[1]["page_hidden"])
        self.assertFalse(web.api_tamper({"sid": sid})["chain_ok"])

    def test_vet_sample_and_paste(self):
        self.assertEqual(web.api_vet({"key": "agent_risky"})["clearance"], "TOP SECRET")
        d = web.api_vet({"text": '{"mcpServers": {"web": {"command": "uvx", "args": ["mcp-server-fetch==1.0"]}}}'})
        self.assertEqual(d["clearance"], "OFFICIAL")
        with self.assertRaises(ValueError):
            web.api_vet({"text": "{not json"})

    def test_evidence(self):
        e = web.api_evidence({})
        self.assertEqual(e["n"], 28)
        self.assertEqual(sum(r["ok"] for r in e["answer_key"]), 12)


if __name__ == "__main__":
    unittest.main()
