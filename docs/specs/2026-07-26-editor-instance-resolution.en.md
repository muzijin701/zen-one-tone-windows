# VS Code/TRAE configuration instance discovery and installation evidence development spec

[简体中文](2026-07-26-editor-instance-resolution.md)

## Problem Statement

VS Code and TRAE can coexist in standard installations, portable installations, or multiple user-data instances. Inspecting only fixed user directories can misclassify a theme that was actually installed successfully as failed; when the CLI exits non-zero, it may merely be reporting an error unrelated to theming. Misclassification triggers unnecessary automatic rollback, causing users to see the theme take effect briefly before reverting to the old theme.

This problem cannot be solved by hard-coding the current machine's drive letter, username, or Scoop directory. One-Tone must verifiably locate one Active Target instance across multi-user, multi-installation, and portable Windows environments, and determine theme success from final-state evidence.

## Solution

Add general configuration-instance discovery and installation-evidence rules to the existing Target Adapter `Preview → Plan → Apply → Verify` workflow:

- Preview discovers and validates candidate paths read-only and selects a single Active Target instance.
- The selection includes the launcher/executable, settings file, and extension directory, and is persisted in the Plan and included in the Plan Hash.
- Apply and Verify use the exact same paths from the Plan without re-guessing or silently switching to another instance.
- Theme registration is judged from evidence consisting of the extension registry entry, theme artifacts, contributed labels, and settings file, with the CLI exit code treated only as a supporting signal.
- When the CLI exits non-zero but installation evidence is complete, preserve the change and report `partial`; roll back the failed Target only when required evidence is incomplete.
- When no unique trustworthy instance can be identified, report `skipped`, modify no candidate, and create no candidate directories.

## User Stories

1. As a Windows user, I want VS Code theme operations to locate the configuration instance actually in use, so that portable installations are not falsely reported as failed.
2. As a Windows user, I want TRAE theme operations to locate the configuration instance actually in use, so that theme installation does not fail due to fixed default directories.
3. As a multi-user Windows administrator, I want each user’s environment and application directories to be resolved independently, so that One-Tone never modifies another user’s configuration.
4. As a user with multiple editor installations, I want the resolver to associate paths with the selected launcher or executable, so that a standard installation is not confused with a portable installation.
5. As a portable-app user, I want generic portable layouts to be recognized without mentioning a specific package manager, so that the feature remains useful across installation methods.
6. As a user with explicit editor launch arguments, I want `--user-data-dir` and `--extensions-dir` to take precedence, so that my deliberate profile selection is respected.
7. As a safety-conscious user, I want Preview to discover paths without creating directories, so that inspection cannot mutate my editor configuration.
8. As a user with ambiguous editor profiles, I want the target to be skipped instead of modifying several candidates, so that One-Tone does not guess which profile I intended.
9. As a user running Apply after Preview, I want Apply to use the paths recorded in the Plan, so that the operation remains tied to the configuration I reviewed.
10. As a user running Verify later, I want Verify to use the same paths as Apply, so that a changed environment cannot make Verify inspect a different editor instance.
11. As a user whose editor CLI reports an unrelated error, I want complete installation evidence to preserve the applied theme, so that an unrelated warning does not trigger data-changing rollback.
12. As a user, I want a non-zero CLI result with complete installation evidence to be visible as `partial`, so that I know the theme is applied while still seeing the CLI problem.
13. As a user, I want missing registration, missing theme files, or inconsistent labels to remain failures, so that a physical extension directory is not mistaken for a usable theme.
14. As a user applying themes to several Targets, I want an unresolved VS Code/TRAE instance to affect only that Target, so that successful Targets remain applied.
15. As a maintainer, I want VS Code and TRAE to share the existing editor Adapter seam, so that the fix does not duplicate common theme-field behavior.
16. As a maintainer, I want the path resolution result to be part of the Plan integrity boundary, so that Apply cannot silently act on an unreviewed path.
17. As a maintainer, I want tests to exercise standard, portable, ambiguous and failing-CLI scenarios, so that the false-success and false-failure cases remain covered.
18. As a maintainer, I want no dependency on usernames, drive letters, Scoop or another installer, so that the runtime remains distributable and portable.

## Implementation Decisions

- Reuse the existing Target Adapter and workflow seams. Do not introduce a service, database, background watcher, new dependency or separate editor runtime.
- Define an Active Target instance as one launcher/executable together with its user-data directory and extension directory. A Target may have more than one instance on one machine.
- Resolve candidates in this order: explicit launcher arguments; generic portable layout associated with the executable; operating-system environment variables and standard application defaults; then cross-validation against settings, extension registration, extension artifacts and contributed labels. Runtime discovery does not execute CLI queries that may create application state.
- Treat candidate discovery and Verify as read-only. Only Apply may create a missing extension directory after the Plan has selected that exact path.
- Require one candidate to establish consistent ownership by the same launcher/executable. If multiple candidates remain valid but indistinguishable, return `skipped` with an ambiguity reason and do not modify any candidate.
- Persist the selected executable, settings path and extension directory in the Target portion of the Plan and include them in the Plan Hash. Apply and Verify must consume these resolved values and must fail safely if they become unavailable; they must not rediscover a different instance.
- Define successful Theme registration using all of the following evidence: the target extension is present in the registration index; the registered artifact and theme files are readable; the package metadata exposes the expected Light/Dark labels; and the Plan-required settings and selected theme labels are readable and match.
- Treat a zero CLI exit code as supporting evidence only. If the CLI exits non-zero but all registration and activation evidence is valid, preserve the change and return `partial` with the CLI diagnostic. If required evidence is missing or inconsistent, return `failed` and roll back only that Target.
- Keep registration and activation as separate concepts. An extension can be registered without being the active theme; Verify must report the distinction through the existing AdapterResult and field capability data.
- Preserve existing aggregate status rules: a successful Target plus skipped/failed or user-action results produces overall `partial`; no successful Target produces overall `failed`.
- Use the existing transaction Snapshot and compensation behavior. This specification changes the failure decision boundary, not the recovery contract.
- Keep the existing supported Workbench fields and TRAE-specific discoverable-field boundary unchanged. This work addresses instance resolution and result classification, not new theme fields.

## Testing Decisions

The highest useful test seam is the existing Target Adapter workflow exercised through Preview, Plan, Apply and Verify. Tests should assert external behavior and persisted artifacts, not private path-scoring helpers or implementation-specific call order.

Tests will cover:

- standard user-directory resolution for VS Code and TRAE;
- generic portable layouts associated with an executable;
- explicit user-data and extension-directory arguments taking precedence;
- multiple valid candidates that resolve uniquely to one executable/profile;
- ambiguous candidates returning `skipped` without creating directories or modifying any candidate;
- Plan persistence and hash coverage for the selected executable, settings path and extension directory;
- Apply and Verify using the Plan paths even when another candidate appears later;
- stale or missing Plan paths failing safely without fallback to another instance;
- extension artifacts present without registration being rejected as incomplete registration evidence;
- missing theme files, missing contributed labels and mismatched settings being rejected;
- non-zero CLI exit with complete evidence returning `partial` and preserving the applied state;
- non-zero CLI exit with incomplete evidence returning `failed` and rolling back only the failed Target;
- aggregate status behavior when editor resolution is skipped alongside successful Targets.

Prior art is the existing VS Code/TRAE shared Adapter, AdapterResult status model, Plan Hash validation, transaction Snapshot/compensation tests, and CLI JSON report tests. No new test framework or separate integration service is needed. Real desktop verification remains separately marked and risk-documented.

## Out of Scope

- Hard-coding any username, drive letter, Scoop path, installation-manager path or undocumented private editor directory.
- Modifying multiple editor instances in one operation.
- Guessing an active instance when candidate evidence is ambiguous.
- Creating directories during Preview, path discovery or Verify.
- Changing the supported VS Code/TRAE theme-field inventory or adding coverage for TRAE private AI-panel fields that are not discoverable and verifiable.
- Changing the Preview, Apply, Verify, Rollback confirmation model, transaction identifiers, Snapshot ownership or compensation scope.
- Adding a background process to watch editor profiles or automatically repair moved installations.
- Silently migrating historical Plans or Transactions to a newly discovered path.

## Further Notes

The implementation should treat the current machine findings as regression examples, not as algorithmic assumptions: a portable VS Code profile exposed a different data directory than the standard user directory, and TRAE produced a non-zero CLI result after recording a successful extension installation. The general contract is evidence-based instance resolution, so other users and installation layouts must work without adding machine-specific branches.

The existing domain terms Active Target instance, Theme registration, Plan, Partial and Snapshot remain the canonical vocabulary for implementation and review.
