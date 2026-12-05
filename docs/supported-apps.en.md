# Supported Apps and Limits

[简体中文](supported-apps.md) · [Back to the user guide](../README.en.md)

`zen-one-tone-windows` supports **Windows 10 22H2+ (build >= 19045)** and **Windows 11 22H2+ (build >= 22621)**. It syncs the 11 targets below by default. **Cursor is not supported.**

| Target | What is themed | Notes and limits |
| --- | --- | --- |
| Windows | Multi-monitor wallpaper, taskbar & Start accent, title bars, transparency toggle | Disables Windows transparency effects. Turn off "Automatically pick an accent color from my background" if Windows overrides the fixed accent color |
| Windows Terminal | Light/Dark color schemes, cursor, selection, window/tab styling, and optional `pwsh` prediction colors | Preserves fonts, padding, and keybindings; older Terminal versions fall back to a single scheme (`partial`) |
| VS Code | Workbench UI, syntax highlighting, and common language colors | Preserves fonts, cursor shape, and high-contrast preferences; supports standard and Scoop portable installs |
| TRAE | Public workbench UI and syntax colors | Preserves personal settings; proprietary AI UI panels cannot be themed (`partial`) |
| Antigravity IDE | Workbench UI and dual-mode theme extension | Preserves personal settings; proprietary AI panels cannot be themed (`partial`) |
| Antigravity | Desktop Light/Dark theme seeds and startup surface color | Follows the Windows Light/Dark app mode automatically |
| ChatGPT App | Desktop Light/Dark theme and accent color | Requires a manual restart; UI font size, sidebar transparency, and embedded terminal are unsupported |
| Google Chrome | Native dynamic theme on the active profile, clearing custom New Tab backgrounds | **Closes running Chrome before writing** (does not reopen it). Automatically isolates theme sync while keeping bookmarks/passwords syncing |
| MATLAB (`>= R2025a`) | Desktop Light/Dark colors and syntax highlighting | **Closes running MATLAB before writing**. Toolstrip/sidebar areas remain unchanged (`partial`); `R2024b` and older are skipped safely |
| GitHub Copilot desktop | Standalone desktop app theme (closest match among 59 built-in dual-mode presets) | **Closes running Copilot desktop before writing**. Uses closest preset matching (`partial`); does not touch Copilot CLI or the VS Code extension |
| DeepSeek Harness | Official Windows desktop `0.2.2-rc.5` theme bundle | **Closes running app before writing**; loads the theme automatically on next launch |

## Good to know

- **Save your work first**: Chrome, MATLAB, GitHub Copilot desktop, and DeepSeek Harness may be closed when applying or rolling back themes. The tool does not reopen them.
- **Status meanings**: `ok` means all managed settings were applied; `partial` means some areas remain untouched due to app limits; `failed` means the target failed and rolled back automatically; `skipped` means the app was not found or its version is unsupported.
- **Restore before uninstalling**: Run `rollback --latest` via your agent before uninstalling if you want to return to your previous appearance.
