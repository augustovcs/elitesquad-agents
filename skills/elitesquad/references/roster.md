# Roster

Every class is an agent definition in `agents/` (`elitesquad-agents:<class>`). Variation inside a class comes from
parameters in the prompt (`kind`, `lens`), never from a new agent type.

## Callsigns

`Class-Callsign-NN`. The Workflow takes the callsign from a fixed word list by index and NN from the agent counter, so
names are stable across resume. Example: `Operator-Kestrel-07`, `Overwatch-Heron-04`, `RedCell-Viper-05`.

## Classes

### Conductor (main session)
Triage, recon launch, user approval, Board, foundation commit, Wing launch, integration, gate per Squad, map ticks,
map check, commit plan, Infiltrator launch, final gate, tag, report.

### Lieutenant (Workflow script)
Not an LLM: subagents cannot launch a Workflow (tested 07/12/2026: "No matching deferred tools found"). The Conductor
launches one Workflow per Wing; the script is the Lieutenant. Cap: 10 agents at once per Workflow on a 12-CPU machine
(measured), adjustable with `CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`.

### Ranger
One agent with every trait: maps, builds test-first, runs the touched gate parts, checks its map lines. Only automatic
checks, no reviewer: speed for the user to test. "Ranger + Overwatch" adds one review pass over its diff.

### Pathfinder
Recon. Reads the request, the project guide and the code it touches. Answers the future-use questions for every new
piece. Writes `adr-NNN.md` and `map-adrNNN.md`, one brief per class (20 to 40 lines), a draft Contract and a size proposal
with the cost line of `scripts/cost.py`. Read-only on code.

### Sapper (x1 to 2)
Foundation everything Squads share: entities and migration, contracts and DTOs, front types, permission rows, empty
route files, one empty hook file per Squad so Squads never edit the same file. No commits: the Conductor collects.

### Operator (`kind` = backend | frontend | infra | fix)
Builds its Squad's slice inside its globs. Backend test-first. No commits: the Conductor collects. One `kind=fix`
Operator per Squad fixes every finding that survived Red Cell plus the Breacher's failing tests.

### Overwatch (every lens its Squad needs, one pass)
`ui` only when the Squad has a frontend Operator, `security` only on Squads flagged `security`.
- `correctness`: contracts between server, front and other repos; boundary; permission per route; project rules.
- `tests`: does what the ADR promises have a test that fails without the change? 403, edges, empty, max, concurrency.
- `ui`: design system, states (empty, loading, error, no permission), the screen answers what the ADR promises.
- `security`: authorization, secrets, injection, brute force, personal data. Only on Squads flagged `security`.
- `adr`: the diff against every ADR named in the Contract; map lines claimed done are really done.

### Red Cell (x1 per Squad, smaller model)
Judges every high finding of its Squad in one pass, one verdict per index. Default to "refuted" when unsure; a
refuted finding falls. Medium findings and Breacher findings (they come with a failing test) skip Red Cell.

### Breacher
Generates data through the server (API, seed scripts, fixtures), drives edges and failure paths, writes the missing
server tests. Runs beside Overwatch, only on Squads with a backend Operator, through the BuildQueue.

### Infiltrator
Runs once per Mission, after the Conductor integrates every Squad. Opens the dev server in a new tab of Claude in Chrome and uses the feature as the end user: create, edit, delete,
empty state, permission denied. Never triggers `alert`/`confirm`. Closes its tabs. One at a time (queue slot
`chrome`). Skipped when the project forbids live UI tests or the extension is not connected; the Conductor says so.

