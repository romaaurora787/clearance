# Real-world checks (run 12 Dec 2026, 17:34–17:40)

| What | How | Result |
|---|---|---|
| **CI gate on real GitHub Actions** | Temporary workflow on this repo vetted `demo/agent_fixed` and `demo/agent_risky` against `examples/policy.json` | fixed agent **passed**; risky agent **failed the job** (exit 1) with 3 policy violations: needs TOP SECRET (max SECRET), plain-text token in config, lethal trifecta |
| **MCP over HTTP with the official SDK** (`mcp` 2.3.0) | `mcp_http_server.py` (real Streamable HTTP server, SSE replies) and `mcp_http_client.py` (real SDK client), first direct, then through `clearance guard-http` | direct: the secret was emailed to the attacker; through the checkpoint: `send_email` **refused**, nothing sent, server untouched |
| **Plug-in inside LangChain** (`langchain-core` 1.9.4) | `langchain_tools.py`: `@border.tool` functions wrapped with LangChain's `@tool` | LangChain sees the right argument schemas; the exfiltration call raised `Refused` inside LangChain; no email sent; 3 ledger entries |
| **Value-level taint, adversarial** | address copied exactly, upper-cased, split, spelled out ("at"/"dot") on the page; domain only; reworded passage | caught all except a **reworded passage** (paraphrase; documented limit). The spelled-out bypass was found here and fixed (test added) |
| **Claude second opinion** | needs `anthropic` + credentials | **not run**: no credentials on this machine; tested with a stand-in model only |

Run them yourself: `pip install mcp langchain-core`, then
`python mcp_http_server.py 9201 &`, `python -m clearance guard-http --upstream http://127.0.0.1:9201/mcp --port 9202 --granted SECRET &`,
`python mcp_http_client.py http://127.0.0.1:9202/mcp`, and `python langchain_tools.py`.
