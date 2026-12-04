# Architecture Decision Records

Store durable architecture decisions here as numbered Markdown files, for example 0001-skill-runtime-boundary.md.

Create an ADR when a decision changes a module seam, persistence contract, target support boundary, or distributable package structure. Keep ordinary implementation notes in the relevant architecture or testing document instead.

Each ADR should record:

1. Context
2. Decision
3. Consequences
4. Status

Historical design and implementation notes are not automatically ADRs; promote only durable architectural decisions into this directory.

The accepted decisions about field coverage, the canonical Plan Palette set, user-facing theme coherence, system-mode following, workstation Plugin boundaries and evidence-backed Light text readability are recorded in 0001-theme-field-coverage-and-separation.md, 0002-plan-palette-single-source.md, 0003-user-facing-theme-coherence.md, 0006-mode-coherence-and-system-following.md, 0007-workstation-plugin-boundaries.md and 0008-light-text-evidence-and-readability.md.

[ADR 0010](0010-evidence-backed-appearance-policy.md) records pinned public/registered field intersections, hashed appearance-policy upgrades and independent historical Rollback. It implements the explicit system-following/solid appearance spec without rewriting earlier decision records.

[ADR 0012](0012-single-plugin-package-layout.md) records the single-plugin source layout and the boundary of the installable package.

[ADR 0013](0013-cross-agent-plugin-distribution.md) records the supported distribution channels and shared Skill package.

[ADR 0014](0014-windows-desktop-wallpaper-mode-matching-and-palette-refinement.md) records `IDesktopWallpaper` multi-monitor sync/verification, effective Windows mode matching without a daemon, OKLCH palette hierarchy/ANSI refinement, and the Terminal Light theme fix.

[ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.md) records Windows Custom Mode (`SystemUsesLightTheme = 0`, preserving `AppsUseLightTheme`) for native taskbar accent display, app-mode wallpaper matching, real 8-slot RGB0 `AccentPalette` with `>= 3:1` icon contrast, Zen palette layering/border refinement, system-following Windows Terminal with adaptive PSReadLine syntax colors, and cross-target reliability fixes.

[ADR 0016](0016-matlab-desktop-mlsettings-target.md) records adding the Windows MATLAB desktop (`matlab`, `>= R2025a`, baselined on `R2026a`) Target via offline atomic `matlab.mlsettings` updates, `Live-process write guard`, field-level Rollback, honest `partial` reporting (no installation bundle modification), and preserving `GraphicsTheme` and feature toggles.

[ADR 0017](0017-mode-independent-single-value-surfaces.md) records making all single-value, non-auto-switching outputs (Windows wallpaper, desktop fallback background, `AccentColorInactive`, Shell accents, and Antigravity `hubSurfaceBackgroundColor`) mode-independent OKLCH derivations of `Seed Color`, retiring `Effective Windows mode` so toggling `AppsUseLightTheme` keeps `verify` passing without re-running `sync` or introducing a daemon.

[ADR 0018](0018-chrome-native-preferences-dynamic-theme.md) records replacing Chrome's dual Manifest V3 static theme extensions with offline atomic updates to Google Chrome's native `Preferences` (`user_color2` encoded from `Seed Color`, `kTonalSpot`, `color_scheme2 = 0` for system Light/Dark hot-switching), protected by fail-closed `Live-process write guard`, field-level Snapshot/Rollback, single active-Profile freezing, honest Chrome Sync caveats, and bumping `APPEARANCE_POLICY` to `2026-11-24.v10`.

[ADR 0019](0019-managed-process-shutdown-and-reliability.md) records adopting default write-phase `Managed process shutdown` (graceful 3s timeout, force termination, no relaunch, fail-closed fallback) for `chrome` and `matlab`, expanding Chrome cleanup to New Tab Page custom background keys, fixing `_sync()` skipped-target verification and Windows read-only wallpaper rollback, freezing `chatgpt-app` instances, upgrading `antigravity`/`chatgpt-app`/VS Code family rollbacks to atomic/field-level, adding comment-preserving JSONC patching with safe fallback, optimizing dual-mode palette generation, and bumping `APPEARANCE_POLICY` to `2026-11-25.v11`.

[ADR 0020](0020-chrome-theme-sync-isolation.md) records automatic conditional `Chrome theme sync isolation` (`sync.keep_everything_synced = false` with standard syncable types preserved, `sync.themes = false`, `sync.data_type_status_for_sync_to_signin.themes = false`, mandatory removal of `browser.theme.saved_local_theme`, strict `Verify` drift detection, field-level `Rollback`, keeping non-synced profiles untouched and `Secure Preferences`/`Sync Data`/`account_values` unmodified), bumping `APPEARANCE_POLICY` to `2026-11-25.v12` and `_INVENTORY_VERSION` to `2026-11-25.v6`.

[ADR 0021](0021-github-copilot-desktop-preset-matched-target.md) records adding the Windows GitHub Copilot desktop app (`github-copilot`, baselined on `v1.5.0`) Target via `Preset-matched theme` (deterministic OKLCH matching over 59 bundled dual-mode presets), `Managed process shutdown` + fail-closed `Live-process write guard` over `github.exe`, SQLite `app_state` row/field-level `Apply` & `Rollback` in `data.db`, honest `partial` (`preset_approximated`) reporting, and bumping `APPEARANCE_POLICY` to `2026-11-29.v13` and `_INVENTORY_VERSION` to `2026-11-29.v7`.

[ADR 0022](0022-deepseek-harness-theme-bundle.md) records the startup-loaded theme bundle, confirmed Apply installation, managed shutdown, and system appearance for official DeepSeek Harness on Windows. It is included in default sync.

[ADR 0023](0023-centralize-plugin-distribution.md) records distribution through a shared public Marketplace, the transition for existing installs, and bundled personal branding.

[ADR 0024](0024-bind-theme-compatibility-to-plan.md) records the accepted design for Plan-bound Chrome sync isolation and version-bound GitHub Copilot theme updates and rollback. The verified Copilot Apply baseline is v7.

[ADR 0025](0025-isolate-chrome-theme-sync-for-primary-account.md) 记录 Chrome 主账号的主题同步隔离、按账号回滚和重启验收要求。

[ADR 0026](0026-verify-antigravity-hub-background-cache.md) 记录 Antigravity Hub 启动背景缓存的回写行为与校验规则。

[ADR 0027](0027-continuous-seed-color-palette.md) 记录全 sRGB 连续配色、目标验收边界及旧 Plan／快照的兼容性切断。
