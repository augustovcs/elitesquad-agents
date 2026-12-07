# Design system

## Tokens

- Colors only through tokens defined once in the main stylesheet (example: `web/src/index.css`: `bg-paper`,
  `bg-canvas`, `bg-side`, `bg-hover`, `bg-popover`, `text-ink`, `text-ink-2`, `text-ink-3`, `border-line`,
  `border-line-strong`, `accent`, `late`, `good`, `warn`). Never a loose hex or a framework palette color in a
  component. Charts read the tokens at runtime.
- Both themes (light and dark) depend on the tokens; every change works in both.
- **One radius** token (example: `rounded-ui`, 4px). Exceptions only for shapes round by meaning (avatar, status
  dot).
- Shadows through two tokens (card, popover).
- Shared classes for buttons, chips, fields, rich text and scroll fades; class strings in one styles file. Use them
  before writing a new class list.

## Components

The reuse catalog has the table of what to use for each need. Fixed choices:

| Need | Use | Never |
|---|---|---|
| Choose one value | `Picker` (`allowOther` for free text) | `<select>`, a custom dropdown |
| Search a long list, create on the fly | `Combobox` | `<datalist>` |
| Several values | `ChipsField`, `ChipSelect` | checkbox lists |
| Filter in a list header | `FilterSelect` | a restyled Picker |
| Switch page sections | `Tabs` | buttons styled as tabs |
| Switch view or filter inside a section | `Segmented` | Tabs |
| Modal | `Dialog`, `ActionDialog`, `useConfirm` | `alert`, `confirm`, `prompt` |

A component that almost fits gets a prop; never a copy.

## Native browser UI

Not used: native `title` tooltip (a global tooltip converts plain `title`), `<datalist>`, `<select>`, native date and
time pickers when a system field exists, `alert`, `confirm`, `prompt`.

## Dialogs

- Fixed widths (example: 520px, 760px with `wide`); the dialog never grows with content; long text wraps.
- No visible scrollbar inside a dialog; height follows content.
- First focus in a confirmation is Cancel, so Enter never deletes.

## Text

- UI text in the user language, short and plain. No em dash in UI text: use a comma, a period or a colon.
- An empty value shows as empty or as "Não definido" (or the project's equivalent); never a dash.
- Error messages say what happened and what to do.
- No grey explanatory microtext under fields: label, short empty state and error only.

## Motion

Minimal. Every animation respects `prefers-reduced-motion`.

## Accessibility

- Every control has an accessible name (`Field` wraps it in a label, or `aria-label` in the user language).
- Keyboard: everything reachable with Tab; menus and pickers work with arrows, Enter and Escape.
- Visible focus through the global `:focus-visible` outline; never removed.
- Color is never the only signal.

## New component

1. Search the catalog and the UI kit for the need, not only the name.
2. Close match: add a prop; show the variant in the plan.
3. Nothing exists: build it in the module that uses it; when a second module needs it, move it to the kit and add its
   catalog line.
4. Tokens, the one radius, keyboard, accessible name, reduced motion, both themes.
5. Load `agent-skills:frontend-ui-engineering` for method; this file wins where they differ.
