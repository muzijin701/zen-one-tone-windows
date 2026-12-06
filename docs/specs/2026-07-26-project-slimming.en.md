# Project slimming development spec

[简体中文](2026-07-26-project-slimming.md)

## Problem Statement

The project already implements six Targets and the `Preview → Apply → Verify → Rollback` safety workflow, but several internal maintenance burdens remain:

- `FileAdapter` and `file-demo` serve only tests and a hidden CLI branch and are not a user-visible Target;
- `atomic_write_json` and `SupportLevel` have no callers;
- Cursor is explicitly out of scope, yet legacy logic inside the VS Code-family Adapter still needs auditing; general VS Code/TRAE restart fallback is supported Target behavior and must not be removed by mistake;
- Five development specs duplicate decisions already documented in ADRs, Skill instructions, the target matrix, and the testing contract;
- Skill tests contain duplicate README workflow assertions;
- The independent distribution boundary between the root project and the Skill project can be mistaken for redundancy, but it is required for standalone Skill installation and test isolation.

These issues enlarge the code, test, and documentation maintenance surface without adding user value within the current support scope.

## Solution

Without changing user-visible capabilities, the safety workflow, Target Adapter contracts, Plan/Transaction persistence contracts, or Skill distribution boundaries, remove non-product test runtime doubles, dead code, out-of-scope Cursor-specific logic, and duplicate docs/tests.

After slimming, the project continues to support Windows, Windows Terminal, VS Code, TRAE, Codex, and Chrome, and continues executing the full Preview, Apply, Verify, and Rollback workflow.

## User Stories

1. As a One-Tone user, I want all six existing Targets to remain available, so that slimming does not reduce the promised theme-unification scope.
2. As a One-Tone user, I want Preview, Apply, Verify, and Rollback to keep their existing meaning, so that safe operational habits do not change.
3. As a One-Tone user, I want the default Target set to remain unchanged, so that one theme unification still covers every implemented Target.
4. As a One-Tone user, I want unsupported Targets such as Cursor to be reported as `skipped`, so that the tool never pretends to support unverified applications.
5. As a One-Tone user, I want ordinary cursor color fields in supported Targets to remain available, so that removing Cursor Target logic does not accidentally delete cursor theme fields in Terminal or editors.
6. As a One-Tone user, I want Plan Hash, Transaction ID, Snapshot, Apply, Verify, and Rollback behavior to remain unchanged, so that slimming does not weaken recoverability or tamper detection.
7. As a maintainer, I want the production runtime not to contain the undocumented `file-demo` Target, so that test doubles do not pose as product features.
8. As a maintainer, I want transaction tests to retain a local test double, so that transaction success, failure compensation, partial success, and explicit Rollback remain verifiable.
9. As a maintainer, I want unused helpers and aliases removed, so that code search surfaces only real call paths.
10. As a maintainer, I want VS Code and TRAE to continue sharing their verified common Adapter, so that slimming does not split legitimate reuse into duplicate implementations.
11. As a maintainer, I want Cursor-specific fallback and restart branches removed, so that an unsupported Target no longer adds complexity to the editor Adapter.
12. As a maintainer, I want the explicit Cursor path to remain a safe skip, so that deleting dedicated code never lets unknown or unsupported inputs enter real write paths.
13. As a maintainer, I want the Field inventory and capability reporting to remain intact, so that field-level evidence and `partial` results are not lost during cleanup.
14. As a maintainer, I want the existing AdapterResult structure to remain intact, so that results still express `ok`, `partial`, `failed`, and `skipped`.
15. As a maintainer, I want one canonical development spec for the current theme-field and visual acceptance baseline, so that the same decision does not require synchronized edits across multiple specs.
16. As a maintainer, I want durable architectural trade-offs to remain in ADRs, so that doc consolidation does not lose historical rationale or rejected alternatives.
17. As a maintainer, I want architecture and testing documents to keep their own responsibilities, so that the canonical spec, architecture boundaries, and verification contract do not merge back into one oversized document.
18. As a maintainer, I want README workflow checks to assert each unique contract once, so that doc tests catch regressions without maintaining duplicate assertions.
19. As a maintainer, I want the root Marketplace project and Skill runtime project to remain separate, so that the Skill stays independently installable and the root stays test-only.
20. As a maintainer, I want no new dependency, service, database, or abstraction introduced by this cleanup, so that slimming gains are not offset by new structure.
21. As a maintainer, I want the full repository verification commands to pass after cleanup, so that deletions do not break distribution, CLI, or runtime behavior.
22. As a maintainer, I want undocumented `file-demo` compatibility to remain out of the product contract, so that a test utility does not keep expanding the support boundary.

## Implementation Decisions

- Retain all six supported Targets, the complete safety workflow, `AdapterResult`, `ThemeAdapter`, `UnsupportedAdapter`, Field inventory, Plan, and Transaction contracts.
- Remove `FileAdapter` (used only by tests and a hidden CLI branch) from the production runtime along with the `file-demo` Target builder branch and public exports. Transaction tests switch to a minimal local test double inside the test directory and continue exercising the real Transaction seam.
- Delete the JSON write wrapper used solely by `FileAdapter`, plus the uncalled atomic JSON write helper and `SupportLevel` type alias; keep the actually shared atomic text write function.
- Remove genuinely Cursor-specific settings fallback, registration-failure compensation, restart compatibility, and verification branches from the VS Code-family Adapter and delete Cursor-only behavior tests; preserve general VS Code/TRAE restart fallback. Explicit `cursor` continues to map safely to `UnsupportedAdapter` in the unified Target builder; ordinary cursor color fields in Terminal, VS Code, and TRAE remain intact.
- VS Code/TRAE Theme registration succeeds only when the Target's theme registration entry exists, the registered theme artifact is usable, and the contributed theme labels can be read; merely finding a local extension directory does not count as successful registration. Theme registration and Theme activation remain reported separately.
- Machine-readable JSON output for Apply and Verify must safely represent binary Serialized report values; that representation is for reporting only and does not alter Snapshot's exact restoration responsibility.
- Retain the shared Adapter and `EditorSpec` for VS Code and TRAE because both cover the supported standard Workbench theme fields and splitting them would create duplication.
- Converge the five current development specs into one canonical theme-field/visual-acceptance spec; remove duplicate specs already covered by the canonical spec, ADRs, architecture docs, testing docs, or Skill instructions, and update entry points still referencing deleted specs.
- Retain ADRs for durable architectural decisions, `architecture` for distribution/module boundaries, `testing` for the verification contract, and the Skill plus `targets` for user workflows and the Target support matrix.
- Merge duplicate README workflow checks into a single test while preserving every unique assertion and all README, Skill, Marketplace, and distribution structure contracts.
- Do not merge the root project with the Skill project, do not move the Skill runtime, do not shorten or rearrange the Marketplace → Plugin → Skill distribution layout, and do not alter the roles of the two uv projects.
- Do not change external commands, default Targets, configuration path discovery, generated artifacts, Plan/Transaction JSON schemas, status semantics, rollback rules, dependency sets, or real-desktop risk boundaries.
- This cleanup provides no migration or compatibility shim for undocumented `file-demo` usage; `file-demo` is outside the current user-visible support scope. Historical Plans and Transactions for supported Targets must not undergo speculative migration.

## Testing Decisions

- The highest test seam is repository-wide acceptance: run the full test suite to verify runtime behavior, distribution boundaries, CLI contracts, and active documentation contracts together without introducing any new test framework or test infrastructure.
- Tests assert external behavior and public contracts only: the default six Targets, explicit Cursor `skipped`, AdapterResult fields, Plan/Transaction safety behavior, real Adapter artifacts, and documentation entry points; do not retain tests for deleted private helpers.
- Transaction tests use a minimal test-side double and continue covering Snapshots, per-operation persistence, success, partial success, failure compensation, all-skipped runs, explicit Rollback, and retention behavior.
- VS Code-family tests continue covering shared VS Code/TRAE theme artifacts, strict registration/activation, general restart recovery, cross-instance Verify, and Rollback; remove only Cursor-fallback scenarios while keeping shared Adapter behavior tests.
- CLI tests add checks for binary Serialized report values in Apply/Verify JSON output and confirm that an unregistered local extension directory is not treated as successful registration.
- CLI tests continue covering default Targets, explicit Targets, Preview/Apply/Verify/Rollback arguments, path discovery, and Skill-local runtime root; remove `file-demo`-specific entry tests.
- Documentation tests merge duplicate README workflow checks into one test and keep verifying install commands, Preview/Verify/Transaction guidance, supported platforms, distribution paths, and the Cursor exclusion boundary.
- After doc cleanup, verify no entry point still links to deleted specs and that responsibilities across ADRs, architecture, testing, Skill, and the Target matrix remain cleanly separated.
- Acceptance commands remain the repository's established entry points: `uv run pytest`, `uv run --project plugins/zen-one-tone-windows/skills/zen-one-tone-windows one-tone --help`, and `git diff --check`.

## Out of Scope

- Removing or reducing any user-visible capability for Windows, Windows Terminal, VS Code, TRAE, Codex, or Chrome.
- Changing Preview, Apply, Verify, or Rollback semantics, confirmation requirements, Plan Hash, Transaction ID, Snapshot, compensating rollback, or `partial`/`failed` aggregation rules.
- Re-adding Cursor to the supported scope, or deleting ordinary color fields whose names contain `cursor` in supported Targets.
- Merging the root test harness with the Skill runtime, relocating runtime code, or altering Marketplace, Plugin, or Skill distribution boundaries.
- Introducing a new shared Adapter base class, factory, service, database, cache, dependency, or compatibility layer.
- Rewriting Palette algorithms, Field inventories, Target schemas, visual roles, contrast thresholds, or real-desktop verification strategy.
- Providing migration, persistence recovery, or user documentation for undocumented `file-demo` usage.
- Deleting ADRs that still carry durable architectural trade-offs, or treating ADRs merely as copies of duplicate specs.

## Further Notes

This is a low-risk maintenance cleanup, not a functional refactor. Execute in order: first remove the production test double and Cursor-specific branches, then delete dead code, then converge specs and duplicate tests, and finally run the full acceptance commands.

If deleting any candidate would require changing the safety workflow, Target support, persistence format, or distribution boundary, stop and treat it as a separate architectural decision.
