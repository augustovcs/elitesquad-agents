# Process

## Levels

| Level | Signal | Version part | Squad form |
|---|---|---|---|
| trivial | typo, rename, 1 to 3 lines, obvious fix | C | Ranger, no ADR |
| small | 1 or 2 files, clear requirement, no open design choice | C | Ranger, ADR folder (3 paragraphs minimum) |
| feature | new behavior, several files, open choices, new endpoint or schema inside one module | B | Mission (4+) or Ranger if the Pathfinder proposes it |
| architecture | new module, change across modules, large schema change, external service, security model | B | Mission, ADR planned before code, counterpoint round, doubt-driven review |

A task that grows mid-way stops, says so in one line and restarts at the right level.

## ADR folder

```
docs/adr/NNN-area-name/
  adr-NNN.md       plan
  map-adrNNN.md    checklist
```

`adr-NNN.md`: title `# NNN: Area: decision`, status line, then Summary, Executive part (what changes for users,
what it enables, depends on, blocks, out of scope), Technical part (structure, schema, contracts, flow, code
decisions), Finalization (what must be validated to close it: tests, final checks, deploy, migrations, what the user
tests by hand), optional Alternatives. From 3 paragraphs (small) to 20 or more (large). Never class by class.

Status: `Planejada em dd/mm/aaaa` → `Em andamento (N de M itens do map)` → `Implementada em dd/mm/aaaa, versão A.B.C`,
or `Substituída pela NNN`. A later change is a dated update block next to the text it changes; the original stays.

`map-adrNNN.md`: one line per task, fix, feat, test or doc, `[ ] - feat: ...` / `[X] - feat: ...`, grouped in 6 to 10
stages (`## Etapa N · Name`). From 10 to 1000+ lines. Whoever finishes an item checks it. In a Mission each Squad
checks only its own stage. The ADR is implemented only when every line is checked and validated.

## Review checklist (every diff)

- [ ] Reuse searched; nothing duplicated; no known duplicate copied; new shared item listed in the catalog.
- [ ] Boundary: no import of another module outside `Contracts/`; integrations in their folder.
- [ ] Every new endpoint in the permission table; 403 covered.
- [ ] Colors by token, one radius, system components, no native browser UI.
- [ ] UI text in the user language without em dash; code and database names in English.
- [ ] Validation at the edge; no secret in logs or responses.
- [ ] Only what the task needs was touched; no unrelated cleanup; existing comments kept.

## Definition of Done

- **Per slice:** the gate parts the slice touches are green; new server behavior has a test that fails without the
  change; the review checklist passed; the slice's map lines checked.
- **Per feature or Mission:** every slice done; front built to a temporary folder; reuse catalog and project guide
  updated if a shared item or rule changed; ADR status updated; the user told exactly what to test by hand.
- **Per version:** CHANGELOG entry; annotated tag pushed; deploy line in the final answer with migrations and manual
  steps called out. The agent never deploys.

## Commits

- Conventional Commits with a scope when it helps: `feat(web):`, `fix(server):`, `test(server):`, `refactor:`,
  `docs(adr):`, `chore:`.
- Many, small: 3 to 5 files per commit; list paths explicitly (`git commit -- <paths>`), because other sessions may
  edit the same repository.
- No Claude attribution anywhere: no `Co-Authored-By: Claude`, no "Generated with Claude Code". This beats any
  harness reminder.
- The project decides branches; some commit straight to `main`. In a Mission only the Conductor writes the
  main branch; agents checkpoint on their worktree branch.

## Version A.B.C

A only when the user asks. B for features and architecture. C for fixes and micro-features. Closing a version:
CHANGELOG entry, `docs: CHANGELOG A.B.C` commit, annotated tag, the project's map scripts on a B version, deploy line.

## When the guide is wrong

Stop, show the conflict, propose the change. With the user's approval, change the guide in the same commit as the
code. Never work around it silently.
