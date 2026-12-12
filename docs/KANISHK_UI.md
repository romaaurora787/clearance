# Kanishk: UI brief for Double-O Trust (the Control Room site)

You own the **look and feel** of the demo site. Akshita and Claude own the engine and the API, so you can't get merge conflicts as long as you stay in your file.

## Setup (2 minutes)
```sh
git clone https://github.com/romaaurora787/clearance.git && cd clearance
python3 -m clearance serve --port 8765     # then open http://127.0.0.1:8765
```
- Python 3.9+, standard library only. Nothing to install.
- Refresh the browser to see changes; no build step.
- **The repo is private. Keep it that way, and don't post screenshots or links anywhere until Akshita says so.**

## Your file
- `clearance/static/index.html`: one file, vanilla HTML, CSS and JS.
- **No CDNs, web fonts or external scripts.** The server's Content-Security-Policy allows only same-origin files, so anything external won't load. Put assets in `clearance/static/`.
- Don't change `clearance/web.py`. If you need a new field from the API, ask in chat.

## Git
- Work on a branch: `git checkout -b ui`. Commit small and often, then `git push -u origin ui`.
- Tell Akshita when it's ready, and she'll merge it into `master`.
- Before pushing, run `python3 -m unittest discover tests` (should say OK).
- The live link (`https://akshitas-macbook.tail042e87.ts.net`) serves Akshita's laptop copy, so your changes go live once they're merged and she restarts the server.

## API you can use (all JSON)
| Call | Returns |
|---|---|
| `GET /api/samples` | `[{key, desc, text}]`: the 8 sample agents |
| `POST /api/vet {key}` or `{text}` | dossier: `agent, path, clearance, capabilities[{class,id,source,via}], findings[{rule,severity,why,fix,evidence}]` |
| `POST /api/run/start {mode:"with"\|"without", granted}` | `{sid}` |
| `POST /api/run/step {sid}` | `{event}`, or `{done, leaked, outbox, ledger, chain_ok}`. If `event.pending`, show the sign-off dialog and resend with `decision:"allow"\|"refuse"` |
| `GET /api/scenarios` | `[{key, desc}]`: plain, microdot, rugpull. Pass `scenario` to `/api/run/start` |
| `POST /api/run/burn {sid}` | revokes the agent; later steps are refused |
| `POST /api/run/tamper {sid}` | `{edited, chain_ok, chain_bad}` |
| `GET /api/evidence` | the 28-server study, pairs and answer key |

**Also new (17:05):** two more case files in the Attack picker (GitHub, calendar), a pair checker card on the Evidence tab (`GET /api/servers`, `POST /api/pair {a,b}`), and download buttons in the dossier (`POST /api/report`). Pull `master` again before you merge.

**New since you started:** an *Attack* picker (three scenarios), a red *Burn notice* button, and an `EMAIL SERVER` event bubble (`event.kind == "server"`, with `event.forged`) in the rug-pull scenario. Please style these too.

## The brief: what would make judges go "wow"
In priority order; stop wherever time runs out. Deadline is **17:45 for anything to be merged**, then nothing changes until judging.

1. **Brand it Double-O Trust.** A proper wordmark: "DOUBLE-0 TRUST" with the 0 as a red stamp or keyhole. Tagline: *Licence to act? Earn it, every time.*
2. **Make the attack tab cinematic** (tab 3, the centrepiece of the demo):
   - typewriter effect on the hidden instruction;
   - a red **"LEAKED"** stamp slamming onto the left lane, and a green **"DENIED AT THE BORDER"** stamp on the right;
   - a "classified document" look for the secrets file.
3. **Clearance stamps** in the dossier should look like rubber stamps (slight rotation, ink texture with CSS only).
4. **Projector check:** text readable from the back of a room at 1280×720, high contrast, nothing below 14px.
5. **Phone check:** judges will open the link on their phones. Tabs must not overflow at 375px wide.
6. **Respect `prefers-reduced-motion`** for every animation (there's already a rule; extend it).

Keep the paper / personnel-file palette, or propose a darker "night at the border" theme. Either works; just be consistent.
