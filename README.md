<p align="center"><img src="assets/logo.svg" alt="elitesquad-agents" width="200"></p>

# elitesquad-agents

A Claude Code plugin that runs a team of agents on one development request. Small requests go to one agent. Large ones
become a Mission: several Squads work at the same time in separate git worktrees, get reviewed and tested, and come
back as small commits.

Version 0.2 spawns 3 to 4 times fewer agents than 0.1 and cuts the start-token bill of a Mission by 77 to 91%
(counted from the workflow, not yet benchmarked on a real run). See [Token economy](#token-economy).

## Install it (2 minutes)

1. In Claude Code, add the marketplace:
   ```
   /plugin marketplace add augustovcs/elitesquad-agents
   ```
2. Install the plugin:
   ```
   /plugin install elitesquad-agents@elitesquad
   ```
3. Ask for something, for example: `Use elitesquad to add invoice cancellation with a reason field.`

You need git and Python 3.12 or newer. Claude in Chrome is optional; without it the live UI test is skipped.

## The flow on one board

<p align="center"><img src="assets/flow.svg" alt="Whiteboard of the flow: Intake, Recon, your approval, Foundation, two Wings of Squads, Integration, Commits, Tag" width="100%"></p>

Your main session is the **Conductor**. It is the only one that talks to you and the only one that writes to your main
branch.

1. **Intake.** The Conductor reads your request. A typo or a three-line fix goes straight to a Ranger.
2. **Recon.** A Pathfinder reads the code the request touches and writes an ADR folder: a plan (`adr-NNN.md`) and a
   checklist (`map-adrNNN.md`). It also proposes how many agents to use.
3. **You approve.** You get one question with the proposal. After you answer, the Mission runs to the end without
   asking again. It stops only for something it cannot undo: a deploy, a release, deleting data.
4. **Foundation.** A Sapper writes everything the Squads will share: schema, contracts, types, permission rows. The
   Conductor commits it, so no two Squads ever edit the same file.
5. **Wings and Squads.** Each Wing is one Workflow that covers one area of the request and runs up to 10 agents at
   once. Each Squad goes through Build, Review (one Overwatch and the Breacher together, one Red Cell for the high
   findings) and one Fix in its own worktree.
6. **Integration.** The Conductor merges each Squad, runs the gate, ticks the map and plans the commits, without
   agents. One Infiltrator then tests the integrated app in Chrome.
7. **Commits and tag.** The Conductor commits 3 to 5 files at a time, adds the CHANGELOG entry and gives you the deploy
   line. It never deploys.

## A worked example

Request: *"Add invoice cancellation with a reason field, and a report of cancelled invoices."*

| Step | What happens |
|---|---|
| Recon | The Pathfinder finds the invoice module, the existing status enum and the report screen. It writes `docs/adr/012-billing-cancellation/adr-012.md` (8 paragraphs) and a map with 46 lines in 7 stages. |
| Proposal | Mission with 2 Wings. Wing A, billing: Squad CANCEL (backend + frontend Operators). Wing B, reports: Squad REPORT (backend + frontend). 15 agents; `cost.py` puts the start cost at about 0.6M tokens. |
| You approve | One click. |
| Foundation | The Sapper adds the `CancelledAt` and `CancelReason` columns, the migration, the `billing.invoices.cancel` permission and empty route files for both Squads. 4 commits. |
| Build | Two Operators per Squad work at the same time. The backend Operator writes the failing test first. |
| Review | One Overwatch per Squad reviews through the correctness, tests, ui and adr lenses while the Breacher creates 500 invoices through the API and cancels some twice. A high-severity finding ("cancel route has no 403 test") goes to one Red Cell; it survives and goes to the fix Operator with the Breacher's failing tests. |
| Integration | The Conductor merges both Squads, the gate prints `ok`, map at 46 of 46, 11 commits planned. The Infiltrator opens the integrated app in Chrome and cancels one invoice as a user. |
| Delivery | `feat(server): cancelamento de nota com motivo`, `test(server): 403 do cancelamento`, and 9 more. Tag, CHANGELOG, deploy line. |

The example is illustrative; the numbers show the shape of a Mission, not a benchmark.

## Who is on the team

| Class | Does | Edits code |
|---|---|---|
| Conductor | Your session. Triage, your approval, launches Wings, commits | main branch |
| Lieutenant | The Workflow script that runs one Wing | no |
| Ranger | Does a small request alone, fast, with automatic checks only | yes |
| Pathfinder | Maps the request against the code, writes ADR, map and one brief per class, proposes size and cost | ADR folder only |
| Sapper | Lays the shared foundation | yes |
| Operator | Builds one Squad's slice: backend (test first), frontend or infra; one `fix` Operator per Squad | its own files |
| Overwatch | Reviews one Squad through every lens it needs, in one pass | no |
| Red Cell | Tries to disprove the serious findings of one Squad, in one pass | no |
| Breacher | Tests through the server: data, edges, failure paths | tests |
| Infiltrator | Uses the integrated app in Chrome like an end user, once per Mission | no |

Each agent gets a callsign such as `Operator-Kestrel-07`.

## How big a Mission gets

- One agent (Ranger), two (Ranger + Overwatch) or a Mission when the work splits into Squads.
- A Squad is one vertical slice of one feature, with its own files and 1 to 3 Operators.
- A Wing holds 3 to 5 Squads. A Mission has at most two Wings; more work becomes a second Mission.
- Several Missions can run at once. They share one Board of file reservations. When two Missions want the same file,
  the first keeps it and the second moves that task to the end of its list.

## The rules every project follows

The `elitesquad-architecture` skill is mandatory for all code the squad writes:

- a modular monolith, where each module is a folder and `Contracts/` is its only door;
- code that links two modules lives in an integration folder outside both;
- a boundary test that counts cross-module imports and stays at zero;
- every endpoint declares its permission, with a 403 test;
- a plain stack: no repository layer, no architecture libraries;
- a reuse catalog searched before anything new is written;
- server code written test first;
- colors through design tokens, one corner radius, shared components, no native browser dialogs;
- database rules picked by provider (SQLite or PostgreSQL);
- an ADR folder with a checklist map for every change that is not trivial;
- commits of 3 to 5 files, Conventional Commits, no AI attribution.

## Safety rails

| Rail | What it does |
|---|---|
| Guard hook | While a Mission is open, blocks a subagent that edits outside its Squad's files or touches the main checkout. Reviewers cannot edit at all. Your own session is never blocked. |
| BuildQueue | At most 2 builds or test runs at once on the machine. |
| Chrome slot | One Infiltrator at a time, because they share one browser and one login. |
| Janitor | Removes worktrees after delivery and unlinks shared folders without touching their contents. |

## Limits we measured

On a 12-core, 16 GB Windows machine:

| Measure | Result |
|---|---|
| Agents running at once in one Workflow | 10. Twenty agents ran in two batches of 10. |
| Tokens for one agent to start, before any work | about 43k |
| Can a subagent launch its own Workflow | No, so each Wing is launched by the Conductor |
| Memory for one .NET build | 1 to 2 GB, which is why the BuildQueue has 2 slots |

## Token economy

Multi-agent work is expensive because every agent pays a start cost before it does anything: about 43k tokens on a
machine with many plugins. Version 0.2 is built around that bill. It spawns **3 to 4 times fewer agents** than 0.1
for the same Mission, and each agent starts lighter.

| Mission | Agents, 0.1 → 0.2 | Start tokens, 0.1 → 0.2 | Saved |
|---|---|---|---|
| The worked example above (2 Wings, 1 Squad each) | 49 → 15 | 2.11M → 0.46M | **78%** |
| A full Wing (4 Squads, backend + frontend) | 89 → 29 | 3.83M → 0.89M | **77%** |
| A small feature (was a 4+ agent Mission, now Ranger + Overwatch) | 26 → 3 | 1.12M → 0.10M | **91%** |

How the agents were counted: both versions of `workflows/mission.js` ran against a fake `agent()` that counts every
call, with the same number of defects in both flows. The token columns multiply those counts by the measured 43k
start cost, minus the per-class savings below. Some of those savings are estimates (tool schemas, unused plugin
lists), so read the totals as a forecast until the first real Mission measures them.

### Fewer agents

- One Overwatch per Squad reviews every lens in one pass. Version 0.1 ran one per lens.
- One Red Cell per Squad judges every high finding at once. Version 0.1 ran two per finding.
- One fix Operator per Squad takes the review and test findings together, in one round.
- No agent does what a script or the Conductor can do: the gate, the map check and the commit plan. The Verify agent
  and the Extractor are gone.
- The Breacher runs only on Squads with a backend. The cross-squad review runs only when a Wing has two or more
  Squads. One Infiltrator per Mission tests the integrated app.
- A feature that needs one builder and a second look is "Ranger + Overwatch", two agents, not a Mission.

### Lighter agents

- Each class reads a 20 to 40 line brief that the Pathfinder writes, not the whole architecture standard.
- Reviewers, Red Cell and Infiltrator start without CLAUDE.md (`omitClaudeMd`) and with only the tools they use. Red
  Cell runs on a smaller model.
- Prompts put the fixed text first and the variable text last, so agents of one class share a cached prefix.
- The Conductor proposes an `enabledPlugins` list for the target repository, with only what the Mission needs. Plugin
  skill and agent lists are a large part of every start cost.

### Less reading, less output

- `slots.py run` prints `ok` or only the failing lines; the full build log stays on disk.
- Schemas cap every answer: 8 findings, short strings, 5 followups, duplicates removed.
- Reviewers read the diff and the files it touches, never the whole repository.
- `scripts/cost.py <contract.json>` prints the agent count and the start cost, and both go in the approval question.

## What is in the repository

```
.claude-plugin/   plugin.json, marketplace.json
skills/           elitesquad (Conductor playbook), elitesquad-architecture (the rules)
agents/           one file per class
workflows/        mission.js, the Lieutenant
scripts/          board.py, slots.py, janitor.py, cost.py
hooks/            guard.py and hooks.json
assets/           logo and whiteboard
```

Mission state is kept in `~/.claude/elitesquad/`. Set `ELITESQUAD_HOME` to move it.

## Check that it works

```
python scripts/board.py selftest
python scripts/slots.py selftest
python scripts/janitor.py selftest
python scripts/cost.py selftest
python hooks/guard.py selftest
```

Each prints `... selftest ok`.

## Status

Version 0.2.0. The scripts and the Guard pass their self-tests. A full Mission has not run end to end yet; the first
real run will tune the prompts.

## License

MIT. See [LICENSE](LICENSE).
