<p align="center"><img src="assets/logo.svg" alt="elitesquad-agents" width="200"></p>

# elitesquad-agents

A Claude Code plugin that runs a team of agents on one development request. Small requests go to one agent. Large ones
become a Mission: several Squads work at the same time in separate git worktrees, get reviewed and tested, and come
back as small commits.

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

<p align="center"><img src="assets/flow.svg" alt="Whiteboard of the flow: Intake, Recon, your approval, Foundation, two Wings of Squads, Extract, Commits, Tag" width="100%"></p>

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
   once. Each Squad goes through Build, Review, Fix, Test, Fix and Verify in its own worktree.
6. **Extract.** The Extractor checks that every line of the map is ticked and plans the commits.
7. **Commits and tag.** The Conductor commits 3 to 5 files at a time, adds the CHANGELOG entry and gives you the deploy
   line. It never deploys.

## A worked example

Request: *"Add invoice cancellation with a reason field, and a report of cancelled invoices."*

| Step | What happens |
|---|---|
| Recon | The Pathfinder finds the invoice module, the existing status enum and the report screen. It writes `docs/adr/012-billing-cancellation/adr-012.md` (8 paragraphs) and a map with 46 lines in 7 stages. |
| Proposal | Mission with 2 Wings. Wing A, billing: Squad CANCEL (backend + frontend Operators). Wing B, reports: Squad REPORT (backend + frontend). 9 agents in total. |
| You approve | One click. |
| Foundation | The Sapper adds the `CancelledAt` and `CancelReason` columns, the migration, the `billing.invoices.cancel` permission and empty route files for both Squads. 4 commits. |
| Build | Two Operators per Squad work at the same time. The backend Operator writes the failing test first. |
| Review | Overwatch reviews each Squad through the correctness, tests, ui and adr lenses. A high-severity finding ("cancel route has no 403 test") gets two Red Cell skeptics; it survives and goes back to the Operator. |
| Test | The Breacher creates 500 invoices through the API and cancels some twice. The Infiltrator opens the app in Chrome and cancels one as a user. |
| Extract | Map at 46 of 46. The Extractor plans 11 commits. |
| Delivery | `feat(server): cancelamento de nota com motivo`, `test(server): 403 do cancelamento`, and 9 more. Tag, CHANGELOG, deploy line. |

The example is illustrative; the numbers show the shape of a Mission, not a benchmark.

## Who is on the team

| Class | Does | Edits code |
|---|---|---|
| Conductor | Your session. Triage, your approval, launches Wings, commits | main branch |
| Lieutenant | The Workflow script that runs one Wing | no |
| Ranger | Does a small request alone, fast, with automatic checks only | yes |
| Pathfinder | Maps the request against the code, writes ADR and map, proposes the size | ADR folder only |
| Sapper | Lays the shared foundation | yes |
| Operator | Builds one Squad's slice: backend (test first), frontend or infra | its own files |
| Overwatch | Reviews through one lens: correctness, tests, ui, security, adr | no |
| Red Cell | Tries to disprove a serious finding; two per finding | no |
| Breacher | Tests through the server: data, edges, failure paths | tests |
| Infiltrator | Uses the running app in Chrome like an end user, one at a time | no |
| Extractor | Checks the map is complete and plans the commits | no |

Each agent gets a callsign such as `Operator-Kestrel-07`.

## How big a Mission gets

- One agent (Ranger) or four and more (Mission). Never two or three.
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

## What is in the repository

```
.claude-plugin/   plugin.json, marketplace.json
skills/           elitesquad (Conductor playbook), elitesquad-architecture (the rules)
agents/           one file per class
workflows/        mission.js, the Lieutenant
scripts/          board.py, slots.py, janitor.py
hooks/            guard.py and hooks.json
assets/           logo and whiteboard
```

Mission state is kept in `~/.claude/elitesquad/`. Set `ELITESQUAD_HOME` to move it.

## Check that it works

```
python scripts/board.py selftest
python scripts/slots.py selftest
python scripts/janitor.py selftest
python hooks/guard.py selftest
```

Each prints `... selftest ok`.

## Status

Version 0.1.0. The scripts and the Guard pass their self-tests. A full Mission has not run end to end yet; the first
real run will tune the prompts.

## License

MIT. See [LICENSE](LICENSE).
