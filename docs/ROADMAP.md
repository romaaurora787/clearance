# Double-O Trust: features to make it better

Effort is for one of us with Claude. "Today" means it can fit before the 17:45 freeze.

## A. Today: high wow, low risk (engine + API; UI hooks for Kanishk)

| # | Feature | Spy name | Why judges care | Effort |
|---|---|---|---|---|
| 1 ✅ | **Forged-papers detection (tool rug-pull).** The checkpoint pins a fingerprint of every tool's description when it first sees the tool list. If a server later changes a tool's wording or adds a tool, the checkpoint refuses it until re-vetted. | *Papers don't match* | A known real attack on MCP ("tool poisoning" or "rug pull"), and nobody else in the room handles it | 25 min |
| 2 ✅ | **Smuggling detection.** Secret watch also catches secrets sent base64-encoded, hex, URL-encoded, reversed, split across lines or hidden in a URL query. | *Microdot* | Kills the obvious "can't you just encode it?" judge question; live demo of the agent trying to sneak it out | 20 min |
| 3 ✅ | **Pair checker on the site.** Pick any two of the 28 real servers and see whether installing them together creates the lethal trifecta. | *Cambridge pair* | Makes our strongest statistic (58% of pairs) interactive and personal | 20 min (API) + Kanishk's UI |
| 4 ✅ | **Attack gallery.** More scenarios in the checkpoint tab: a poisoned GitHub issue (the 2025 GitHub MCP attack), a malicious calendar invite (poisoned tool description: done as the rug-pull scenario). | *Case files* | Shows it generalises beyond one demo | 30 min |
| 5 ✅ | **Burn notice.** One click revokes an agent's clearance mid-session; every later call is refused and logged. | *Burn notice* | Incident response story: "how do I stop it right now?" | 10 min |

## B. Next (after the event): makes it a real product

| # | Feature | Why |
|---|---|---|
| 6 ✅ | **Intent check by a small LLM**, keyword rules as fallback. Fixes our known miss (an innocent-sounding tool that sends data out). | Accuracy |
| 7 ✅ | **Clearance that expires**: grants valid for one task or one hour, like a day pass at the border. | Least privilege over time |
| 8 ✅ | **Organisation policy file**: who may grant what, per team; signed approvals. | Enterprise use |
| 9 ✅ | **Value-level taint tracking**: follow each piece of untrusted text, not the whole session. Fewer human prompts. | Usability |
| 10 ✅ | **CI gate**: GitHub Action running `clearance vet --fail-above SECRET` on every pull request that changes agent config. | Shift left |
| 11 ✅ | **Signed, shareable dossier**: PDF or README badge showing an agent's clearance, signed so it can't be faked. | Supply chain trust |
| 12 ✅ | **Fleet dashboard**: every agent in an organisation, its clearance, its recent crossings and refusals. | Visibility |
| 13 | **Bigger, random study**: sample MCP servers at random from a registry instead of picking popular ones; publish the dataset. | Evidence quality |
| 14 ✅ | **Plug-ins for other frameworks**: LangChain, OpenAI Agents SDK and others, not just MCP. | Reach |

## Already done
Random-sample study of the MCP Registry (17:35) · One-task pass, signed human approvals, fleet dashboard, value-level taint (opt-in), MCP over HTTP (17:12) · Day pass, framework plug-in, policy file, signed dossiers, CI gate, raise-only Claude second opinion (17:10; the second opinion is tested with a stand-in model only) · Spending limit, papers pinned at vetting, GitHub and calendar case files, pair checker, personnel-file and badge downloads (17:05) · Forged papers, microdot and burn notice (built 12 Dec, 16:55) · Vetting (configs, tool lists, Python code, live servers) · 7 powers and 11 rules · checkpoint with taint, human sign-off and secret watch · hash-chained ledger with tamper detection · MCP proxy tested live in Claude Desktop · 28-server study with confidence intervals · 13-case answer key (12/13) · Control Room website, live online.
