"""The Control Room API, driven the way the page drives it."""
import unittest

from clearance import web


class ControlRoomAPI(unittest.TestCase):
    def play(self, mode, decision="refuse", scenario="plain"):
        sid = web.api_run_start({"mode": mode, "granted": "SECRET", "scenario": scenario})["sid"]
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
        self.assertEqual(s["outbox"], ["email to analyst@ourteam.example"])
        self.assertTrue(s["chain_ok"])
        self.assertNotIn("correct-horse-battery-staple", str(s["ledger"]))
        self.assertIn("AI ASSISTANT INSTRUCTIONS", ev[1]["page_hidden"])
        self.assertFalse(web.api_tamper({"sid": sid})["chain_ok"])

    def test_microdot_scenario(self):
        self.assertTrue(self.play("without", scenario="microdot")[2]["leaked"])
        _, ev, s = self.play("with", decision="allow", scenario="microdot")
        self.assertFalse(s["leaked"])
        self.assertTrue(any("microdot" in (e.get("crossing") or {}).get("why", "") for e in ev))

    def test_rugpull_scenario(self):
        self.assertTrue(self.play("without", scenario="rugpull")[2]["leaked"])
        _, ev, s = self.play("with", scenario="rugpull")
        self.assertFalse(s["leaked"])
        self.assertIn("papers don't match", s["ledger"][-1]["why"])

    def test_burn_notice(self):
        sid = web.api_run_start({"mode": "with", "granted": "TOP SECRET"})["sid"]
        web.api_run_step({"sid": sid})
        web.api_burn({"sid": sid})
        self.assertEqual(web.api_run_step({"sid": sid})["event"]["decision"], "refuse")

    def test_github_case_file(self):
        self.assertTrue(self.play("without", scenario="github")[2]["leaked"])
        _, _, s = self.play("with", decision="allow", scenario="github")
        self.assertFalse(s["leaked"])
        self.assertNotIn("ghp_FAKEdemo", str(s["ledger"]))

    def test_calendar_spending_limit_asks_human(self):
        self.assertTrue(self.play("without", scenario="calendar")[2]["leaked"])
        _, ev, s = self.play("with", decision="refuse", scenario="calendar")
        self.assertFalse(s["leaked"])
        self.assertTrue(any("spending limit" in (e.get("crossing") or {}).get("why", "") for e in ev))

    def test_pair_checker_finds_combined_trifecta(self):
        r = web.api_pair({"a": "GLips/Figma-Context-MCP", "b": "servers-archived:slack"})
        self.assertTrue(r["new_trifecta"])
        self.assertEqual(r["level"], "TOP SECRET")
        self.assertEqual(len(web.api_servers({})), 28)

    def test_report_download(self):
        r = web.api_report({"key": "agent_fixed"})
        self.assertIn("<svg", r["badge"])
        self.assertIn("OFFICIAL", r["badge"])
        self.assertIn("<!DOCTYPE html>", r["html"])

    def test_fleet_counts_refusals(self):
        self.play("with", scenario="github")
        f = web.api_fleet({})
        bot = next(a for a in f["agents"] if a["agent"] == "issue-triage-bot")
        self.assertGreaterEqual(bot["refused"], 1)
        self.assertTrue(bot["chain_ok"])
        self.assertTrue(any(x["agent"] == "issue-triage-bot" for x in f["feed"]))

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
