# ADR 0028: Decoupled Typography, Non-Admin Display Scaling, and Local-Only Chrome Sync Policy

[简体中文](0028-decoupled-typography-and-non-admin-scaling.md)

## Status

Accepted (2026-12-23). Preserves the single-plugin, single-skill package boundary of [ADR 0012](0012-single-plugin-package-layout.en.md), extends the Plan and Appearance policy contract of [ADR 0027](0027-continuous-seed-color-palette.en.md), and **supersedes** automatic Chrome sync-toggle mutation in [ADR 0020](0020-chrome-theme-sync-isolation.en.md) and [ADR 0025](0025-isolate-chrome-theme-sync-for-primary-account.en.md).

## Context

On English (`en-US`) Windows 11 hosts, unifying colors alone does not address browser/app CJK font fallback, inconsistent font sizes, or display scaling. Splitting typography into a second plugin or skill would duplicate adapters and live-process write guards across 11 targets and create rollback conflicts whenever both tools modify the same config files (such as Chrome `Preferences` or VS Code/Terminal `settings.json`). Meanwhile, in Chrome 158's "In your Google Account" mode, web fonts share the broad `Settings` (`preferences`) sync category with dozens of browser preferences, and offline edits cannot push changes to Google Cloud directly. On Windows 11, changing global system font families requires risky `HKLM` admin registry edits, whereas `TextScaleFactor` and per-monitor DPI scaling (`DisplayConfigSetDeviceInfo`) work per-user without admin privileges.

## Decision

1. **Extend the single plugin/skill with decoupled typography and scaling**: Add an optional `typography` dimension (`sans_font`, `mono_font`, `serif_font`, `ui_font_size`, `code_font_size`, `windows_text_scale`, `display_scales`, `antigravity_font`, `copilot_ui_scale`, `copilot_code_scale`) alongside optional `seed_color` inside the same `Plan`, Hash, and transactional rollback ledger. Unspecified dimensions stay untouched.
2. **Redesign CLI around symmetric named options**: `preview` and `sync` accept named flags (`--seed-color` and optional typography/scaling flags; at least one dimension required) rather than a mandatory positional seed color. Bump `APPEARANCE_POLICY` to `2026-12-23.v21` and `_INVENTORY_VERSION` to `2026-12-23.v9`.
3. **Cover all 11 evidence-backed targets and remove `cursor`**: Support verified font, discrete preset, or scaling controls across all 11 targets (including Windows non-admin `TextScaleFactor` + per-monitor DPI scale, MATLAB `R2026a` `codefont`, Antigravity `jetski.typeface` discrete presets, DeepSeek Harness CSS tokens, and GitHub Copilot font scales), and remove `cursor` special-casing and active doc references.
4. **Never mutate Chrome cloud sync toggles**: For both theme colors and typography, the Chrome adapter writes only local `Preferences` theme and `webkit.webprefs` (`Zyyy` + `Hans`) keys without altering `sync.themes`, `sync.preferences`, or `sync.selected_types_per_account`. `Verify` inspects `account_values` for cloud conflicts and surfaces caveats honestly.
5. **Use popup-free design-tree questioning in `SKILL.md`**: Rewrite `SKILL.md` to ask concise frontier questions with recommended defaults when inputs are incomplete, working uniformly across CLI and desktop Agent hosts.

## Consequences

- Users can change colors alone, typography/scaling alone, or both together in one verifiable, rollbackable transaction with zero cross-tool config conflicts.
- Legacy positional CLI invocations (`preview '#22C55E'`) and pre-`v21` Plans are retired and must be recreated via the new named CLI options; existing transactions continue rolling back from their own snapshots.
- Signed-in Chrome users keep full control over their Google Account sync toggles; when cloud `account_values` conflict with local preferences, `Verify` reports the conflict clearly instead of silently toggling sync off.
