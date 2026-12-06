# Windows MATLAB desktop theme Target development spec

[简体中文](2026-11-22-matlab-desktop-theme-target.md)

## Problem Statement

Modern Windows MATLAB (`>= R2025a` Web desktop architecture) supports native `Light` / `Dark` / `System` themes and per-mode content/syntax colors, yet is not yet in One-Tone's supported Target matrix. After users unify themes across Windows, Terminal, editors, and other desktop clients, MATLAB's Editor, Command Window, and Workspace remain on default colors.

At the same time, MATLAB's desktop chrome (Toolstrip, top header, sidebars) is baked into installation-bundled `themes.json`, Windows CLI `-batch` forbids modifying settings, and a running `MATLAB.exe` flushes its in-memory settings tree on exit, overwriting external edits to `matlab.mlsettings`. An independent Adapter is therefore needed that strictly enforces One-Tone's read-only Preview/Verify, no-install-dir-edits, live-process overwrite guard, and field-level rollback contracts.

## Solution

Add an independent `matlab` Target (included in the default 9-Target list) for verified `>= R2025a` (initial empirically verified baseline `R2026a`) Windows MATLAB desktop installations, performing atomic reads and writes directly on the user's `matlab.mlsettings` (OPC ZIP) archive:

- **Preview:** Strictly read-only; deterministically resolves and freezes one `Active Target instance` (Release, settings path, schema validation result) into the Plan Hash.
- **Apply:** Runs the `Live-process write guard` first; once no running `MATLAB.exe` is confirmed, takes a Snapshot (full `.mlsettings` backup + original presence and values of managed fields), then atomically writes `MATLABTheme = "System"`, dual-mode `DesktopColors` / `SyntaxHighlightingColors` (including `HighlightCurrentLineColor` and `LineColor`), and synchronized Light scalar RGB keys, updating `metadata/filesystemManifest.xml`.
- **Verify:** Strictly read-only; verifies every managed field, JSON entry, Light scalar RGB key, and `filesystemManifest.xml` inside `matlab.mlsettings`; because window chrome cannot be edited, passing verification always reports `partial` and `rendering_verification = untested`.
- **Rollback:** Runs the `Live-process write guard` first (failing and blocking immediately if MATLAB is running); when safe, performs **field-level restoration** directly on the current `matlab.mlsettings` (restoring prior values and deleting originally absent keys/files/manifest entries) while preserving post-Apply layout changes and recent-file history.

## Implementation Decisions

- **Default Target and release/schema boundaries:**
  - Add `matlab` to the default Target list; missing installations, legacy Java desktops (`<= R2024b`), uninitialized profiles lacking `matlab.mlsettings`, or archives with `fsroot/schema.json != "com.mathworks/settings/jsonschema/1-1-0"` or missing valid OPC manifests are safely `skipped`.
  - Explicitly label as **verified runtime schema** (`matlab-mlsettings-v1`, empirically verified baseline `R2026a`), never pretending it is a MathWorks public file-format commitment.
- **Instance discovery precedence (frozen into Plan):**
  1. Explicit overrides: `ONE_TONE_MATLAB_SETTINGS` (pointing directly to `matlab.mlsettings`) or `MATLAB_PREFDIR` (directory containing `matlab.mlsettings`);
  2. Registry `HKLM\SOFTWARE\MathWorks\MATLAB\*` (reading `MATLABROOT` and `<MATLABROOT>\VersionInfo.xml`) combined with `%APPDATA%\MathWorks\MATLAB\R20*`, selecting the newest release `>= R2025a` with a valid `matlab.mlsettings` (whose internal `release` matches the directory/registry release);
  3. Normalize all frozen paths to absolute paths; any Plan containing `matlab` must include a frozen `target_instances["matlab"]` (`load_plan()` rejects missing entries and CLI `build_target_adapters()` never falls back to live discovery); runtime verifies unredirected absolute paths (rejecting symlink/junction redirection) and target `release` match, never fabricating a new `matlab.mlsettings` file.
- **Managed fields, contrast guarantees, and preserved/unsupported items:**
  - `matlab.appearance.MATLABTheme` → `"System"`.
  - `matlab.colors.DesktopColors` (`light` / `dark` JSON): `BackgroundColor` (`surface`), `ForegroundColor` (`foreground`, `>= 7:1` on both `BackgroundColor` and `HighlightCurrentLineColor`).
  - `matlab.colors.SyntaxHighlightingColors` (`light` / `dark` JSON, 19 items): `CodeColor`, `NormalColor`, `KeywordColor`, `CommentColor`, `StringColor`, `UnterminatedStringColor`, `SystemCommandColor`, `ValidationSectionColor`, `SyntaxErrorColor`, `ErrorColor`, `WarningColor`, `HyperlinkColor`, `CodeAnalyzerWarningColor`, `CodeAnalyzerInfoColor`, `AutofixHighlightColor`, `VariableHighlightColor`, `VariablesWithSharedScopeColor`, `HighlightCurrentLineColor`, `LineColor`; all syntax/command/Code Analyzer text colors achieve `>= 4.5:1` across all four backgrounds (`BackgroundColor`, `HighlightCurrentLineColor`, `AutofixHighlightColor`, `VariableHighlightColor`).
  - Synchronized Light scalar RGB keys (`int32 [1,3]`): `matlab.colors.*` (7 items), `matlab.colors.commandwindow.*` (3 items), `matlab.colors.programmingtools.*` (5 items), `matlab.editor.displaysettings.HighlightCurrentLineColor`, `matlab.editor.displaysettings.linelimit.LineColor` (sharing the same contrast-verified Light color set as the Light JSON).
  - **Single-read and strict validation:** Each operation reads `matlab.mlsettings` bytes once and validates/builds in memory; `Apply` checks that the current input matches the transaction Snapshot's `snapshot_sha256`, and before `os.replace` completes the final process enumeration and then re-verifies unredirected path and on-disk byte identity (blocking concurrent tampering between Snapshot and Apply as well as during final enumeration). Strictly validate ZIP member uniqueness (rejecting duplicate member names), `<release>` in `mwcorePropertiesReleaseInfo.xml` (rejecting invalid/empty values without folder-name fallback), `filesystemManifest.xml` (root tag, child attributes, uniqueness, target existence), and every existing managed `settings.json` group shape (strict boolean `hasValue`, scalar/vector `isVector` flag, and value encoding); corrupt archives fail closed without overwrite, post-Plan corruption of a locked valid instance causes `Verify` to report `failed` (not `skipped`), and every managed entry must have `hasValue = true` and matching `isVector`.
  - **Preserved items:** `matlab.appearance.figure.GraphicsTheme`, font settings, all feature toggles (`HighlightCurrentLine`, `ShowLine`, `HighlightAutofixes`, `AutomaticallyHighlightVariables`, `ShowVariablesWithSharedScope`), and all unrelated setting keys.
  - **Unsupported items:** Window chrome (Toolstrip, top Header, sidebars, tabs from bundled `themes.json`), fixed as `unsupported` with no edits to installation directories.
- **`Live-process write guard` and idempotent rollback semantics:**
  - Detect `MATLAB.exe` via read-only Win32 ctypes process enumeration with explicit prototypes (injectable in tests); check once at entry and again after writing the temp ZIP immediately before `os.replace` (followed by path and byte re-verification). `Process32NextW` must terminate with `ERROR_NO_MORE_FILES` (error code `0` or any other enumeration error fails closed, blocking writes and cleaning up the temp file).
  - Apply encountering a running or unknown-state MATLAB returns `skipped` (`changed = false` with close guidance); Apply aborting before write due to validation or concurrent change returns `failed` (`changed = false`, `aborted_before_write = true`). The transaction engine distinguishes pre-write aborts from post-write failures and skips `auto_rollback` for unwritten targets (preventing compensation from overwriting concurrent edits); Rollback encountering running or unknown-state MATLAB returns `failed` (never silently succeeding).
  - During multi-target Rollback, targets that never wrote changes in the original transaction (including `skipped` and `aborted_before_write`) and targets already verified as restored are marked `skipped` (retrying rollback never overwrites newer user edits on already-restored targets; if no target has pending rollback changes, overall status is `FAILED`); `latest_transaction_id()` skips zero-change or fully auto-compensated failed transactions so `rollback --latest` is never blocked.
  - Preview and Verify are never blocked by running processes and remain strictly read-only.
- **Snapshot-path-bound subkey/field-level Rollback and atomic writes:**
  - Writes use a same-directory temp `.mlsettings.tmp` + `os.replace`.
  - Rollback uses the absolute `settings_path` recorded in the Snapshot (rejecting symlink/junction-redirected snapshot paths, mismatched adapter paths, or metadata conflicts with `failed` and zero writes), restoring only Snapshot-recorded managed keys and managed subkeys inside `DesktopColors` / `SyntaxHighlightingColors` (upgrading legacy snapshots lacking `kind`/`modes` to subkey-level restoration) while preserving post-Apply unrelated settings and unmanaged table colors.
- **Appearance policy upgrade:**
  - Record MATLAB theme and contrast-floor policies in `APPEARANCE_POLICY` and bump revision to `2026-11-22.v8`; older Plans (including `v7`) require a fresh Preview while historical transaction Rollback stays independent.

## Testing Decisions

- Construct OPC ZIP `matlab.mlsettings` fixtures and inject instance/process-detection backends throughout; **default tests never launch MATLAB and never touch real `%APPDATA%\MathWorks\MATLAB`**.
- Unit and integration tests cover:
  - Instance discovery precedence (explicit path, `MATLAB_PREFDIR`, newest `>= R2025a` across multiple releases, safe `skipped` for `<= R2024b` and uninitialized/corrupt archives);
  - Read-only Preview generating complete `field_capabilities` / `field_inventory` / `target_instances`;
  - Apply writing all dual-mode JSON and Light scalar RGB keys, updating `metadata/filesystemManifest.xml`, preserving `GraphicsTheme`, toggles, and unrelated keys, and reporting `partial`;
  - Read-only Verify (full match reports `partial`; tampering with any managed key/manifest reports `failed`);
  - `Live-process write guard` (Apply reports `skipped` without disk writes while running; Rollback reports `failed` without disk writes);
  - Field-level Rollback (precisely restoring prior values and original absence while preserving post-Apply edits such as `RecentFileList`, confirmed by post-Rollback Verify/readback);
  - End-to-end CLI `preview` / `apply` / `verify` / `rollback`, `uv run pytest`, `one-tone --help`, and `git diff --check`.

## Out of Scope

- MATLAB R2024b and earlier legacy Java Swing desktops (`matlab.prf`).
- Editing MATLAB installation directories or bundled `toolbox/matlab/ui_themes/resources/themes.json`.
- Modifying `Figure Theme` (`GraphicsTheme`), plot palettes, fonts, or editor feature toggles.
- Automatically launching, restarting, or forcibly killing `MATLAB.exe` processes.
- Generating or invoking `.p` import scripts from `matlab-color-theme-extensions`.
- Automated real GUI screenshot/visual-contrast acceptance (reports `rendering_verification = untested`).

## References

- [ADR 0016](../adr/0016-matlab-desktop-mlsettings-target.en.md)
- [Windows MATLAB desktop theme support evaluation](../matlab-theme-support-evidence.en.md)
- [GLOSSARY.en.md](../../GLOSSARY.en.md)
