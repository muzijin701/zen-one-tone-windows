# Decoupled Typography, Font Sizing, and Non-Admin Display Scaling Spec

[简体中文](2026-12-23-typography-and-display-scaling.md)

This specification defines the **Typography profile** (font families, font sizes, discrete font presets, and **Non-admin display scaling**), the local-only Chrome sync policy (no sync toggle mutations), complete removal of `cursor` target handling, the redesigned symmetric CLI, and fixes for verified host adapter bugs in `zen-one-tone-windows`. Architectural trade-offs are recorded in [ADR 0028](../adr/0028-decoupled-typography-and-non-admin-scaling.en.md).

## 1. Goals and Boundaries

1. **Decoupled from color**: One `Preview → Apply → Verify → Rollback` transaction workflow supports color-only, typography/scaling-only, and combined Plans. Unspecified dimensions are preserved untouched.
2. **Symmetric named CLI**: `preview` and `sync` accept symmetric named flags (at least `--seed-color` or one typography/scaling option is required):
   - Color: `--seed-color '#RRGGBB'`
   - Fonts and sizes: `--sans-font`, `--mono-font`, `--serif-font`, `--ui-font-size` (CSS `px`, `8–72`), `--code-font-size` (CSS `px`, `8–72`)
   - Windows non-admin scaling: `--windows-text-scale` (`100–225`), `--display-scale` (uniform e.g. `125` or per-monitor `MonitorName=125`, repeatable)
   - Discrete/scale-only overrides: `--antigravity-font` (`system` / `inter` / `google-sans`), `--copilot-ui-scale` (`50–200`), `--copilot-code-scale` (`50–200`)
   - Scope: `--targets` (defaults to all 11 supported targets; removes `cursor` special-casing and active doc references)
3. **No Chrome sync toggle mutations**: Neither color nor typography modifies `sync.themes`, `sync.preferences`, or `sync.selected_types_per_account`. Writes stay local to `Preferences`, while `Verify` detects `account_values` conflicts and reports caveats honestly.
4. **No Windows admin registry hacks**: Never writes `HKLM` `FontSubstitutes` or `FontLink`. Only manages non-admin `HKCU\Software\Microsoft\Accessibility\TextScaleFactor` and active per-monitor DPI scaling.

## 2. Per-Target Field Mapping (All 11 Targets)

| Target | Font family / discrete preset | Font size / scaling | Notes and rollback boundary |
| --- | --- | --- | --- |
| `windows` | Unsupported (non-admin boundary) | `HKCU\Software\Microsoft\Accessibility\TextScaleFactor`; active per-monitor DPI scale (`DisplayConfigGetDeviceInfo(-3)` / `DisplayConfigSetDeviceInfo(-4)`) | Preview freezes each monitor's name, current scale, and allowed scale steps; validates discrete steps with instant apply and per-monitor rollback |
| `chrome` | `webkit.webprefs.fonts.{standard,sansserif}.{Zyyy,Hans}` (`sans_font`), `serif.{Zyyy,Hans}` (`serif_font`), `fixed.{Zyyy,Hans}` (`mono_font`) | `webkit.webprefs.default_font_size` (`ui_font_size`), `default_fixed_font_size` (`code_font_size`) | Managed shutdown, atomic write, field-level rollback (restoring absent/`null` state); never mutates Chrome sync toggles |
| `terminal` | `profiles.defaults.font.face` (`mono_font`) | `profiles.defaults.font.size` (`code_font_size` auto-converted via `px × 0.75` to `pt` at `0.5pt` precision) | Preserves per-profile font overrides and JSONC comments; fixes MSIX `WindowsApps\wt.EXE` version discovery via `Get-AppxPackage` fallback |
| `vscode` / `trae` / `antigravity-ide` | Monospace: `editor`, `terminal.integrated`, `debug.console`, `chat.editor`, `notebook.output`, `editor.inlayHints`, `editor.inlineSuggest`; prose: `markdown.preview`, `scm.input`, `chat`, `notebook.markup` | All 20 public font family and size keys (`code_font_size` for code/monospace, `ui_font_size` for prose) | Comment-preserving JSONC patch + portable directory mirrors; typography-only Plans do not touch VSIX extensions |
| `chatgpt-app` | `desktop.appearanceLightChromeTheme.fonts.{ui,code}` and `desktop.appearanceDarkChromeTheme.fonts.{ui,code}` | `desktop.sansFontSize`, `desktop.pagesFontSize` (`ui_font_size`, `11–24`); `desktop.codeFontSize` (`code_font_size`, `11–24`) | Field-level TOML update and rollback preserving unrelated `[desktop]` and `.fonts` keys |
| `antigravity` | `app_storage.json["jetski.typeface"]` (`system` / `inter` / `google-sans`) | `config.json["userSettings"]["fontSize"]` (int) and `app_storage.json["jetski.fontSize"]` (str) | Keeps both files synchronized; reports font family `unsupported` if only `--sans-font` is given without `--antigravity-font` |
| `matlab` | Global `matlab/fonts/codefont` (`mono_font`) and Live Editor `matlab/fonts/editor/{code,normal}` (`mono_font` / `sans_font`) | Global `codefont.Size` (`1×1 int32` `mwdata`) and Live Editor `editor.{code,normal}.Size` (plain numeric string), auto-converted via `round(px × 0.75)` to `pt` | Preserves `Style` and unrelated groups; maintains `filesystemManifest.xml`; uses managed shutdown and subkey rollback |
| `deepseek-harness` | Injected via `dsh_bundle`: `--dsw-font-family`, `--dsh-font-family-text`, `--dsw-font-mono`, `--dsh-font-family-code`, `--ds-font-family-code`, `--dsh-font-family-terminal` | `--dsh-content-font-size`, `--dsh-content-font-size-secondary`, `--dsh-code-font-size`, `--dsh-terminal-font-size` (10 verified CSS tokens) | Supports verified `0.2.2-rc.5` and `0.3.0-rc.4` (validating `engines.dsh` and bundled plugin CLI); works for color-only, typography-only, or combined Plans |
| `github-copilot` | `user_settings.terminal.fontFamily` (`mono_font`) | `app_state.theme-app-state-v1` `uiFontScale` and `codeFontScale` (v1.8.0+ `user_settings` + `theme-app-state-v1` only; v1.6.0 dropped) | Always auto-applies the closest preset (`partial`); supports explicit scale or `16px = 100%` mapping (clamped `50–200`); canonicalizes `COPILOT_HOME` Scoop junctions |

## 3. Skill Workflow and Acceptance

- Rewrite [SKILL.md](../../plugin/skills/zen-one-tone-windows/SKILL.md) around structured design-tree questioning (frontier questions with recommended defaults, without requiring host popups) and progressive disclosure to `references/targets.md`.
- Cover all 11 targets with fixture-based Preview → Apply → Verify → Rollback tests for color-only, typography-only, combined Plans, field-level rollback preserving post-apply edits, and regressions for the 3 host bugs.
