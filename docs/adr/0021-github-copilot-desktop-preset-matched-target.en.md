# ADR 0021: GitHub Copilot desktop app (`github-copilot`) Target via OKLCH preset matching and SQLite `app_state` field-level updates

[简体中文](0021-github-copilot-desktop-preset-matched-target.md)

## Status

Accepted — 2026-11-29; extends [ADR 0006](0006-mode-coherence-and-system-following.en.md), [ADR 0010](0010-evidence-backed-appearance-policy.en.md), and [ADR 0019](0019-managed-process-shutdown-and-reliability.en.md).

See [ADR 0024](0024-bind-theme-compatibility-to-plan.en.md) for the compatibility revision and current implementation status.

## Context

Inspecting the official Windows GitHub Copilot desktop app (`github.exe`, `github/app` v1.5.0, Tauri + WebView2) and its local persistence established four empirical facts:

1. **Fixed 59-preset dual-mode catalog; no external custom palette API**:
   - The Tauri frontend bundles 59 named color presets (from `A cup of coffee` and `GitHub` to `Django Reborn Again`, `Blue Dolphin`, `Tokyo Night`, `Monokai Pro Spectrum`, `Monochrome Stone`, etc.). Every one of the 59 presets defines both `light` and `dark` variants (`bg`, `fg`, `ansi`, `ansiBright`), and `AppearanceSettingsView` drives UI surfaces and focus colors from `bg` + `ansi.b` while resolving `mode = "system"` and `terminalMode = "system"` via `(prefers-color-scheme: dark)`.
   - Unknown `themeName` values fall back silently to `GitHub`; there is no external theme directory, CSS injection hook, or dynamic Seed Color endpoint without patching the signed `github.exe` binary.
2. **Theme state shares `~/.copilot/data.db` with live session/account data**:
   - Theme preferences persist in SQLite table `app_state` under `key = 'theme-settings-v2'` (`version: 6` JSON wrapper containing `state.themeName`, `state.mode`, `state.terminalMode`, plus accessibility and font-scale preferences such as `highContrast`, `colorMode`, `colorVisionProfile`, `uiFontScale`, `codeFontScale`, `showPointerOnHover`, and `recentThemes`) and `key = 'native-first-paint-theme-v1'` (`{"mode","tone","color"}` used for native window background paint before WebView hydration).
   - `data.db` also holds active workspace, session, account, and automation tables, and `github.exe` holds `app-owner.lock` while running and writes state back on exit.
3. **Sibling GitHub Copilot surfaces have distinct boundaries**:
   - VS Code Copilot Chat already inherits One-Tone's `vscode` Workbench theme (`chat.*`).
   - GitHub Copilot CLI (`~/.copilot/settings.json`) only exposes 5 built-in presets (`default`, `github`, `dim`, `high-contrast`, `colorblind`), where `default` follows the terminal's ANSI-16 colors; consistent with `chatgpt-app` excluding Codex CLI, One-Tone does not manage CLI tools as separate Targets.

## Decision

1. **Add `github-copilot` as a default `Preset-matched theme` Target (desktop app only)**:
   - Include `github-copilot` in `DEFAULT_TARGETS` (expanding from 9 to 10). Uninstalled machines, missing `data.db`, missing `app_state` table, corrupted JSON, or unknown schema (`theme-settings-v2.version != 6`) fail closed and report `skipped` (never creating a blank database or patching `github.exe`).
   - When `data.db` and `app_state` exist without a `theme-settings-v2` row (freshly initialized install before opening Appearance settings), `Apply` safely inserts a valid `version: 6` row and `Rollback` deletes it back to absent.
2. **Deterministic OKLCH preset matching frozen in `Plan`**:
   - During `create_plan()`, select the visually closest preset from the verified 59-preset v1.5.0 catalog in OKLCH space: low-chroma neutral seeds (`C < 0.03`) prefer minimal combined background/accent chroma (`Monochrome Stone` / `Monochrome`), while chromatic seeds score hue alignment across `light_bg`, `dark_bg`, `light_accent` (`ansi.b`), and `dark_accent` (`ansi.b`) with an achromatic penalty so tinted presets win for chromatic seeds.
   - Freeze `data_db_path`, `schema_version = 6`, `preset_name`, `preset_score`, `preset_catalog_version`, `light_bg`, and `dark_bg` in `target_instances["github-copilot"]` under the Plan Hash. `load_plan()` requires the frozen `github-copilot` instance, absolute `data_db_path`, valid `schema_version == 6`, and a known `preset_name` without falling back to live discovery.
3. **SQLite transaction-scoped field-level Apply & Rollback under `Managed process shutdown` + `Live-process write guard`**:
   - `Preview` and `Verify` remain strictly read-only (`sqlite3` `?mode=ro` URI, never spawning or killing `github.exe` and never creating WAL/SHM side effects).
   - Write operations (`sync` / `apply` / `rollback`) execute `Managed process shutdown` on `github.exe` (graceful 3s timeout, forceful fallback, no auto-relaunch) and verify via fail-closed `Live-process write guard` both before opening the write transaction and inside `BEGIN IMMEDIATE` before `COMMIT`, alongside unredirected-path and pre-write snapshot digest checks (`snapshot_state_sha256` over the two `app_state` rows).
   - **Never replace `data.db` as a whole file**. Update only `state.themeName`, `state.mode = "system"`, `state.terminalMode = "system"`, and `native-first-paint-theme-v1` inside `BEGIN IMMEDIATE`, preserving `highContrast`, `colorMode`, `colorVisionProfile`, `uiFontScale`, `codeFontScale`, `showPointerOnHover`, `recentThemes`, and all unrelated tables.
   - `Rollback` restores only the 3 managed keys inside `theme-settings-v2` (or deletes the row if originally absent) and restores `native-first-paint-theme-v1`, preserving post-Apply accessibility/font/session edits.
4. **Honest `partial` reporting (`preset_approximated`) and policy bump (`2026-11-29.v13` / `2026-11-29.v7`)**:
   - Record `custom.seedPalette` as `unsupported` in `FIELD_INVENTORY["github-copilot"]`. Because the app approximates the `Seed Color` using a fixed built-in preset, `Apply` and `Verify` report `status = "partial"` with `preset_approximated = True`, `matched_preset`, and `rendering_verification = "untested"`.
   - `Verify` remains invariant across `AppsUseLightTheme` Light/Dark toggles (checking `mode == "system"`, `terminalMode == "system"`, `themeName == preset_name`, and valid `native-first-paint-theme-v1` structure) and reports `failed` if the locked DB is missing, redirected, corrupted, or drifted.
   - Bump `APPEARANCE_POLICY["revision"]` to `"2026-11-29.v13"` and `_INVENTORY_VERSION` to `"2026-11-29.v7"`.

## Consequences

- GitHub Copilot desktop users gain deterministic, system-following Light/Dark theme coordination alongside the other 9 Targets without risking session/workspace database corruption or breaking signed binaries.
- Users get an honest `partial` (`preset_approximated`) status and exact matched preset name rather than claiming pixel-exact Seed Color fidelity.
- Older `v12` and earlier Plans require fresh `Preview`, while historical Transaction Rollback remains independent.

## Rejected Alternatives

- **Skipping GitHub Copilot desktop completely until upstream custom palettes ship**: rejected by the user in favor of deterministic preset matching within One-Tone's non-invasive safety boundary.
- **Patching `github.exe` or WebView2 assets to inject custom CSS/palettes**: rejected because it tampers with signed application binaries and breaks on every update.
- **Whole-file `data.db` backup/restore on Rollback**: rejected because `data.db` holds active sessions, workspaces, accounts, and automations that would be lost if rolled back wholesale.
- **Managing GitHub Copilot CLI (`~/.copilot/settings.json`) or forcing `highContrast = false`**: rejected to keep CLI tools out of scope (matching Codex CLI) and preserve user accessibility preferences.
