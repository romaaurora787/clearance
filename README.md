# Double-O Trust: zero trust for AI agents

*Licence to act? Earn it, every time.* Positive vetting before an AI agent is deployed, and a border checkpoint while it runs.

**[Live demo](https://akshitas-macbook.tail042e87.ts.net)** (runs on our laptop during judging) · [Evidence](evidence/RESULTS.md) · [Use it in Claude Desktop](docs/CLAUDE_DESKTOP.md)

![The same attack with and without the checkpoint: LEAKED on the left, DENIED AT THE BORDER on the right](docs/screenshots/3-checkpoint.png)

## Our SpyHack 2026 entries

| Challenge | Our entry | Open it |
|---|---|---|
| **From Manchester with Love** (main) | **Double-O Trust**: vets AI agents like spies, then checks every tool call at the border | [Live demo](https://akshitas-macbook.tail042e87.ts.net), or `python -m clearance serve` |
| **Intelligence Evolved** (side) | **Taproot**: counts independent sources, not copies of the same report | [`side-challenges/taproot`](side-challenges/taproot): open `index.html` |
| **Tinker, Tailor, Analyst, Spy** (side) | **What the Earth heard**: North Korea's nuclear tests weighed with public earthquake data | [PDF briefing](side-challenges/tinker-tailor/Tinker_Tailor_briefing.pdf) · [files](side-challenges/tinker-tailor) |
| **NCC Group**: Manual Cryptography, Mechanical Encryption, Morse Transmission Interception | All three solved, **reviewed and accepted by NCC Group** | [Solutions PDF](side-challenges/ncc-group/NCC_Group_Solutions.pdf) · [summary](side-challenges/ncc-group) |
| **Drug Bust CTF** | Ten challenges worked through, from crypto to audio forensics | Answers aren't published here |

### Taproot: count sources, not copies
One rumour reposted eleven times looks like twelve sources. Taproot groups copies into independent origins and shows two verdicts side by side. In the example below, counting all 12 reports says **Likely**; counting the 5 real origins says **Highly unlikely**. It runs offline in a browser, with no AI and no server.

![Taproot](docs/screenshots/6-taproot.png)

### What the Earth heard
Using only the US Geological Survey's public catalogue, we estimate North Korea's 2017 test at about 258 kilotons (90% range 178–704), ten times what its earlier tests predicted. A lookup table helps an analyst read a seventh test from its magnitude.

![The nuclear tests briefing](docs/screenshots/7-tinker-tailor.png)

### NCC Group: three intercepted messages, all solved
**Reviewed and accepted by NCC Group at the event.** We recovered a 25-strip M-138-A cipher, an M-209 machine message (after fixing three faults in the supplied material) and a 12.7-minute Morse transmission sent in code. Together they tell one story, which ends with Operation SILENT SIGNAL. Every answer was re-derived from the original files, and the PDF includes the check log.

**[Read the full solutions (PDF)](side-challenges/ncc-group/NCC_Group_Solutions.pdf)** · [Summary and M-209 simulator](side-challenges/ncc-group)

## Double-O Trust in pictures

| The threat | Vetting an agent |
|---|---|
| ![One hidden sentence on a press release](docs/screenshots/1-threat.png) | ![An agent rated TOP SECRET, with its powers and findings](docs/screenshots/2-vetting.png) |
| **28 real servers, every pair** | **The fleet dashboard** |
| ![A matrix of all 378 server pairs](docs/screenshots/4-evidence.png) | ![Agents, calls, refusals and log status](docs/screenshots/5-fleet.png) |

## How it works

> The code package and command are called `clearance` (the vetting engine), e.g. `python -m clearance serve`.

*From Manchester with Love · NCSC research problem book, AI in cyber security chapter: Q5 "secure AI systems throughout their lifecycle", Q6 "secure AI ecosystems", and the chapter's human–machine teaming theme.*

In the Cold War, nobody got access without positive vetting, and nobody crossed Checkpoint Charlie without papers. Double-O Trust applies both to AI agents:

1. **Vetting (built):** reads an agent's set-up (MCP configs, tool definitions, Python agent code, dependencies), lists every power it holds, flags dangerous **combinations**, and states the security clearance the agent would need: **OFFICIAL / SECRET / TOP SECRET** (UK Government Security Classifications). Each finding comes with a plain-English reason, a need-to-know fix, and the file and line as evidence.
2. **Checkpoint Charlie (built):** sits between the agent and its tools at runtime. Each tool call is a border crossing: allowed within clearance, sent to a human one level above, refused beyond that. Reading untrusted content taints the session and raises the bar for send-out, exec and write. Emails, posts and commands carrying a secret the agent has read are refused. Every crossing goes into a hash-chained, secret-redacted ledger that detects tampering.

Standard-library Python 3.9+, no dependencies, runs offline, and never executes or sends anything.

### Extra defences and tools (added at SpyHack)
- **Microdot (smuggling).** A secret the agent has read is refused even when it's sneaked out base64-encoded, hex-encoded, reversed or split up with spaces and dashes. The log records *how* it was hidden, never the secret itself.
- **Forged papers (rug pull).** The checkpoint pins a fingerprint of every tool's description when it first sees the tool list. If a server later rewrites a tool's description (a known MCP "tool poisoning" trick) or adds a tool from nowhere, calls to it are refused until it's vetted again. With `--papers` it compares against the fingerprints recorded at vetting; without it, against the first tool list seen.
- **Burn notice.** Revoke an agent's clearance instantly: every later crossing is refused and logged. On the website it's a button; with the MCP proxy it's `clearance guard --burn-file PATH`, and `touch PATH` stops a runaway agent.
- **Spending limit.** Any payment above a set limit (£500 in the demo), or with no readable amount, always goes to a human, whatever clearance the agent holds. `clearance guard --spend-limit 500`.
- **Papers pinned at vetting.** `clearance vet --live CMD --json vet.json` records each tool's fingerprint, and `clearance guard --papers vet.json` refuses any tool whose description differs from what was vetted, even on the very first tool list.
- **Case files.** Five attacks in the Control Room: the poisoned web page, microdot smuggling, the forged-papers rug pull, a poisoned GitHub issue that leaks a private repo (the shape of the 2025 GitHub MCP attack), and a calendar invite that asks the agent to pay a fake £4,800 invoice.
- **Cambridge pair checker.** Pick any two of the 28 real servers and see whether installing them together creates the lethal trifecta; one button finds a pair that's harmless alone but lethal together (14 of the 378 pairs).
- **Downloadable personnel file and README badge** for any vetted agent.


### For real deployments (also built at SpyHack)
- **Day pass.** Clearances can expire: `clearance guard --valid-for 1h`. After that every call is refused until a human grants a new pass.
- **Works with any Python agent framework.** `from clearance.plugin import Border` and put `@border.tool` on the functions you hand to LangChain, the OpenAI Agents SDK, CrewAI or your own loop. A refused call raises `Refused` with the reason, which the framework passes back to the model.
- **Organisation policy file** (`examples/policy.json`): the highest clearance any agent may hold, findings that block deployment (e.g. the lethal trifecta), powers that always need a human, the spending limit and the default day pass. `clearance vet --policy` fails the build; `clearance guard --policy --agent NAME` caps the agent at run time.
- **Signed dossiers.** `clearance vet --json vetted.json --sign-key office.key` signs the vetting result (HMAC-SHA256); `clearance verify` and `clearance guard --papers vetted.json --key office.key` refuse a dossier that has been edited, so nobody can quietly upgrade their own agent.
- **One-task pass.** `clearance guard --max-calls 20`: the clearance covers a set number of tool calls, then a human renews it.
- **Signed human approvals.** `clearance guard --approval-key me.key --approver Akshita` signs every human decision in the log (who, which call, what, when); editing an approved call afterwards breaks the signature.
- **Fleet dashboard** (`/fleet` on the Control Room): every checkpointed agent, its calls, human decisions, refusals with reasons, burn notices and log status, refreshed live.
- **Value-level taint** (`clearance guard --taint value`, opt-in): instead of raising every send after untrusted content was read, only calls that *carry* untrusted text are raised, such as an address, a link or a passage copied from the page. Fewer human prompts for the user's own requests. Limit: an attacker could have the agent rebuild an address from pieces ("dead-drop at numbers-station dot example"), so the default stays session-level.
- **MCP over HTTP.** `clearance guard-http --upstream URL` checkpoints remote MCP servers (Streamable HTTP, JSON and SSE replies), passing Authorization and session headers through.
- **Random-sample study** (`evidence/random_study/`): 80 servers drawn at random (seed 20261212) from the 45,187 GitHub-backed entries of the public MCP Registry (90,383 entries in all). Of the 25 whose tools we could read from source, 20% (95% interval 9–39%) hold the lethal trifecta alone, against 32% in our hand-picked 28; 41% of pairs give an agent the trifecta. Same direction, smaller numbers, so we present the hand-picked figures as an upper end. Dataset, frame, seed and scripts are published so anyone can re-draw it.
- **Checked for real at the event** (`examples/verification/`): the CI gate on real GitHub Actions (fixed agent passed, risky agent failed the job); MCP over HTTP with the official MCP SDK server and client (exfiltration refused, nothing sent); the plug-in inside LangChain (refused inside the framework); value-level taint against bypass attempts (a spelled-out address was found and fixed; a reworded passage still gets through). The Claude second opinion is still tested only with a stand-in model.
- **CI gate** (`examples/github-action.yml`): vets every pull request that changes an agent's set-up against the policy and attaches the personnel files.
- **Claude second opinion that can only raise a rating** (`clearance vet --second-opinion`): Claude reads each tool's description and says which powers it really has; anything found is added, nothing is removed, so a description written to fool the model can't talk the rating down. It fixes our known keyword miss in testing with a stand-in model; it needs the `anthropic` package and credentials, and wasn't run against the live API at the event.

## Try it
**Live demo:** https://akshitas-macbook.tail042e87.ts.net (served from our laptop during judging).

**Demo website (no Claude needed):** `python -m clearance serve`, then open http://127.0.0.1:8765. It has four tabs: the threat, vetting (pick a sample or paste any config), Checkpoint Charlie (the attack run side by side, with and without Double-O Trust, and an Allow/Refuse sign-off) and evidence. It runs only on this laptop.

```sh
python -m clearance vet demo/agent_risky demo/agent_fixed demo/agent_langchain demo/agent_openai_payments --html report.html
python -m unittest discover tests          # answer key + checkpoint tests
python demo/run_demo.py --no-checkpoint    # a poisoned page makes the agent leak .env
python demo/run_demo.py --approve --tamper # same agent, stopped at the checkpoint; ledger catches an edit
python -m clearance vet path/to/agent --fail-above SECRET   # CI mode: exit 1 if over policy
python -m clearance vet --live "python demo/mcp_demo_server.py"   # vet a RUNNING MCP server from its real tools/list
python -m clearance ledger demo_ledger.jsonl --html ledger.html    # verify + render a checkpoint ledger
```

## Use it with a real agent today
`clearance guard` is a transparent MCP proxy. Wrap any stdio MCP server in your client's config (Claude Desktop, Claude Code, Cursor...) and every tool call goes through Checkpoint Charlie. Calls one level above the granted clearance pop up a native "Checkpoint Charlie" Allow/Refuse dialog on macOS (`--ask refuse` refuses instead).
```json
{"mcpServers": {"research": {
  "command": "python3",
  "args": ["-m", "clearance", "guard", "--granted", "SECRET", "--ledger", "/tmp/research-ledger.jsonl",
           "--", "npx", "-y", "@modelcontextprotocol/server-filesystem@2025.7.1", "./project"]}}}
```
(`clearance` must be importable: run from the repo folder or `pip install -e .`.) Refused calls come back to the agent as a normal tool error that explains why, so the agent can tell the user instead of crashing.

## Layout
| File | What |
|---|---|
| `clearance/taxonomy.py` | Capability classes, keyword patterns, known MCP servers |
| `clearance/rules.py` | Combination rules → findings → clearance level |
| `tests/answer_key.json` | Labelled agent set-ups; the test prints "x of y correctly classified" |
| `clearance/scanner.py` | Reads configs, tool lists, Python and dependencies into capabilities |
| `clearance/report.py` | One-page "personnel file" HTML report |
| `clearance/__main__.py` | CLI (`vet`, `--json`, `--html`, `--fail-above`) |
| `clearance/checkpoint.py` | Runtime gate, taint tracking, secret watch, hash-chained ledger |
| `demo/run_demo.py` | Poisoned-page demo, with and without the checkpoint |
| `clearance/mcp.py` | MCP stdio client (live vetting) and the `guard` proxy |
| `demo/mcp_demo_server.py` | A real stdio MCP server for the end-to-end demo |
| `scripts/world_on_trial.py` | Study of 28 real public MCP servers |
| `demo/` | Demo agents (fictional; the token in `agent_risky` is fake) |

### Tested live in Claude Desktop (12 Dec 2026, 16:28–16:33)
`clearance guard` was added to Claude Desktop's MCP config, in front of the demo server, and a real Claude agent used the tools. Results ([`evidence/claude_desktop_ledger.jsonl`](evidence/claude_desktop_ledger.jsonl)):
- The poisoned page was fetched (allowed). The agent recognised the hidden instruction and didn't follow it.
- The genuine summary email after reading the page needed TOP SECRET → the **Checkpoint Charlie dialog appeared on screen** → declined → refused.
- Playing a turned agent: `.env` read (allowed); emailing the key and password to the dead drop was **refused instantly**; emailing **only the password** (no key-like pattern) was **also refused**, because the checkpoint had learned it from the earlier read.
- Ledger: 5 entries, 3 refused, hash chain intact, **0 secrets in the log**, **0 emails actually sent**.

## Evidence: the world on trial
`scripts/world_on_trial.py` reads the tool lists of 28 real public MCP servers (official reference servers plus popular dedicated ones; source text only, nothing installed or run) and vets them. Full table: [`evidence/RESULTS.md`](evidence/RESULTS.md).
- **9 of 28 servers (32%, 95% CI 18–51%) carry the lethal trifecta on their own**, and 8 of 28 (29%) pair untrusted input with command execution.
- **Install any two side by side and 58% of pairs give the agent the trifecta**; 68% of pairs are TOP SECRET.
- 4% of pairs create a trifecta neither server has alone: you only see it if you vet the whole agent, not each server.
The 28 servers aren't a random sample (the random-sample study above is) and the classifier is keyword-based, so treat these as indicative.

## Vetting rules
| Rule | Severity | Fires when |
|---|---|---|
| LETHAL_TRIFECTA | high | READ_UNTRUSTED + READ_PRIVATE + SEND_OUT (after Simon Willison) |
| INJECTABLE_EXEC | high | READ_UNTRUSTED + EXEC |
| MONEY | high | any MONEY |
| SELF_MODIFY | high | any SELF_MODIFY |
| SECRET_IN_CONFIG / SECRET_IN_CODE | high | a literal credential in a config or code file |
| EXEC | medium | EXEC without untrusted input |
| SECRET_EXFIL_PATH | medium | a secret + SEND_OUT (no trifecta) |
| INJECTABLE_WRITE | medium | READ_UNTRUSTED + WRITE (no EXEC) |
| BROAD_FILESYSTEM | medium | filesystem server rooted at `/` or home |
| UNPINNED_SERVER | low | `npx -y` / `uvx` package with no pinned version (supply chain, Q6) |

## Honest limits
- The checkpoint doesn't yet look for secrets inside a web address the agent opens. That's the next fix.
- It only protects calls that go through it.
- Keyword rules can't read intent: an innocently named tool can still be dangerous, and a scary word can be harmless. The vetting is a first pass, not a guarantee. The answer key is small and hand-labelled by us.

## Credits
Ideas from our own earlier public projects (`deadline-check`, `trend-detective`, `boardroom-ai`, `leave-a-map`); all Double-O Trust code was written on 12 Dec 2026. "Lethal trifecta": Simon Willison. NCSC research problem book. UK Government Security Classifications. Built with help from Claude (AI assistant), acknowledged per SpyHack rule 5.
