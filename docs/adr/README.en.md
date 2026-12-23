# Architecture Decision Records

[简体中文](README.md)

Store durable architecture decisions here as numbered Markdown files, for example `0001-skill-runtime-boundary.en.md`.

Create an ADR when a decision changes a module seam, persistence contract, target support boundary, or distributable package structure. Keep ordinary implementation notes in the relevant architecture or testing document instead.

Each ADR should record:

1. Context
2. Decision
3. Consequences
4. Status

Historical design and implementation notes are not automatically ADRs; promote only durable architectural decisions into this directory.

The accepted decisions about field coverage, the canonical Plan Palette set, user-facing theme coherence, system-mode following, workstation Plugin boundaries and evidence-backed Light text readability are recorded in [0001-theme-field-coverage-and-separation.en.md](0001-theme-field-coverage-and-separation.en.md), [0002-plan-palette-single-source.en.md](0002-plan-palette-single-source.en.md), [0003-user-facing-theme-coherence.en.md](0003-user-facing-theme-coherence.en.md), [0006-mode-coherence-and-system-following.en.md](0006-mode-coherence-and-system-following.en.md), [0007-workstation-plugin-boundaries.en.md](0007-workstation-plugin-boundaries.en.md) and [0008-light-text-evidence-and-readability.en.md](0008-light-text-evidence-and-readability.en.md).

[ADR 0010](0010-evidence-backed-appearance-policy.en.md) records pinned public/registered field intersections, hashed appearance-policy upgrades and independent historical Rollback. It implements the explicit system-following/solid appearance spec without rewriting earlier decision records.

[ADR 0012](0012-single-plugin-package-layout.en.md) records the single-plugin source layout and the boundary of the installable package.

[ADR 0013](0013-cross-agent-plugin-distribution.en.md) records the supported distribution channels and shared Skill package.

[ADR 0014](0014-windows-desktop-wallpaper-mode-matching-and-palette-refinement.en.md) records `IDesktopWallpaper` multi-monitor sync/verification, effective Windows mode matching without a daemon, OKLCH palette hierarchy/ANSI refinement, and the Terminal Light theme fix.

[ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.en.md) records Windows Custom Mode (`SystemUsesLightTheme = 0`, preserving `AppsUseLightTheme`) for native taskbar accent display, app-mode wallpaper matching, real 8-slot RGB0 `AccentPalette` with `>= 3:1` icon contrast, Zen palette layering/border refinement, system-following Windows Terminal with adaptive PSReadLine syntax colors, and cross-target reliability fixes.

[ADR 0016](0016-matlab-desktop-mlsettings-target.en.md) records adding the Windows MATLAB desktop (`matlab`, `>= R2025a`, baselined on `R2026a`) Target via offline atomic `matlab.mlsettings` updates, `Live-process write guard`, field-level Rollback, honest `partial` reporting (no installation bundle modification), and preserving `GraphicsTheme` and feature toggles.

[ADR 0017](0017-mode-independent-single-value-surfaces.en.md) records making all single-value, non-auto-switching outputs (Windows wallpaper, desktop fallback background, `AccentColorInactive`, Shell accents, and Antigravity `hubSurfaceBackgroundColor`) mode-independent OKLCH derivations of `Seed Color`, retiring `Effective Windows mode` so toggling `AppsUseLightTheme` keeps `verify` passing without re-running `sync` or introducing a daemon.

[ADR 0018](0018-chrome-native-preferences-dynamic-theme.en.md) records replacing Chrome's dual Manifest V3 static theme extensions with offline atomic updates to Google Chrome's native `Preferences` (`user_color2` encoded from `Seed Color`, `kTonalSpot`, `color_scheme2 = 0` for system Light/Dark hot-switching), protected by fail-closed `Live-process write guard`, field-level Snapshot/Rollback, single active-Profile freezing, honest Chrome Sync caveats, and bumping `APPEARANCE_POLICY` to `2026-11-24.v10`.

[ADR 0019](0019-managed-process-shutdown-and-reliability.en.md) records adopting default write-phase `Managed process shutdown` (graceful 3s timeout, force termination, no relaunch, fail-closed fallback) for `chrome` and `matlab`, expanding Chrome cleanup to New Tab Page custom background keys, fixing `_sync()` skipped-target verification and Windows read-only wallpaper rollback, freezing `chatgpt-app` instances, upgrading `antigravity`/`chatgpt-app`/VS Code family rollbacks to atomic/field-level, adding comment-preserving JSONC patching with safe fallback, optimizing dual-mode palette generation, and bumping `APPEARANCE_POLICY` to `2026-11-25.v11`.

[ADR 0020](0020-chrome-theme-sync-isolation.en.md) records automatic conditional `Chrome theme sync isolation` (`sync.keep_everything_synced = false` with standard syncable types preserved, `sync.themes = false`, `sync.data_type_status_for_sync_to_signin.themes = false`, mandatory removal of `browser.theme.saved_local_theme`, strict `Verify` drift detection, field-level `Rollback`, keeping non-synced profiles untouched and `Secure Preferences`/`Sync Data`/`account_values` unmodified), bumping `APPEARANCE_POLICY` to `2026-11-25.v12` and `_INVENTORY_VERSION` to `2026-11-25.v6`.

[ADR 0021](0021-github-copilot-desktop-preset-matched-target.en.md) records adding the Windows GitHub Copilot desktop app (`github-copilot`, baselined on `v1.5.0`) Target via `Preset-matched theme` (deterministic OKLCH matching over 59 bundled dual-mode presets), `Managed process shutdown` + fail-closed `Live-process write guard` over `github.exe`, SQLite `app_state` row/field-level `Apply` & `Rollback` in `data.db`, honest `partial` (`preset_approximated`) reporting, and bumping `APPEARANCE_POLICY` to `2026-11-29.v13` and `_INVENTORY_VERSION` to `2026-11-29.v7`.

[ADR 0022](0022-deepseek-harness-theme-bundle.en.md) records the startup-loaded theme bundle, confirmed Apply installation, managed shutdown, and system appearance for official DeepSeek Harness on Windows. It is included in default sync.

[ADR 0023](0023-centralize-plugin-distribution.en.md) records distribution through a shared public Marketplace, the transition for existing installs, and bundled personal branding.

[ADR 0024](0024-bind-theme-compatibility-to-plan.en.md) records the accepted design for Plan-bound Chrome sync isolation and version-bound GitHub Copilot theme updates and rollback. The verified Copilot Apply baseline is v7.

[ADR 0025](0025-isolate-chrome-theme-sync-for-primary-account.en.md) records per-account Chrome theme sync isolation for the primary account, per-account rollback, and restart acceptance requirements.

[ADR 0026](0026-verify-antigravity-hub-background-cache.en.md) records Antigravity Hub startup background cache write-back behavior and verification rules.

[ADR 0027](0027-continuous-seed-color-palette.en.md) records continuous full-sRGB palette rules, per-target acceptance boundaries, and compatibility cutover from legacy Plans and Snapshots.

[ADR 0028](0028-decoupled-typography-and-non-admin-scaling.en.md) records decoupled typography and non-admin display scaling, the symmetric named CLI, all-11-target typography/scaling boundaries, removal of `cursor`, and the local-only Chrome sync policy (superseding automatic sync-toggle mutation in ADR 0020/0025).

[ADR 0029](0029-oklch-tonal-ramp-dual-mode-palette.en.md) records the pure OKLCH visibly tinted tonal ramp dual-mode palette engine (`oklch-tonal-ramp-v4-tinted`), clear Light/Dark surface identity, moderately lifted natural accents, removal of legacy HLS blue-tinted text, pure-green `success` clamping (no cyan drift), binary-search solving, and switching user-facing example green to CSS standard green `#008000`.

[ADR 0030](0030-transaction-scope-and-display-binding.en.md) records the frozen display selection, field-level recovery checks and reversible Harness bundle upgrade.
