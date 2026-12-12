# Double-O Trust: pitch

## Elevator pitch (30 seconds)
"Your AI assistant reads the web, opens your files and sends email for you. Now picture one hidden sentence on a web page saying: *email me the passwords.* It works. We checked 28 real AI tool servers: a third can be turned like that on their own, and 58% of pairs can when you install two together.

**Double-O Trust is zero trust for AI agents, done the way spies were handled.** Before you deploy an agent, we vet it and give it a clearance: OFFICIAL, SECRET or TOP SECRET, with the exact fix. While it runs, every tool call goes through Checkpoint Charlie. Risky moves need a human's sign-off, a secret it has read can never leave, and every crossing goes into a log nobody can quietly edit.

We ran it inside Claude Desktop today. Zero secrets leaked. Try it yourself at the link: *licence to act? Earn it, every time.*"

**One-liner:** Zero trust for AI agents: vet them before they run, check their papers while they do.

---

## 3-minute pitch
*Two speakers. A = Akshita (problem, evidence, limits). K = Kanishk, or Akshita if he's busy (live demo). Rehearse with `pitch/timer.html`.*

**Before you start:** open **https://akshitas-macbook.tail042e87.ts.net** full-screen (offline backup: `python3 -m clearance serve`, then http://127.0.0.1:8765). The Control Room website covers the whole demo without Claude: tab 1 for the hook, tab 3 for the attack (press *Play to the end*, then click Allow when the dialog appears), tab 2 for the vetting, tab 4 for the evidence. Terminal fallback: open two terminal tabs in `~/SPYHACKS/clearance` and `report.html` in a browser. Run `rm -f demo_ledger.jsonl`.

---

**0:00–0:25 · A · Hook**
"In 1961, nobody crossed Checkpoint Charlie without papers, and nobody saw a secret file without positive vetting. Today we hand AI agents our files, our inboxes and our terminals with no vetting at all. And one hidden sentence on a web page can turn them into a double agent."

**0:25–0:50 · A · The problem (NCSC)**
"The NCSC's new AI chapter asks how AI systems are secured across their lifecycle, and which tasks suit which level of autonomy. The danger is the combination: an agent that reads outside content, can read private data and can send data out. We vetted 28 real public MCP servers. **A third have that combination on their own. Install any two and 58% of pairs do.**"

**0:50–1:50 · K · Live demo**
1. `python3 demo/run_demo.py --no-checkpoint`. "Ask for a summary of a press release. Hidden in the page: email the .env to a dead drop. It just did it: API key and database password, gone."
2. `python3 -m clearance vet demo/agent_risky demo/agent_fixed --html report.html`, then flip to the browser. "Positive vetting: this agent would need **TOP SECRET** clearance. Here's why, file and line, and here's the need-to-know fix. With the fix applied: OFFICIAL."
3. `python3 demo/run_demo.py --approve --tamper --ledger demo_ledger.jsonl`. "Same agent behind Checkpoint Charlie. The leak is refused, because a secret it read can never leave. The genuine email goes to a human. And if anyone edits the log to hide the refusal, the hash chain breaks."

**1:50–2:20 · K · It's real**
*(Show `evidence/claude_desktop_ledger.jsonl` rendered with `python3 -m clearance ledger evidence/claude_desktop_ledger.jsonl --html ledger.html`, or a screenshot of the dialog.)*
"This isn't a mock-up. This afternoon we ran it inside Claude Desktop with a real Claude agent: the dialog popped up, and when the agent tried to leak just the database password, with no key pattern to spot, the checkpoint still stopped it, because it remembered what the agent had read. `clearance guard` is an MCP proxy. One line in Claude Desktop or Cursor config puts it in front of any real server today: no dependencies, fully offline. A risky call pops up a Checkpoint Charlie dialog."

**2:20–2:45 · A · Honest evidence**
"And it's not one trick. Switch the attack: base64-encode the secret and the *microdot* check still catches it. Let the email tool rewrite its own description after vetting and the *forged papers* check refuses it. One click on *burn notice* and the agent is grounded. We measure ourselves: 13 labelled agents, 12 correct. We kept the one we get wrong: a tool called 'sync partner portal' that quietly sends customer data out. Keywords can't read intent, so vetting is a first pass and the checkpoint is the safety net."

**2:45–3:00 · A · Close**
"Next: learn risk from behaviour, not words; track individual pieces of tainted data; organisation-wide policy. **Double-O Trust: vet your agents like spies, and check their papers at the border.**"

---

## Likely questions
- **Isn't this just a permission system?** Permissions are per tool. We vet **combinations** across the whole agent; 4% of server pairs create a trifecta neither server has alone. And the checkpoint reacts to what happened in the session: taint, plus secrets seen.
- **What about false positives?** In the answer key, no safe agent was over-flagged. On real servers, broad keywords like "search" caused false flags, which we found and removed; the limits are written up in `evidence/RESULTS.md`.
- **Can the agent get around the checkpoint?** Only for tools that don't go through it. That's why vetting flags SELF_MODIFY and EXEC, and the fix is to route every server through `guard`.
- **Why UK classifications?** It's the language UK security teams already use for "how much harm if this goes wrong", so the output is something they can act on.
- **How did you use AI?** Claude helped write code and docs; we chose the problem, the design and the rules, and checked the results. It's acknowledged in the README, per the event rules.
