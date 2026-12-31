# SIGRE / MJL adaptation

Read this only when working on SIGRE/MJL. Repository instructions and the user's
latest explicit decisions govern the task; this file locates local requirements
rather than duplicating the design system.

- Read `AGENTS.md`, then `docs/business-rules.md` and `docs/design.md`; consult
  relevant engineering guidance for touched code. Business rules govern behavior,
  while the design guide owns tokens and component conventions.
- Visual references live in `docs/inspiration/`; the root HTML prototype is
  `docs/inspiration/mjl-prototype.html`. Inspect only the announced scope and its
  relevant states. Other sections may be outdated. Documentation/design conflicts
  are resolved through the common visual-reference methodology.
- Preserve French-first product language and authorized actions. Use existing
  shared/feature components and approved tokens; follow local help-text, loading,
  confirmation and accessibility rules rather than prototype defaults.
- If required inspiration is missing and the intended design cannot be established
  from approved sources, pause that screen only; continue independent work.
- Current explicit exception: only the header of
  `docs/inspiration/users/role-header-role-id.png` is a reference. The role-key
  placement rule is owned by `docs/design.md`; the rest of that image does not
  supersede other references.
