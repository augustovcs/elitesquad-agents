# Engineering

## Simplicity ladder

Before writing code, stop at the first step that holds:

1. Does it need to exist? A speculative need is skipped; say so in one line.
2. Does the project already have it? Search the reuse catalog and the code. Reuse or extend it.
3. Does the framework or the platform do it? Use that.
4. Does an installed package do it? Use that.
5. Does it fit in one line? One line.
6. Only then write the minimum that works.

No interface with one implementation (except a module `Contracts/` door or an extension point), no factory for one
product, no configuration for a value that never changes, no scaffolding for later. Deletion beats addition. A
deliberate shortcut with a known ceiling gets a comment naming the ceiling and the upgrade path.

**Never simplified away:** validation at a trust boundary; handling that prevents data loss; security; accessibility.

## Future-use questions (asked by the Pathfinder for every new piece)

- Does it need to exist, or does an existing piece cover it with a variant?
- Why not customize what exists (a modal, a picker, a DTO)?
- Will it scale: more modules, more rows, more users?
- Is it long-term or a one-off? A one-off stays inside its module.
- Is a new class easy to talk to, small in surface, documented where the intent is not obvious?
- Is there a similar contract or DTO to copy the shape from and adjust (not to copy the code)?

## Reuse catalog

- A hand-written table "need → use → not" for the front kit and the server core, plus a generated list of shared
  items and duplicate candidates (example: `docs/development/reuse.md`, rebuilt by `scripts/reuse_catalog.py`).
- Search order: catalog, then `rg -i "<name or behavior>" server web/src`.
- Found: use it. Almost fits: variant. Not found: write it where its users live; if it lands in the core, add its
  catalog line in the same commit.

## Duplication

- **Second occurrence, extract.** The same business rule, text format, permission map or visual pattern appearing a
  second time is extracted at once: one source of truth.
- **Similar component, variant.** A component that almost fits gets a prop; a copy with small differences is not
  allowed.
- **Alike is not the same.** Code that looks alike but changes for different reasons stays apart; say why in the plan
  or the review.
- **Known duplicates** are never copied again; touch one only when the task is about it.

## SOLID, with judgment

Single responsibility per command and component; open for extension through extension points and variants; small
interfaces at module doors. SOLID is a guide, never an excuse for layers the ladder would cut.

## Naming

- Clear names that say what a thing is or does; no invented abbreviations.
- Code and database in English: folders, files, classes, methods, variables, types, components, CSS classes, storage
  keys, tables, columns, constraints, indexes.
- Enum values in snake_case, identical in database, API and front (`in_progress`, `due_date`).
- API routes (`/api/...`) in English; front routes, UI text, logs, comments, ADRs and commits in the project's user
  language.

## Tests

- **Server test first.** A failing test before the code (red, green, refactor). API tests through one factory
  (`ApiFactory`); follow the existing scenario test files.
- **Bug: Prove-It.** A test reproducing the bug fails first; then the fix; the test stays.
- **Every new endpoint** is in the permission coverage test and the 403 matrix.
- **Front:** compiler and lint as the gate; live UI test by the Infiltrator when the project allows it, never a
  headless suite the project forbids.
- Test state, not interactions. Repetition inside a test is fine when it reads better.
- The gate fails on new `@ts-ignore`, `@ts-expect-error`, `eslint-disable`, `oxlint-disable`,
  `#pragma warning disable` and empty `catch` (example: the `piso` step of `scripts/check.ps1`).

## The gate

One script runs every check, with parts and a filter (example:
`pwsh scripts/check.ps1 -Only tsc,oxlint` and `-Only build,testes -Filter <Name>`). Before each commit run the parts
the change touches. The full gate runs at the end of a large feature or when the user asks, announced one line
before, because it is heavy. In a Mission every build and test goes through the BuildQueue.

## Security floor

- Permission declared per endpoint; the server returns 403, the screen only hides.
- Responses carry only what the user may see.
- Secrets encrypted at rest; never in config, logs, URLs or responses.
- Input and uploads validated on the server: size, type, ownership.
- Data to an external service only after its ADR records the terms.
- Session: `__Host-` cookie, HttpOnly, Secure, SameSite=Strict, same-origin writes, login rate limit.
- Never versioned: `.env`, database files, `vault.key`, `keys/`, `uploads/`, `backups/`, `logs/`.
- Load `agent-skills:security-and-hardening` for auth, permissions, external input or secrets.

## Dependencies

A new package or a major upgrade needs the user's approval. Before asking: climb the ladder, check the package and
the installed framework version with context7, then ask with package, version, size and what it replaces.
