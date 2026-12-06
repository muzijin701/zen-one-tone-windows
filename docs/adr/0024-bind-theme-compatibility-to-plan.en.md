# ADR 0024: Bind Chrome sync isolation and Copilot theme schema to the Plan

[简体中文](0024-bind-theme-compatibility-to-plan.md)

## Status

Accepted as a design decision on 2026-12-04. Windows Copilot desktop v1.6.0 and its v7 theme state passed isolated runtime acceptance. This ADR revises the verification rule in [ADR 0020](0020-chrome-theme-sync-isolation.en.md) and extends the compatibility boundary in [ADR 0021](0021-github-copilot-desktop-preset-matched-target.en.md).

## Context

Chrome 158 can persist `sync.data_type_status_for_sync_to_signin.themes = false` without the two legacy sync preferences. A replay of that state reached Apply without isolating theme sync, then failed Verify because Verify inferred an isolation requirement from the preference's presence. Treating the legacy fields as optional in every case would also accept their disappearance after Apply had set them. On GitHub Copilot desktop 1.6.0, the existing theme row reports schema v7, while One-Tone had implemented v6. Storage shape alone provides insufficient evidence about migration, rendering, or preset availability.

## Decision

### Chrome

[ADR 0025](0025-isolate-chrome-theme-sync-for-primary-account.en.md) revises this decision for signed-in profiles that use account-specific sync.

- Freeze whether Chrome theme sync isolation is required in the Plan during Preview, using the active/configured sync indicators in ADR 0020. Apply checks this before writing. If sync now requires isolation and the Plan did not request it, reject Apply and require a fresh Preview.
- When the Plan requires isolation, support the existing Apply behavior and make both immediate and standalone Verify enforce the expected isolated state. When the Plan does not require isolation, accept absent legacy preferences with only the signed-in theme flag set to `false`. An active sync indicator appearing later still causes Verify to fail.
- Clear `browser.theme.saved_local_theme` independently of the isolation decision. Preserve other sync preferences when no isolation is required. Report an unmanaged `account_values` override only when that specific conflict is detected.

### GitHub Copilot desktop

- Use v7 for new sync operations. Compare the 59 built-in presets against the v1.6.0 runtime catalog and verify the managed fields, first-paint state, and persistence through restart and rollback using isolated data. Existing v6 snapshots may be rolled back only to a database that still reports v6. Other schema versions yield `skipped` for new Plans.
- Bind the verified theme schema version and preset catalog to the Plan, and record the schema version in the rollback snapshot. Apply, Verify and Rollback check the applicable version. If the app migrates the database after a Plan or snapshot was created, preserve the current database and report the version mismatch. Preserve unrelated theme keys and business data.
- If the theme row does not exist, initialize it only when the installed application version has a verified mapping to the schema to write. Otherwise report `skipped`. When the version still matches, Rollback removes a theme row inserted by the transaction.

## Consequences

Chrome Verify gains a stable expectation even when two profiles have identical current sync preferences but different Plan requirements. Copilot keeps its preset-matched `partial` result for a verified schema. A cross-version rollback requires separate evidence and is outside this decision.
