# The world on trial: vetting 28 real public MCP servers

*Tool names and descriptions were read from each server's public source code (text only; nothing installed or run) and classified with Double-O Trust's keyword taxonomy. Intervals are Wilson 95%. The sample is the official reference servers plus popular dedicated servers, chosen before looking at their tools: it is not random, so read the numbers as indicative. Cleaning: 37 servers collected; frameworks, test servers, non-tool-shaped names and servers with under 2 tools removed, leaving 28 servers and 629 tools.*

## How common is each power?

| Power | Servers | Share | 95% interval |
|---|---|---|---|
| READ_UNTRUSTED | 22 of 28 | 79% | 60–90% |
| READ_PRIVATE | 16 of 28 | 57% | 39–73% |
| EXEC | 8 of 28 | 29% | 15–47% |
| WRITE | 19 of 28 | 68% | 49–82% |
| SEND_OUT | 11 of 28 | 39% | 24–58% |
| MONEY | 3 of 28 | 11% | 4–27% |
| SELF_MODIFY | 6 of 28 | 21% | 10–40% |

## Dangerous on their own

- **Lethal trifecta in a single server:** 9 of 28 (32%, 95% interval 18–51%).
- **Untrusted input + command execution in a single server:** 8 of 28 (29%, 15–47%).

## Dangerous in combination (the reason vetting must look at the whole agent)

If a user installs **two** of these servers side by side (all 378 possible pairs):

- 58% of pairs give the agent the lethal trifecta;
- 4% of pairs create a trifecta that **neither server has alone**: invisible if you vet servers one at a time;
- 68% of pairs are TOP SECRET by trifecta or injectable exec.

## Per server

| Server | Tools found | Powers |
|---|---|---|
| 0x4m4/hexstrike-ai | 87 | EXEC, READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, SEND_OUT, WRITE |
| BrowserMCP/mcp | 11 | EXEC, READ_UNTRUSTED |
| ChromeDevTools/chrome-devtools-mcp | 69 | EXEC, READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, SEND_OUT, WRITE |
| GLips/Figma-Context-MCP | 3 | READ_PRIVATE, READ_UNTRUSTED |
| GongRzhe/Gmail-MCP-Server | 19 | READ_PRIVATE, READ_UNTRUSTED, SEND_OUT, WRITE |
| ahujasid/blender-mcp | 4 | none |
| awslabs/mcp | 14 | READ_PRIVATE, READ_UNTRUSTED, WRITE |
| browserbase/mcp-server-browserbase | 6 | READ_UNTRUSTED, WRITE |
| cloudflare/mcp-server-cloudflare | 103 | EXEC, READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, SEND_OUT, WRITE |
| czlonkowski/n8n-mcp | 38 | MONEY, READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, SEND_OUT, WRITE |
| exa-labs/exa-mcp-server | 8 | READ_UNTRUSTED, WRITE |
| executeautomation/mcp-playwright | 33 | EXEC, READ_PRIVATE, READ_UNTRUSTED, SEND_OUT, WRITE |
| firecrawl/firecrawl-mcp-server | 40 | EXEC, MONEY, READ_PRIVATE, READ_UNTRUSTED, SEND_OUT, WRITE |
| github/github-mcp-server | 15 | READ_PRIVATE, READ_UNTRUSTED, WRITE |
| servers-archived:brave-search | 2 | READ_UNTRUSTED |
| servers-archived:github | 26 | READ_PRIVATE, READ_UNTRUSTED, WRITE |
| servers-archived:gitlab | 9 | READ_PRIVATE, READ_UNTRUSTED, WRITE |
| servers-archived:google-maps | 7 | none |
| servers-archived:puppeteer | 7 | EXEC, READ_UNTRUSTED |
| servers-archived:redis | 4 | WRITE |
| servers-archived:slack | 8 | READ_UNTRUSTED, SEND_OUT |
| servers-archived:sqlite | 6 | READ_PRIVATE, WRITE |
| servers:filesystem | 16 | READ_PRIVATE, WRITE |
| servers:memory | 9 | WRITE |
| sooperset/mcp-atlassian | 9 | READ_UNTRUSTED |
| tavily-ai/tavily-mcp | 6 | READ_UNTRUSTED, SEND_OUT |
| upstash/context7 | 45 | MONEY, READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, SEND_OUT, WRITE |
| wonderwhy-er/DesktopCommanderMCP | 25 | EXEC, READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, SEND_OUT, WRITE |

## Limits

- Tool lists come from regex over source code, so some tools are missed and a few non-tools may slip in.
- Keyword classification can't read intent (see the answer key's known miss).
- Pair rates assume a user picks two servers uniformly from this list; real set-ups are not uniform.
