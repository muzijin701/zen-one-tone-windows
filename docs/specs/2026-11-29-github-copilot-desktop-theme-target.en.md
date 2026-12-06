# Windows GitHub Copilot desktop app theme Target development spec

[简体中文](2026-11-29-github-copilot-desktop-theme-target.md)

## Problem Statement

The GitHub Copilot desktop app on Windows (`github.exe`, `github/app` v1.5.0, built on Tauri + WebView2) compiles 59 built-in dual-mode presets directly into the application bundle; it provides no external custom palette/hex injection interface and does not dynamically consume an arbitrary `Seed Color`. Meanwhile, its theme settings (`theme-settings-v2` and `native-first-paint-theme-v1`) live in the `app_state` table of `~/.copilot/data.db` alongside core user data such as sessions, workspaces, and accounts, and are locked by `github.exe` at runtime and flushed back on exit.

An independent Adapter is therefore required that strictly enforces One-Tone's boundaries—never modifying the binary package, never replacing `data.db` wholesale, keeping Preview/Verify read-only, and guarding against live-process overwrites—to harmonize its appearance as closely as possible without disturbing personal accessibility preferences or session data.

## Solution

Add an independent `github-copilot` Target (included in the default 10-Target list; excluding GitHub Copilot CLI, while the VS Code Copilot Chat extension remains covered by the `vscode` Target), integrating via **Preset-matched theme** and field-level SQLite transactional reads/writes:

- **Preview:** Strictly read-only; resolves `data.db` by deterministic precedence, validates the `app_state` table and `theme-settings-v2` schema (`version == 6`), selects the perceptually closest preset in OKLCH space from the 59 verified built-in dual-mode presets, and freezes `data_db_path`, `schema_version`, `preset_name`, `preset_score`, `preset_catalog_version`, `light_bg`, and `dark_bg` into the Plan Hash.
- **Apply:** Before writing, runs `Managed process shutdown` (gracefully closes `github.exe` waiting up to 3 seconds, then forcefully terminates on timeout, without automatic relaunch) and the two-stage fail-closed `Live-process write guard` (at entry and immediately before commit); after verifying `snapshot_state_sha256`, updates only `themeName`, `mode = "system"`, `terminalMode = "system"` inside `theme-settings-v2.state` and `native-first-paint-theme-v1` inside a SQLite `BEGIN IMMEDIATE` transaction (safely initializing a valid `version: 6` row if missing). Because the match approximates the `Seed Color`, returns `partial` (`preset_approximated = True`).
- **Verify:** Strictly read-only (`?mode=ro` URI, zero WAL/SHM writes, never touches running processes); verifies `themeName`, `mode = "system"`, `terminalMode = "system"`, and valid `native-first-paint-theme-v1` inside the frozen `data.db` (switching `AppsUseLightTheme` does not break verification); returns `partial` (`verified = True`, `preset_approximated = True`, `rendering_verification = "untested"`) on match, or `failed` on drift or post-Plan database corruption.
- **Rollback:** After `Managed process shutdown` and `Live-process write guard` verification, performs Snapshot-path-bound field-level restoration inside a SQLite transaction—deleting the `theme-settings-v2` row if originally absent, or restoring only the three keys (`themeName`/`mode`/`terminalMode`) and `native-first-paint-theme-v1` if originally present—fully preserving post-Apply accessibility/font edits and all business tables (such as `sessions` and `workspaces`).

## Implementation Decisions

- **Instance discovery and fail-closed boundaries:**
  1. Path precedence: `ONE_TONE_GITHUB_COPILOT_DATA_DB` > `COPILOT_HOME/data.db` > `%USERPROFILE%\.copilot\data.db`; normalize all paths to absolute paths and reject symlink/junction redirection.
  2. Safely return `skipped` when uninstalled, when `data.db` is missing, or when the `app_state` table is absent (never create a database from scratch).
  3. Fail closed to `skipped` if an existing `theme-settings-v2` row contains invalid JSON or `version != 6` (or `native-first-paint-theme-v1` contains invalid JSON); post-Plan corruption reports `failed` in Verify.
- **OKLCH preset-matching rules:**
  - Use the pinned catalog of 59 dual-mode (`light` + `dark`) presets extracted from `github.exe` v1.5.0 (including `bg` and `ansi.b` accent colors).
  - For low-chroma neutral `Seed Colors` (OKLCH `C < 0.03`), match neutral presets (such as `Monochrome Stone` / `Monochrome`) by lowest combined background/accent chroma.
  - For chromatic `Seed Colors`, compute weighted OKLCH hue distance across `light_bg` (0.25), `dark_bg` (0.30), `light_accent` (0.225), and `dark_accent` (0.225), penalizing low-chroma slots, with deterministic tie-breaking by `(score, preset_name)`.
- **Managed, preserved, and unsupported fields:**
  - Managed: `app_state.theme-settings-v2.state.themeName`, `mode` (`"system"`), `terminalMode` (`"system"`), and `app_state.native-first-paint-theme-v1`.
  - Preserved (`not-applicable`): `highContrast`, `colorMode`, `colorVisionProfile`, `uiFontScale`, `codeFontScale`, `showPointerOnHover`, `recentThemes`, and all unrelated tables/rows.
  - Unsupported (`unsupported`): `custom.seedPalette` (the app does not support arbitrary custom hex/palettes).
- **Policy and inventory revision bumps:**
  - Bump `APPEARANCE_POLICY["revision"]` to `2026-11-29.v13` and `_INVENTORY_VERSION` to `2026-11-29.v7`.

## Testing Decisions

- Construct fixture SQLite `data.db` files inside `tmp_path` (including `app_state` and unrelated business tables like `sessions`) with injected process probes/closers; **never touch real `%USERPROFILE%\.copilot\data.db` or a real `github.exe`**.
- Cover 59-preset catalog integrity, multi-hue OKLCH matching stability, discovery precedence and fail-closed boundaries, `detect -> snapshot -> apply -> verify -> rollback` round-trips for both existing-row and missing-row paths, cross-`AppsUseLightTheme` verify invariance, concurrent tamper `aborted_before_write`, process guards, and end-to-end CLI tests.

## Out of Scope

- GitHub Copilot CLI (`~/.copilot/settings.json`; users can switch to `/settings theme default` to inherit managed Windows Terminal ANSI colors).
- VS Code Copilot Chat extension (already covered by the `vscode` Target).
- Patching `github.exe` binaries, WebView2 `EBWebView` caches, or overriding `highContrast` / font scaling.

## References

- [ADR 0021](../adr/0021-github-copilot-desktop-preset-matched-target.en.md)
- [GLOSSARY.en.md](../../GLOSSARY.en.md)
