# ADR folder and map templates

Write ADR text in the project's ADR language (example: Portuguese). Follow the project's ADR conventions when
they exist; this is the default.

## `docs/adr/NNN-area-name/adr-NNN.md`

```markdown
# NNN: Area: decision

> **Status:** Planejada em dd/mm/aaaa

## Resumo
What was decided and why, in a few lines, no implementation detail.

## Parte executiva
What changes for the user. What it enables, depends on (ADR), blocks, and what is out of scope.

## Parte técnica
Structure, schema, contracts, flow, code decisions, reuse found, what was rejected from the future-use questions and
why. Squads and their boundaries for a Mission. No class-by-class listing.

## Finalização
What must be validated to close: tests, gate parts, live UI path, migrations, deploy note, what the user tests by hand.

## Alternativas avaliadas
Optional.
```

Length: at least 3 paragraphs for small work; 20 or more for large work.

## `docs/adr/NNN-area-name/map-adrNNN.md`

```markdown
# Map ADR NNN

## Etapa 1 · Recon
[X] - docs: ADR e map escritos
## Etapa 2 · Foundation
[ ] - feat(server): entidade Invoice e migração V12
[ ] - feat(server): permissões billing.invoices.view e .edit
## Etapa 3 · Squad INVOICES
[ ] - test(server): numeração sequencial por série
[ ] - feat(server): numeração sequencial por série
[ ] - feat(web): tela Notas
## Etapa 4 · Review
[ ] - review: lentes correctness, tests, ui, adr
## Etapa 5 · Test
[ ] - test: Breacher gera 500 notas e valida a numeração
[ ] - test: Infiltrator emite nota pela UI
## Etapa 6 · Extract
[ ] - docs: CHANGELOG e tag
```

Rules:
- One line = one task, fix, feat, test or doc, prefixed with its Conventional Commit type.
- 6 to 10 stages. A Squad owns one stage and checks only its lines.
- Lines are checked when done and validated, not when started.
- The ADR status moves to "Em andamento (N de M itens do map)" at the first check and to "Implementada" at 100%.
