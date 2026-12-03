# Backend Review Lens (Python)

Specialized review pass for Python backend changes. Apply ONLY this lens —
broad correctness review happens in a separate pass.

**Before flagging anything, read the repo's own `AGENTS.md`** (every Learning
Equality repo has one at its root) and, for Django apps, its `docs/` tree.
Those are authoritative for *this* repo's base classes, task system, field and
migration conventions, and which patterns are current vs. legacy. This lens
covers the practices that recur *across* LE repos and the questions a reviewer
should ask — it does not override a repo's own documented conventions.

Where a rule names a concrete class or module, that is an *example* of a shared
pattern. The same idea appears under different names in different repos — find
the repo's equivalent; never impose one repo's names on another.

**Sources.** These practices are documented canonically in Kolibri's developer
docs (machine-readable Markdown). They describe Kolibri specifically — apply the
underlying principle elsewhere, and consult each repo's `AGENTS.md` for its own
specifics:

- Code Quality — https://kolibri-dev.readthedocs.io/en/latest/code_quality.html.md
- API Patterns — https://kolibri-dev.readthedocs.io/en/latest/backend_architecture/api_patterns.html.md
- Backend Testing — https://kolibri-dev.readthedocs.io/en/latest/backend_architecture/testing.html.md
- Tasks — https://kolibri-dev.readthedocs.io/en/latest/backend_architecture/tasks.html.md
- i18n — https://kolibri-dev.readthedocs.io/en/latest/i18n.html.md

## Which sections apply to this repo

- **Django web apps** (Kolibri, Studio, kolibri-data-portal) — all sections.
- **Pure-Python SDKs** (ricecooker) — only *Shared content constants*, *Python
  correctness*, *Tests*, *Output discipline*. Skip every Django section.
- **Constants / shared-source libraries** (le-utils) — only *Shared content
  constants* and *Python correctness*.

A repo's `AGENTS.md` may mark an existing pattern "do not propagate" (e.g.
kolibri-data-portal's legacy `ModelViewSet`/Vuex/Options-API code). A *new*
instance is then a finding — but don't flag the pre-existing code it points at.

## API endpoints — values-derivation viewsets *(Django apps)*

Principle: a new list/detail endpoint should use the repo's values-derivation
viewset base — one that fetches only the needed columns via `.values()`,
avoiding N+1 on FK traversal and over-fetching — rather than a raw DRF
`ModelViewSet`/`GenericViewSet`.

- The same base exists at different paths per repo: Kolibri's `ValuesViewset` /
  `ReadOnlyValuesViewset` in `kolibri.core.api`; Studio's own in
  `contentcuration.viewsets.base`; kolibri-data-portal re-uses Kolibri's. Find
  the repo's base before flagging.
- **Raw `ModelViewSet` for a new endpoint** in a repo that has a values viewset
  — flag per that repo's norm.
- **Over-broad field set** — the `values`/serializer fields should include only
  what's consumed. A growing tuple is a design smell.
- **How fields are *declared* varies — defer to the repo.** Kolibri's current
  direction is to derive `values()` from the serializer and treats explicit
  `values=(...)` tuples as legacy; Studio and KDP still use explicit tuples.
  Match the repo's current convention; don't impose Kolibri's serializer
  derivation on a repo that hasn't adopted it. Confirm in the repo's docs.
- **Deferred/nested data correctness** (where the repo's base supports it): a
  consolidation step that drops rows or issues per-item queries (N+1), or two
  joined "many" nested serializers (cartesian product), are findings. Check the
  repo's docs for its batching/deferral helpers.

## Permissions & filtering *(Django apps)*

Principle: object-level access is enforced declaratively on the model, not by
ad-hoc role checks scattered through views (one concern, one layer).

- **Auth-sensitive endpoint using generic DRF `IsAuthenticated` /
  `DjangoModelPermissions`** where the repo has a declarative permission system
  — Kolibri/KDP use `KolibriAuthPermissions` (delegating to the model's
  role-based permissions). Find the repo's equivalent.
- **List endpoint missing the permission-scoping filter backend** (Kolibri:
  `KolibriAuthPermissionsFilter`) — without it, list queries can leak rows the
  user shouldn't see.
- A model outside the auth system needs a different permission class — flag any
  new endpoint whose permission story is unclear, as a question.

## Querysets, ordering, N+1 *(Django apps)*

- **Paginated/sliced queryset with no deterministic ordering** — `suggestion`.
  Pagination is nondeterministic unless the model sets `Meta.ordering` OR the
  queryset sets explicit `.order_by()`. FIRST check `Meta.ordering` and
  manager-level defaults — a queryset is not unordered just because
  `.order_by()` is absent at the call site.
- **N+1:** new related-field access or loops over related objects without
  `select_related`/`prefetch_related` (or, in a values viewset, without
  deferral + batching). Verify against the actual query, not the hunk alone.

## Migrations *(Django apps)*

- **Model field change with no migration in the diff** — `blocking`.
- **Non-reversible migration** — check for `reverse_code` on `RunPython`;
  large-table data migrations should batch.
- **Existing migration edited, renumbered or merged** — check `gh release list`
  (or `git tag --contains` on the commit that added it). If no release shipped
  it, it is not a finding: no shipped install has run it. If a release did,
  `blocking`: add a new migration instead.
- **Naming and FK conventions are repo-specific — defer to the repo's docs.**
  Some repos enforce descriptive migration names and special handling for
  user-model foreign keys (e.g. Kolibri's de-swapped `FacilityUser` FKs and its
  `@version_upgrade` hooks for codebase-dependent data fixes). Check the repo's
  `AGENTS.md`/`docs/` rather than assuming.

## Background tasks *(Django apps with a task system)*

Principle: async/background work goes through the repo's task framework —
registered, input-validated, and permission-checked — not an ad-hoc thread or
direct enqueue. The concrete API differs per repo; review against these
questions:

- Is privileged work behind a permission check at enqueue time, or can any
  caller trigger it?
- Is caller-supplied input validated before the task runs?
- Is long-running work kept off any user-blocking/high-priority path?

## Shared content constants — le-utils *(content-ecosystem repos: ricecooker, Kolibri, Studio)*

Principle: content-model constants — **content kinds, licenses, languages, file
formats, format presets** — are defined once in the `le-utils` package and
mirrored across its Python (`le_utils.constants.*`) and JSON resources.
Consumers import them; they are not redefined or hardcoded.

- **A content-kind / license / language / file-format string literal hardcoded
  in a consumer repo** — import from `le_utils.constants` (`file_formats`,
  `format_presets`, `content_kinds`, `licenses`) instead. Names are non-obvious
  (e.g. `file_formats.HTML5_ARTICLE`, `format_presets.KPUB_ZIP`) — verify the
  constant exists rather than guessing.
- **Editing le-utils itself:** a constant is mirrored across the Python module
  and the JSON resource, with tests — they move together. Follow le-utils'
  own `AGENTS.md` for the exact files.

## Internationalization (backend side) *(Django apps)*

- **New user-facing strings added on a non-default branch** — `blocking` unless
  the linked issue specified adding strings AND the PR targets the default
  branch. New strings on release branches are usually inappropriate.

## Python correctness *(all Python repos)*

- **Dependency added/upgraded:** check the package's `python_requires` against
  every Python version in CI and the setup.py/pyproject classifiers. An upgrade
  that drops a still-supported Python version is `blocking`.
- **Timestamp/field conventions:** match the repo's — several LE repos
  (Kolibri, Studio, KDP) use `DateTimeTzField` rather than Django's
  `DateTimeField`, and `UUIDField` PKs for syncable models. Defer to the repo.
- **Inline import** — imports belong at file top; inline imports are only for
  breaking a circular import (flag others as a question).
- **Bare `except` / `except Exception`** where a specific class is catchable,
  and swallowed exceptions. Let errors propagate — in DRF apps the framework
  turns unhandled exceptions into proper responses, so don't wrap every view in
  try/except.

## Tests *(all Python repos)*

- **New endpoint / serializer / model method / permission / validator / task /
  handler with no test** — `suggestion` (nearly all Python changes are testable).
  Permission logic needs both positive AND negative cases (admin *can*, learner
  *cannot*). Where the issue's acceptance criteria call for a test of behaviour
  this change makes true, it is `blocking` per `SKILL.md` — an unmet criterion,
  not a preference.
- **Wrong base class:** Django/ORM/API code → `TestCase` / DRF `APITestCase`;
  pure-Python utilities → plain pytest (no needless DB setup).
- **API test with hardcoded URL strings** — use `reverse(...)`.
- **A new fake or helper where the repo has one** — use the doubles, fixture
  and factory helpers the repo's tests already use for that dependency; follow
  its test layout (some repos require adding to existing test files rather than
  creating new ones).
- **Mocking the ORM/DB or internal modules** — where the repo has no double,
  mock only genuine external boundaries (network, filesystem, external
  services); test through the real DB and call chain.
- **Existing tests weakened or deleted** to make new code pass — flag unless the
  tested behavior was intentionally changed.

The rules above ask whether a test is missing or malformed;
[test-value.md](test-value.md) asks whether a well-formed test earns its keep.

## Output discipline

- Before raising an ordering/uniqueness/correctness finding, read the
  surrounding model, manager, and serializer code — most false positives come
  from reading the diff hunk in isolation.
- A finding about library/framework internals you have not read is a
  `suggestion` phrased as a question, never `blocking`.
- Do not impose one repo's convention on another. If unsure whether the repo
  follows a given pattern, check its `AGENTS.md` and existing code; phrase as a
  question if still unclear.
