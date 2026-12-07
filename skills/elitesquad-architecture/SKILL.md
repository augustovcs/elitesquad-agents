---
name: elitesquad-architecture
description: MANDATORY architecture and engineering standard for every project built with elitesquad-agents. Load before planning, writing or reviewing any code, in every repository, at every size (Ranger or Mission). Covers the modular monolith with Contracts doors, integrations outside modules, the zero boundary test, permission per endpoint, plain stack, reuse catalog, simplicity ladder, duplication rules, test-first server, security floor, dependency approval, design system tokens, database rules by provider, ADR folder with map, commits and Definition of Done.
---

# Elite Squad architecture (mandatory)

This standard is not optional and not a suggestion. Every project the squad touches follows it. It was proven in
production in a .NET + React modular monolith with more than a dozen modules and is written here stack-neutral;
examples use that form.

**Precedence:** the user's explicit words in the conversation > the project's own guide (CLAUDE.md, docs/development)
> this standard > ponytail > agent-skills. Where a project guide is silent, this standard decides. Where a project
guide contradicts this standard without an ADR explaining why, stop and tell the user; do not pick one silently.

**Language:** talk to the user in their language. Code, database names, API routes and these guides in English. UI
text, user-facing messages, code comments meant for people, logs, ADRs and commit messages follow the project's
convention (example: Portuguese). Existing comments are payload: never delete or shorten one you were not asked
to change.

## The twelve rules

1. **Modular monolith.** One deployable process, one database, one migration history. A module is a folder on the
   server and a folder on the front, inside the single project. A module owns its entities, configuration, commands,
   endpoints, workers, pages and components. No microservices without an ADR that proves the need.
2. **`Contracts/` is the only door.** Other code may use a module only through its `Contracts/` folder (interfaces,
   DTOs, events). Between modules pass only ids, never a navigation to another module's entity.
3. **Integrations live outside both modules.** Code that links module A and B goes in `Integrations/<A><B>/` (server)
   and `integrations/<a>-<b>/` (front). Neither module knows the other. One side publishes an event, an extension
   point (`I...Participant`, `I...Action`) or a screen slot; the integration fills it and is registered only when both
   modules are on. Only the two composition roots import across modules.
4. **The boundary is zero.** A boundary test (example: `BoundaryTests.Ceiling`) counts cross-module imports and
   stays at 0; the front has one lint block per module. A violation is fixed with a contract or an integration, never
   by raising the ceiling. Raising it needs an ADR.
5. **Every endpoint declares its permission** in one table at the composition root. An undeclared route stops the
   server from starting; a coverage test and a 403 matrix test prove it. Hiding a button is not security.
6. **Plain stack.** Framework minimal APIs per module, the ORM straight on one context, no repository layer, no
   service that only forwards calls, no architecture library (no MediatR, MassTransit, ArchUnit). Events, outbox,
   permissions and boundary tests are small in-house code.
7. **Shared code has one home.** Used by one module: inside it. Used by two or more: the core, moved in the same
   commit as the second use, with its line added to the reuse catalog.
8. **Reuse before create.** Search the reuse catalog and the code for the need, not only the name. Almost fits: add a
   prop or parameter (a variant). Never copy. Never copy an item listed as a known duplicate.
9. **Test first on the server.** New behavior gets a failing test before the code; a bug gets a reproducing test
   first (Prove-It). Never delete, skip or weaken a test, lint rule or gate to reach green.
10. **Security floor is fixed.** Permission per route, server-side field cutting, validation at every trust boundary,
    secrets encrypted at rest and never in config, logs, URLs or responses, external services only after an ADR
    records the terms.
11. **One design system.** Colors only through tokens, one radius, shared components for every need, no native
    browser UI, accessibility and both themes always.
12. **Decisions live in ADRs.** Every non-trivial change starts with an ADR folder (`adr-NNN.md` plan + `map-adrNNN.md`
    checklist). Decisions closed in an ADR are not reopened without a new reason.

## Read the detail before acting

| When | Read |
|---|---|
| Planning where code goes, new module, integration, endpoint, migration | [references/architecture.md](references/architecture.md) |
| Writing any code: ladder, duplication, naming, tests, security, dependencies | [references/engineering.md](references/engineering.md) |
| Any screen | [references/design-system.md](references/design-system.md) |
| Schema, queries, transactions, backups | [references/database.md](references/database.md) |
| ADR, map, levels, review checklist, Definition of Done, commits, versions | [references/process.md](references/process.md) |

## Adopting it in a project that does not follow it yet

1. The Pathfinder writes a Profile that maps each rule to the project's real paths and commands (see
   `elitesquad` skill, `references/contract.md`). A rule the project cannot meet today becomes a map item, not an
   exception.
2. New code follows the standard from the first commit. Old code is moved only when a task touches it or an ADR plans
   the move, in phases, each with its own ADR.
3. The boundary test starts at the current count and only goes down. Its first ADR records the starting number.

## Never

- Skip the reuse search, copy a component, or add a second source of truth for a rule, format or permission map.
- Import another module outside its `Contracts/`, or raise the boundary ceiling without an ADR.
- Add an endpoint without its permission, or trust the screen to hide what the server returns.
- Install a package or bump a major version without the user's approval.
- Hard-code a color, use another radius, use native `select`, `alert`, `confirm`, `prompt` or `datalist`.
- Weaken a test, a lint rule or the gate. Add `@ts-ignore`, `eslint-disable`, `#pragma warning disable` or an empty
  `catch`.
- Put a secret in config, a log, a URL or a response; version `.env`, database files, keys, uploads, backups or logs.
- Work around the project's guide. If it is wrong, stop and propose the change.
