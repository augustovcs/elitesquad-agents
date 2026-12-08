# Contract and Profile

## Profile

Written once per repository by the Pathfinder at `~/.claude/elitesquad/<repo>/profile.json`, reused by every Mission.

```json
{
  "repo": "C:/work/acme-erp",
  "mainBranch": "main",
  "guide": ["CLAUDE.md", "docs/development/README.md", "docs/development/workflow.md"],
  "adrDir": "docs/adr",
  "language": { "user": "pt-BR", "code": "en" },
  "checks": {
    "front": "npx tsc -b && npx oxlint --quiet",
    "server": "pwsh scripts/check.ps1 -Only build,testes -Filter {filter}",
    "full": "pwsh scripts/check.ps1"
  },
  "links": ["web/node_modules"],
  "liveUi": { "allowed": true, "url": "http://localhost:5173" },
  "read": {
    "operator:backend": ["docs/development/architecture.md", "docs/development/engineering.md", "docs/development/reuse.md"],
    "operator:frontend": ["docs/development/ui.md", "docs/development/reuse.md"],
    "overwatch:adr": ["docs/ADR-CONVENTIONS.md"]
  }
}
```

## Contract

One per Mission at `~/.claude/elitesquad/<repo>/<mission>/contract.json`. The Board, the Guard, the Workflow and the
Overwatch `adr` lens all read it. A Wing gets the same Contract with only its Squads.

```json
{
  "mission": "adr-012-invoices",
  "repo": "C:/work/acme-erp",
  "mainBranch": "main",
  "adr": "docs/adr/012-billing-invoices",
  "approved": "2026-12-07",
  "foundation": {
    "worktree": "C:/work/.es/adr-012-invoices/foundation",
    "globs": ["server/Modules/Billing/Entities/**", "server/Data/Migrations/**", "server/Program.cs", "web/src/data.tsx"],
    "task": "entities, migration V12, permission rows, empty route files, one hook file per Squad"
  },
  "wings": [
    {
      "id": "A",
      "area": "billing",
      "squads": [
        {
          "id": "INVOICES",
          "stage": 3,
          "security": false,
          "worktree": "C:/work/.es/adr-012-invoices/invoices",
          "globs": ["server/Modules/Billing/Invoices/**", "tests/Acme.Tests/BillingInvoicesTests.cs", "web/src/modules/billing/invoices/**"],
          "operators": [
            { "kind": "backend", "task": "invoices, numbering, cancellation; tests first", "filter": "BillingInvoices" },
            { "kind": "frontend", "task": "Invoices screen bound to the backend" }
          ],
          "liveUi": ["/faturamento/notas"]
        }
      ]
    }
  ],
  "adrs": ["docs/adr/004-billing-module.md", "docs/adr/009-ui-standard.md"],
  "commitLanguage": "pt-BR"
}
```

Rules:
- `globs` of two Squads never overlap. Shared files belong to `foundation`.
- The map file (`<adr>/map-adrNNN.md`) is implicitly allowed for every Squad; each Squad edits only its `stage`.
- Paths are absolute for worktrees and repo-relative for globs (forward slashes).
