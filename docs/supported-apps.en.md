# Supported Apps and Limits

[简体中文](supported-apps.md) · [Back to the user guide](../README.en.md)

`zen-one-tone-windows` supports **Windows 10 22H2+ (build >= 19045)** and **Windows 11 22H2+ (build >= 22621)** across the 11 default targets below. Color theming, typography, and non-admin display scaling are independent; unspecified dimensions stay untouched.

| Target | Color theming | Fonts / sizes / scaling | Notes and limits |
| --- | --- | --- | --- |
| Windows | Multi-monitor wallpaper, taskbar & Start accent, title bars, transparency toggle | Non-admin accessibility text scale (`100%–225%`) and live per-monitor DPI scaling | Never modifies admin system font registry keys; color theming disables transparency effects |
| Windows Terminal | Light/Dark color schemes, cursor, selection, window/tab styling, and optional `pwsh` prediction colors | Default monospace font face and size (`profiles.defaults.font`) | Preserves per-profile font overrides, padding, and keybindings; supports MSIX Store version detection |
| VS Code | Workbench UI, syntax highlighting, and common language colors | Editor/terminal fonts plus code, debug, Markdown preview, and SCM input sizes | Supports standard and Scoop portable installs; typography-only Plans do not touch VSIX extensions |
| TRAE | Public workbench UI and syntax colors | Same 7 font and size settings as VS Code | Proprietary AI panels cannot be themed (`partial` for color, `ok` for typography-only) |
| Antigravity IDE | Workbench UI and dual-mode theme extension | Same 7 font and size settings as VS Code | Proprietary AI panels cannot be themed (`partial` for color, `ok` for typography-only) |
| Antigravity | Desktop Light/Dark theme seeds and startup surface color | Built-in 3-choice discrete font preset (`system` / `inter` / `google-sans`) and font size | Arbitrary font family names are unsupported; font size syncs across `config.json` and `app_storage.json` |
| ChatGPT App | Desktop Light/Dark theme and accent color | Dual-mode `ui`/`code` font families plus sans/pages/code font sizes (`11–24`) | Requires a manual restart; sidebar transparency and embedded terminal are unsupported |
| Google Chrome | Native dynamic theme on the active profile, clearing custom New Tab backgrounds | `standard`/`sansserif`/`serif`/`fixed` (`Zyyy` + `Hans` global coverage) and default/fixed font sizes | **Closes running Chrome before writing** (does not reopen it); **never mutates Chrome cloud sync toggles** and reports `account_values` cloud conflicts during verification |
| MATLAB (`>= R2025a`) | Desktop Light/Dark colors and syntax highlighting | `matlab.fonts.codefont` Name and Size (preserving `Style`) | **Closes running MATLAB before writing**; Toolstrip/sidebar chrome remains unchanged (`partial` for color); `R2024b` and older are skipped safely |
| GitHub Copilot desktop | Standalone desktop app theme (closest match among 59 built-in dual-mode presets) | `uiFontScale` and `codeFontScale` percentage scaling (explicit or `16px = 100%` mapped) | **Closes running Copilot desktop before writing**; supports v1.6.0 & v1.8.0 state keys and Scoop junctions; arbitrary font families unsupported |
| DeepSeek Harness | Official Windows desktop (`0.2.2-rc.5` / `0.3.0-rc.4`) theme bundle | Injects verified UI/code/terminal font family and size CSS tokens via the same bundle | **Closes running app before writing**; loads automatically on next launch |

## Good to know

- **Save your work first**: Chrome, MATLAB, GitHub Copilot desktop, and DeepSeek Harness may be closed when applying or rolling back changes. The tool does not reopen them.
- **Status meanings**: `ok` means all managed settings were applied; `partial` means some areas remain untouched due to app limits or approximation; `failed` means the target failed and rolled back automatically; `skipped` means the app was not found, its version is unsupported, or no requested dimension applies.
- **Restore before uninstalling**: Run `rollback --latest` via your agent before uninstalling if you want to return to your previous appearance.
