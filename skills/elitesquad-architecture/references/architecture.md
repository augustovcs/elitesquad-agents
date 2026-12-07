# Architecture

## Shape

- One process serves the API and the built front. One database. One migration history.
- Server: `server/Modules/<Module>/` with `Contracts/` and a manifest (`<Module>Module.cs`) that declares the module
  key, required modules, permissions and their dependencies.
- Front: `web/src/modules/<module>/` with `contracts/`.
- Core (always on, free to use by every module): login, users, groups and access, attachments, notifications and live
  updates, e-mail queue, outbox, audit, clock, rich text, `Result`, the UI kit, the module registry.
- Modules can be turned on and off. A module's tests run with only the core, the required modules and itself on.

## Module rules

1. A module is a folder, not a project or a package.
2. `Contracts/` is the only door: interfaces, DTOs, events. Nothing else is imported from outside.
3. Between modules, only ids. An entity keeps `CustomerId`, never a navigation property to another module's
   entity. The foreign key stays in the database.
4. Link tables that only join two modules live in the core, like the foreign key they hold.
5. One database context composes every module's entities and configuration. Privacy filters, interceptors and audit
   stay in one place. No cascade delete.
6. No repository layer, no pass-through service layer. Endpoints call commands; commands use the context.

## Communication between modules

| Need | Mechanism |
|---|---|
| An answer is needed now, even inside the same transaction | Synchronous contract call (`ICustomers.ResolveAsync`) |
| A reaction that may be lost on restart (live update, bell) | In-process event after commit |
| An automation trigger that must not be lost | Durable outbox (`Outbox`, `IOutboxHandler`); handlers accept the same message twice |
| Another module must take part in an action (delete, close) | Extension point (`IOrderDeletionParticipant`) called in the same transaction |
| Another module must add UI to a screen | Screen slot filled by an integration |

## Integrations

- Code linking A and B: `server/Integrations/<A><B>/` and `web/src/integrations/<a>-<b>/`.
- Registered at the two composition roots only (example: `server/Program.cs`, `web/src/integrations/index.ts`),
  with both module keys, so it is active only when both modules are on.
- An integration may use only the two modules it links. No module uses an integration.
- The boundary test lists the integrations next to the ceiling; a new integration folder goes into that list.

## Boundary enforcement

- Server: a test walks the code and counts imports of another module outside `Contracts/`. Ceiling 0.
- Front: one `no-restricted-imports` block per module in the lint config.
- Raising the ceiling needs an ADR. Lowering it is always welcome.

## Permissions

- One table at the composition root maps every route to its permission (example: `WithPermissions` in
  `server/Program.cs`). The server refuses to start with an undeclared route.
- New actions go into the module manifest with their dependencies.
- Tests: permission coverage (every route declared) and the 403 matrix (every route refuses a user without it).
- Responses cut fields from other modules the user cannot see, on the server.

## Recipes

Run the reuse search first in all of them.

### Endpoint
1. Route in the module's endpoints file, on a route group.
2. Permission in the table; new action in the module manifest.
3. Validate input at the edge; commands return `Result`; map to HTTP with one helper (`Invalid`, `NotFound`,
   `Forbidden`, `Conflict`).
4. Cut fields from other modules the user cannot see.
5. Test first: happy path, validation, 403 matrix entry.
6. Front: one hook in the API folder or the module's api file; mirror the DTO type.

### Migration
1. Change entities and configuration in the module.
2. Generate the migration with the next sequential name (`V35OrderStatus`).
3. Read the generated migration. One that drops or rewrites data needs the user's approval first.
4. Backup before applying, by provider (see [database.md](database.md)).
5. List the migration in the CHANGELOG and in the version's deploy note.

### Integration between two modules
1. Pick the mechanism (table above).
2. The module that owns the data exposes only what is needed in `Contracts/`.
3. Code in the integration folders; register at both roots with both module keys.
4. Boundary test stays at 0; lint passes.

### New module
1. Architecture level and an ADR.
2. Server and front folders, `Contracts/`, manifest.
3. Manifest in the registry, routes in the permission table, lazy route and menu item behind the module switch, lint
   block.
4. Its tests run with only the core, required modules and itself on.

### External service (API, IMAP, AI)
1. Architecture level and an ADR recording the terms: data sent, retention, DPA.
2. Secrets encrypted at rest (Data Protection or a vault), never in config, logs or the browser (last 4 characters at
   most).
3. Fail safe: a failure never loses user data and never blocks the main flow; it is logged and visible to the admin.
4. Ships turned off; the admin turns it on.
5. Check the client library and API with context7 before writing the call.

## Where shared code lives

| Used by | Lives in |
|---|---|
| One module | That module (`shared.ts`, a helper class in the module folder) |
| Two or more modules | The core (`web/src/ui/`, `server/Core/`), moved in the same commit, line added to the reuse catalog |
| A type mirroring an API DTO | The front data types file or the module's `contracts/` |
