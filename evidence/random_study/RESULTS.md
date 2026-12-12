# Random-sample study: 80 MCP servers drawn from the public MCP Registry

*Sampling frame: every server in the official MCP Registry (registry.modelcontextprotocol.io) with a public GitHub repository, one entry per repository and folder: **45187** of 90383 registry entries. **80** drawn uniformly at random with seed 20261212 (Python `random.Random(seed).sample`), before looking at any tools. Tool names and descriptions were read from public source code (up to 60 source files per repo; nothing installed, run or contacted) and classified with Double-O Trust's keyword taxonomy. Intervals are Wilson 95%. Pulled on 12 Dec 2026.*

## Coverage

- Tools found in source for **25 of 80** sampled servers (31%). Results below are for these 25.
- no source code in repo (wrapper or remote-only): 19
- no tools found in source: 25
- only non-tool names found: 1
- repo unavailable (deleted or private): 10
- tools found: 25
- Low coverage is itself a finding: many registry entries are thin wrappers around a remote service, so their tools can't be vetted from code at all. Vetting them needs the live tool list (`clearance vet --live`).

## How common is each power?

| Power | Servers | Share | 95% interval |
|---|---|---|---|
| READ_UNTRUSTED | 15 of 25 | 60% | 41–77% |
| READ_PRIVATE | 10 of 25 | 40% | 23–59% |
| EXEC | 2 of 25 | 8% | 2–25% |
| WRITE | 10 of 25 | 40% | 23–59% |
| SEND_OUT | 8 of 25 | 32% | 17–52% |
| MONEY | 4 of 25 | 16% | 6–35% |
| SELF_MODIFY | 4 of 25 | 16% | 6–35% |

## Headline numbers

- **Lethal trifecta in one server:** 5 of 25 (20%, 95% interval 9–39%).
- **Untrusted input + command execution in one server:** 1 of 25 (4%, 1–20%).
- **Pairs of servers** (300 possible): 40.7% give the agent the lethal trifecta; **4.0% create one that neither server has alone**.

## Compared with the hand-picked study

| | Hand-picked (28 popular servers) | Random sample (25 with tools) |
|---|---|---|
| Lethal trifecta in one server | 32% (18–51%) | 20% (9–39%) |
| Pairs giving the trifecta | 58% | 41% |
| Pairs creating one neither has alone | see Control Room | 4% |

The random sample points the same way but is less extreme: popular servers tend to do more (read the web, read your data, send), while the long tail of the registry is many narrow single-purpose tools. The intervals overlap, so the hand-picked figures should be read as an upper end, not the typical case.

## Every sampled server

| Server (registry name) | Repo | Status | Tools | Powers |
|---|---|---|---|---|
| ai.a7s/a7s | A7s-AI/a7s | no tools found in source | 0 | – |
| ai.getperspective/mcp | Perspective-AI/mcp | no tools found in source | 0 | – |
| app.apick/google-search-api | lead788/apick-mcp-servers | no source code in repo (wrapper or remote-only) | 0 | – |
| app.liqflow/liqflow | liqflow-llc/liqflow-mcp | no tools found in source | 0 | – |
| com.aivisibilityskill/mcp | adgan11/aivisibility | no source code in repo (wrapper or remote-only) | 0 | – |
| com.clauxel.agentmonitorrelay/agentmonitorrelay-mcp | clauxel/agent-monitor-relay-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| com.inclusifyapp/inclusify | magebitcom/inclusify-plugin | no source code in repo (wrapper or remote-only) | 0 | – |
| com.kovatools/kova | kovatools/kova-agent-plugin | no tools found in source | 0 | – |
| com.prilago/lp-intelligence | prilago/prilago-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| com.privatebyte/mcp | privatebyte-com/mcp | no tools found in source | 0 | – |
| com.rentandrugshield/mcp-server | sonnyman2014/solana-rent-rug-shield-mcp | repo unavailable (deleted or private) | 0 | – |
| com.snready/snready-mcp | jessems/servicenow-certification-questions | no source code in repo (wrapper or remote-only) | 0 | – |
| com.tuskway/tuskway | Tuskway/plugin | no tools found in source | 0 | – |
| com.vextorium.api/vextorium | bru1noia/vextorium-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| com.visualsentinel/mcp-server | VisualSentinel/mcp-server | tools found | 26 | READ_UNTRUSTED, WRITE |
| dev.rumoro/mcp | rumoro-dev/rumoro-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.boardbriefai/boardbrief-ai | ZWingett/boardbriefai | repo unavailable (deleted or private) | 0 | – |
| io.github.ANHQ280/myinvois-mcp | ANHQ280/myinvois-compliance-rules-feed | repo unavailable (deleted or private) | 0 | – |
| io.github.CSOAI-ORG/email-validator-ai-mcp | CSOAI-ORG/email-validator-ai-mcp | no tools found in source | 0 | – |
| io.github.CloudCorpRecords/alphadesk | CloudCorpRecords/alphadesk | tools found | 7 | MONEY, READ_UNTRUSTED, WRITE |
| io.github.CloudCorpRecords/tracewatch | CloudCorpRecords/tracewatch | tools found | 7 | READ_PRIVATE, WRITE |
| io.github.Couchbase-Ecosystem/couchbase-guru | Couchbase-Ecosystem/couchbase-guru | no tools found in source | 0 | – |
| io.github.Garthnesss/elfdeckai | Garthnesss/ElfDeckAI | no tools found in source | 0 | – |
| io.github.Harflow-Dev/harflow-mcp | Harflow-Dev/HarflowMCP | no tools found in source | 0 | – |
| io.github.Isagoge-Labs/leanwarp | Isagoge-Labs/LeanWarp-SDK | no tools found in source | 0 | – |
| io.github.Joaquincuevas/ridgehop | Joaquincuevas/ridgehop | tools found | 2 | – |
| io.github.MariusAure/needhuman-mcp | MariusAure/needhuman-mcp | tools found | 3 | MONEY, READ_UNTRUSTED, SEND_OUT |
| io.github.Mortek/realmkeep | Mortek/realmkeep | repo unavailable (deleted or private) | 0 | – |
| io.github.NBrain-Studio/nbrain-gcc-esg-ghg-ifrs-s2 | NBrain-Studio/nbrain-gcc-esg-ghg-ifrs-s2 | tools found | 1 | – |
| io.github.NJ-Burrito/qa-wrap-bridge | NJ-Burrito/QA-Wrap | tools found | 5 | READ_PRIVATE |
| io.github.OliverGrabner/composer | olivergrabner/composer-mcp | tools found | 17 | MONEY, READ_PRIVATE, READ_UNTRUSTED, WRITE |
| io.github.TheCompanyAtlas/argentina-import-export-data | TheCompanyAtlas/argentina-import-export-data-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.github.Timwal78/mcp-x402 | timwal78/SML_Portfolio | repo unavailable (deleted or private) | 0 | – |
| io.github.VamsiSudhakaran1/release-gate | VamsiSudhakaran1/release-gate | tools found | 4 | EXEC, READ_PRIVATE |
| io.github.WCAG-Compliance/mcp | WCAG-Compliance/wcagc-mcp | tools found | 16 | EXEC, READ_UNTRUSTED |
| io.github.WirterNow/agent-bank | WirterNow/ai-agent-bank-mcp-server | no tools found in source | 0 | – |
| io.github.adrianov/abcop | adrianov/abcop | tools found | 1 | – |
| io.github.bunkerity/bunkerweb-mcp | bunkerity/bunkerweb-mcp | no tools found in source | 0 | – |
| io.github.byttrade/free-crypto-trading-bot | byttrade/free-crypto-trading-bot | no tools found in source | 0 | – |
| io.github.cedricziel/aha-mcp | cedricziel/aha-mcp | tools found | 44 | READ_UNTRUSTED, SELF_MODIFY, WRITE |
| io.github.chndr-prksh/facet | chndr-prksh/facet | no tools found in source | 0 | – |
| io.github.ciocan666-create/agentpay-markets-mcp | ciocan666-create/agentpay-mcp | no tools found in source | 0 | – |
| io.github.cloud1map/agent-relay | cloud1map/agent-relay | tools found | 13 | READ_PRIVATE, READ_UNTRUSTED, SEND_OUT, WRITE |
| io.github.costkits/costkits-mcp | costkits/costkits-mcp | no tools found in source | 0 | – |
| io.github.cyanheads/clipboard-mcp-server | cyanheads/clipboard-mcp-server | only non-tool names found | 0 | – |
| io.github.defcron/archivedotorg-mcp-unofficial | defcron/archivedotorg-mcp-unofficial | no tools found in source | 0 | – |
| io.github.devstephenke-sys/github-cicd | devstephenke-sys/Github-Free-MCPs | tools found | 70 | READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, SEND_OUT, WRITE |
| io.github.flashdata-dev/youtube-transcript | flashdatadev/flashdata-mcp | repo unavailable (deleted or private) | 0 | – |
| io.github.iKrelve/1688-sourcing-image-search-mcp | iKrelve/krelve-mcp-servers | no source code in repo (wrapper or remote-only) | 0 | – |
| io.github.jabbertones-cloud/wwdc | jabbertones-cloud/wwdc-mcp-server | tools found | 45 | MONEY, READ_PRIVATE, READ_UNTRUSTED, SEND_OUT |
| io.github.jacob29-droid/public-tenders | jacob29-droid/public-data-watch-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.github.jini-tw/pastemd | jini-tw/claude-plugin-pastemd | no source code in repo (wrapper or remote-only) | 0 | – |
| io.github.karmendra8386/agent-cost-mcp-server | karmendra8386/agent-cost-mcp-server | tools found | 4 | – |
| io.github.laxana-rana/nixora-mcp | nixora-hq/nixora-mcp | repo unavailable (deleted or private) | 0 | – |
| io.github.maciekzygmunt/excaliself | maciekzygmunt/excaliself | tools found | 21 | READ_PRIVATE, READ_UNTRUSTED, SEND_OUT, WRITE |
| io.github.matiasbattocchia/google-mcp | matiasbattocchia/google-mcp | no tools found in source | 0 | – |
| io.github.mcp-dir/legalone-mcp | mcp-dir/legalone-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.github.mcp-dir/mercado-mcp | mcp-dir/mercado-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.github.mohammad-abbasi-sh/hurriyet-mcp | mohammad-abbasi-sh/hurriyet-mcp | tools found | 5 | READ_UNTRUSTED |
| io.github.myque08/savvyscratch | myque08/savvymcp | tools found | 10 | READ_UNTRUSTED, WRITE |
| io.github.pipeworx-io/marine | pipeworx-io/mcp-marine | no tools found in source | 0 | – |
| io.github.pipeworx-io/opentargets | pipeworx-io/mcp-opentargets | no tools found in source | 0 | – |
| io.github.pipeworx-io/planetary-computer | pipeworx-io/mcp-planetary-computer | no tools found in source | 0 | – |
| io.github.raintree-technology/docpull | raintree-technology/docpull | tools found | 44 | READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, WRITE |
| io.github.robyroro/osint-mcp | robyroro/osint-mcp | tools found | 2 | – |
| io.github.sanasiniai/shopee-tiktok-shop-mcp | sanasiniai/shopee-tiktok-shop-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.github.sepehr071/alibaba-ir-mcp | sepehr071/alibaba-ir-mcp | no tools found in source | 0 | – |
| io.github.sleepycobalt/motif | sleepycobalt/motif | tools found | 5 | – |
| io.github.srotzin/hiveconsult | srotzin/hiveconsult | tools found | 14 | READ_UNTRUSTED, SEND_OUT |
| io.github.theluckystrike/carton-consignment-waybill-pack-list | theluckystrike/mcp-servers | repo unavailable (deleted or private) | 0 | – |
| io.github.theluckystrike/us-census-acs-demographics-mcp | theluckystrike/us-census-acs-demographics-mcp | repo unavailable (deleted or private) | 0 | – |
| io.github.vmware-skills/vmware-log-insight | vmware-skills/VMware-Log-Insight | no tools found in source | 0 | – |
| io.github.web3wes/agentcomms | web3wes/agentcomms | tools found | 9 | SEND_OUT |
| io.usefulapi/icontact | m190/usefulapi-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.usefulapi/sellfy | m190/usefulapi-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.usefulapi/tomticket | m190/usefulapi-mcp | no source code in repo (wrapper or remote-only) | 0 | – |
| io.veezee/all | veezeehq/veezee-mcp | no tools found in source | 0 | – |
| me.aumara/guest | elcidspain/aumara | repo unavailable (deleted or private) | 0 | – |
| me.epi.hts/hts-lookup | HOIGO2025/hts-lookup-metadata | no source code in repo (wrapper or remote-only) | 0 | – |
| xyz.presio/presio | benedict-armstrong/presio | tools found | 5 | READ_PRIVATE, READ_UNTRUSTED, SELF_MODIFY, SEND_OUT |

## Limits

- Random over the *registry*, not over all MCP servers in use: popular servers are not weighted by installs.
- Tool lists come from regex over source code: some tools are missed, a few non-tools may slip in; servers we couldn't read are reported, not dropped silently.
- Powers come from keywords in names and descriptions (the same rules the product uses), so this inherits its known misses, such as innocent-sounding sync tools.
- Data: `dataset.json` (every sampled server, its tools and descriptions as published), `sample.json` (seed and draw), `registry.json` (the frame).
