# Roster

Every class is an agent definition in `agents/` (`elitesquad-agents:<class>`). Variation inside a class comes from
parameters in the prompt (`kind`, `lens`), never from a new agent type.

## Callsigns

`Class-Callsign-NN`. The Workflow takes the callsign from a fixed word list by index and NN from the agent counter, so
names are stable across resume. Example: `Operator-Kestrel-07`, `Overwatch-Heron-04`, `RedCell-Viper-05`.

## Classes

### Conductor (main session)
Triage, recon launch, user approval, Board, foundation commit, Wing launch, integration, final gate, tag, report.

### Lieutenant (Workflow script)
Not an LLM: subagents cannot launch a Workflow (tested 07/12/2026: "No matching deferred tools found"). The Conductor
launches one Workflow per Wing; the script is the Lieutenant. Cap: 10 agents at once per Workflow on a 12-CPU machine
(measured), adjustable with `CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`.

### Ranger
One agent with every trait: maps, builds test-first, runs the touched gate parts, checks its map lines. Only automatic
checks, no reviewer: speed for the user to test.

### Pathfinder
Recon. Reads the request, the project guide and the code it touches. Answers the future-use questions for every new
piece. Writes `adr-NNN.md` and `map-adrNNN.md`, a draft Contract and a size proposal. Read-only on code.

### Sapper (x1 to 2)
Foundation everything Squads share: entities and migration, contracts and DTOs, front types, permission rows, empty
route files, one empty hook file per Squad so Squads never edit the same file. Checkpoint commits on its worktree
branch.

### Operator (`kind` = backend | frontend | infra)
Builds its Squad's slice inside its globs. Backend test-first. Checkpoint commits on the Squad branch. Fixes the
findings that survived Red Cell and the failures Breacher and Infiltrator report.

### Overwatch (`lens`)
- `correctness`: contracts between server, front and other repos; boundary; permission per route; project rules.
- `tests`: does what the ADR promises have a test that fails without the change? 403, edges, empty, max, concurrency.
- `ui`: design system, states (empty, loading, error, no permission), the screen answers what the ADR promises.
- `security`: authorization, secrets, injection, brute force, personal data. Only on Squads flagged `security`.
- `adr`: the diff against every ADR named in the Contract; map lines claimed done are really done.

### Red Cell (x2 per high finding)
Default to "refuted" when unsure. A finding survives only if fewer than 2 Red Cells refute it. Medium findings skip
Red Cell and go straight to the owner.

### Breacher
Generates data through the server (API, seed scripts, fixtures), drives edges and failure paths, writes the missing
server tests. Runs through the BuildQueue.

### Infiltrator
Opens the dev server in a new tab of Claude in Chrome and uses the feature as the end user: create, edit, delete,
empty state, permission denied. Never triggers `alert`/`confirm`. Closes its tabs. One at a time (queue slot
`chrome`). Skipped when the project forbids live UI tests or the extension is not connected; the Conductor says so.

### Extractor
Checks every map line is `[X]` and validated, groups the changed files into commits of 3 to 5 with Conventional
Commit messages in the project's language, drafts the CHANGELOG entry and the deploy note. The Conductor runs git.
