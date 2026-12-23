# Changelog

[简体中文](CHANGELOG.md)

## v0.3.0 (2026-12-23)

### Breaking changes

- `preview` and `sync` now use symmetric named options (such as `--seed-color '#008000'`, `--sans-font`, `--mono-font`) instead of a positional seed color argument. Upgrading to appearance policy `2026-12-23.v25` retires older Plans; run `preview` again before applying, while existing Transaction Rollbacks remain independent.
- Removed `cursor` special-casing and dropped legacy GitHub Copilot v1.6.0 (`theme-settings-v2`) support in favor of v1.8.0+ (`user_settings` + `theme-app-state-v1`).
- Chrome now performs local-only writes and never mutates cloud sync toggles (`sync.*`); `verify` reports caveats when `account_values` cloud overrides exist. Existing snapshots that touched legacy sync keys still roll back cleanly.

### New features

- Added decoupled typography, font sizing, and non-admin display scaling across all 11 supported targets—apply color only, typography/scaling only, or both in one verifiable, rollbackable Transaction while leaving unspecified dimensions untouched.
- Added non-admin Windows accessibility text scaling (`TextScaleFactor`) and live per-monitor DPI scaling without touching `HKLM` system font registry keys.
- Standardized CSS `px` font-size input with automatic conversion to `pt` for Windows Terminal (`0.5pt` precision) and MATLAB (integer `pt`); expanded coverage to all 20 public VS Code-family font/size keys, MATLAB global and Live Editor fonts, Chrome `Zyyy`/`Hans` web fonts, Antigravity discrete fonts and dual-file font-size sync, 10 DeepSeek Harness CSS typography tokens, and GitHub Copilot `terminal.fontFamily` plus UI/code font scales.

### Improvements and fixes

- Display scaling checks the monitors selected during Preview. High contrast still allows scaling-only requests. Terminal font rollback and Copilot scaling rollback preserve unrelated edits. Missing or damaged recovery manifests stop Rollback. (#23 @muzijin701)
- Harness now loads font and color tokens together. Apply can upgrade a verified `0.1.0` theme bundle to `0.2.0` and Rollback restores the prior bundle. (#23 @muzijin701)
- Rebuilt the dual-mode palette engine as a pure-OKLCH visibly tinted tonal ramp (`oklch-tonal-ramp-v4-tinted`), preserving unmistakable Light/Dark surface identity and natural chroma, gently lifting dark accents without turning neon, removing legacy HLS cool-blue text tinting, keeping green `success` hues free of cyan/teal drift, and accelerating generation via binary search.
- Fixed Windows Terminal MSIX (`WindowsApps\wt.EXE`) version discovery, GitHub Copilot `COPILOT_HOME` Scoop junction canonicalization, and DeepSeek Harness `0.3.0-rc.4` bundle engine compatibility.
- GitHub Copilot desktop now always selects and applies the closest built-in dual-mode preset automatically (`partial`); `scripts/run_one_tone.py` outputs compact JSON by default (`--verbose` for full metadata).

### Documentation and distribution

- Rewrote `SKILL.md` with design-tree questioning and curated color, bilingual font pairing, and size presets; switched the default green example color to CSS standard green `#008000`.
- Updated plugin presentation metadata, `GLOSSARY.md` / `GLOSSARY.en.md`, ADR 0028/0029, specs, and bilingual documentation.

## v0.2.1 (2026-12-06)

### Documentation

- Added the MIT License and bilingual changelogs, paired core and historical documentation in both languages, and consolidated domain terms in `GLOSSARY.en.md`.
- Updated navigation for supported apps and the warning about closing apps (including DeepSeek Harness) before writes. Streamlined the agent collaboration guide.

### Development and distribution

- Completed the bilingual plugin metadata and array-style prompt suggestions, removed personal email metadata, and corrected the root development project name.
- Added documentation link and version checks, Windows CI, and a tag-triggered workflow that builds release notes from both changelogs.

## v0.2.0 (2026-12-05)

### Breaking changes

- The new palette policy retires older Plans and transaction snapshots. Use the previous version to restore an earlier theme before upgrading. After upgrading, run Preview again and apply the new Plan.

### Improvements

- Palette generation is continuous across all sRGB seeds, improving near-neutral stability, body and semantic text contrast, and inline diff readability in editors.
- GitHub Copilot desktop matches presets against both palettes. It keeps the current theme if the closest preset exceeds the tolerance until the user accepts the approximation.
- Added a supported-apps guide covering each Target's capabilities and limits.

## v0.1.3 (2026-12-04)

- Isolated theme sync for Chrome's primary account, preserving other sync settings and restoring the original theme switch on rollback.
- Antigravity Verify accepts the active light or dark Hub background after startup.

## v0.1.2 (2026-11-30)

- Added public Marketplace distribution alongside the Skills CLI and direct Antigravity installation.

## v0.1.1 (2026-11-30)

- First tagged release. Default sync covers Windows, Terminal, editors, ChatGPT, Antigravity, MATLAB, Chrome, GitHub Copilot desktop, and DeepSeek Harness.
- Added managed shutdown before writes and transactional rollback for Chrome, MATLAB, GitHub Copilot desktop, and DeepSeek Harness.

## v0.1.0 (2026-11-18)

- First version recorded in the `zen-one-tone-windows` plugin manifest, without a tag. The Plugin and standalone Skill share a runtime with Preview, Apply, Verify, and Rollback.
