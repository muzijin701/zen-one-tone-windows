# 支持目标与字段边界

默认覆盖下表全部 11 个受支持目标。配色（`--seed-color`）与字体/字号/缩放（`Typography profile`）彼此解耦，未请求的维度保持原样。

| 目标 | 配色范围 | 字体 / 字号 / 缩放范围 | 能力、保留项与写入安全 |
| --- | --- | --- | --- |
| `windows` | Windows 10 22H2+（`>=19045`）/ Windows 11 22H2+（`>=22621`）；多屏壁纸（`IDesktopWallpaper`）、8 槽 RGB0 `AccentPalette`、任务栏/标题栏/DWM、`EnableTransparency=0`、`SystemUsesLightTheme=0`（保留 `AppsUseLightTheme`） | 免管理员 `HKCU\Software\Microsoft\Accessibility\TextScaleFactor`（`100–225%`）与活动显示器实时 DPI 缩放（`DisplayConfigGetDeviceInfo(-3)` / `DisplayConfigSetDeviceInfo(-4)`，按各屏允许档位校验） | 绝不修改 `HKLM` 管理员字体注册表；高对比度开启/未知时跳过配色，仍可单独缩放。按 Preview 冻结的显示器 ID 校验，重名时请指定 ID；自动取色开启时报 `partial`；多屏壁纸与显示缩放逐屏快照和回滚 |
| `terminal` | defaults、所有 Profile 与已有 `unfocusedAppearance`（JSONC 保注释）；配对 `One Tone Light`/`One Tone Dark` 方案与主题；可选 `pwsh`（Core `>=7`）PSReadLine 预测与语法色 | `profiles.defaults.font.face`（`--mono-font`）、`profiles.defaults.font.size`（`--code-font-size` 自动按 `px × 0.75` 换算为 `pt`，保留 `0.5pt` 精度） | 兼容 MSIX `WindowsApps\wt.EXE` 版本探测（回退 `Get-AppxPackage`）；保留单 Profile 字体覆盖、字体粗细/连字/padding 与未知键；`>=1.16`/`>=1.17`/`>=1.22` 按版本门控 |
| `vscode` | 固定公开清单与 Workbench 1.140.0/1.107.1 注册交集（899/960 项）+ 扩展 TextMate 高亮；启用 `window.autoDetectColorScheme` | 20 项公开字体/字号：`editor`/`terminal.integrated`/`debug.console`/`chat.editor`/`notebook.output`/`editor.inlayHints`/`editor.inlineSuggest`（等宽）与 `markdown.preview`/`scm.input`/`chat`/`notebook.markup`（正文字体与字号） | 标准用户目录优先并镜像便携 `data/`；JSONC 保注释与字段/条目级回滚；仅字体 Plan 不触碰 VSIX 扩展；配色校验通过报 `ok` |
| `trae` | 同 VS Code Workbench 公开清单交集（JSONC） | 同 `vscode` 20 项编辑器与工作台字体/字号键 | 私有 AI 面板 `unsupported`（配色校验报 `partial`，仅字体校验报 `ok`）；保留无关设置并镜像便携目录 |
| `antigravity-ide` | 同 VS Code Workbench 公开清单交集（JSONC） | 同 `vscode` 20 项编辑器与工作台字体/字号键 | 私有 AI 面板 `unsupported`（配色校验报 `partial`，仅字体校验报 `ok`）；保留无关设置并镜像便携目录 |
| `chatgpt-app` | `config.toml` v1：`appearanceTheme=system`、双模式主题表（`accentSource=custom`、`contrast=100`、`opaqueWindows=true`）、`semanticColors` 与缺失 `fonts` 表修复 | `desktop.appearance*ChromeTheme.fonts.{ui,code}`（`--sans-font` / `--mono-font`）；`desktop.sansFontSize`、`desktop.pagesFontSize`（`--ui-font-size`，范围 `11–24`）；`desktop.codeFontSize`（`--code-font-size`，范围 `11–24`） | 字段级 TOML 更新与回滚，保留无关配置与已有未受管键；侧栏透明度与内嵌终端 `unsupported`；需手动重启生效 |
| `antigravity` | `config.json`（`THEME_MODE_INHERIT`、双模式 `customThemeSeeds*`）与 `app_storage.json`（`hubSurfaceBackgroundColor` 启动兜底色，Verify 接受兜底色或计划浅/深表面） | `app_storage.json["jetski.typeface"]` 离散三档（`--antigravity-font`: `system` / `inter` / `google-sans`）；`config.json["userSettings"]["fontSize"]`（int）与 `app_storage.json["jetski.fontSize"]`（str）同步更新（`--ui-font-size`） | 不支持任意字体名（若只传 `--sans-font` 而不传 `--antigravity-font`，字体族诚实报 `unsupported`）；字段级双文件回滚 |
| `matlab` | MATLAB `>= R2025a`（实测 `R2026a`）`matlab.mlsettings` OPC ZIP：`MATLABTheme=System`、双模式 `DesktopColors`/`SyntaxHighlightingColors` 与 Light RGB 镜像 | 全局 `matlab/fonts/codefont`（`Name` + `1×1 int32` `Size`，保留 `Style`）与 Live Editor `matlab/fonts/editor/{code,normal}`（`Name` + 纯数字串 `Size`）；字号均自动按 `px × 0.75` 换算为 `pt` | 写入期受管关闭 `MATLAB.exe` + 两次 fail-closed 活进程守卫；保留 `GraphicsTheme` 与无关设置组；工具栏 Chrome `unsupported`（配色报 `partial`，仅字体报 `ok`） |
| `chrome` | Windows 版 Google Chrome 活跃 Profile `Preferences`：`color_scheme2=0`、`color_variant2=1`（`kTonalSpot`）、`follows_system_colors=false`、`user_color2`、`extensions.theme.id="user_color_theme_id"`，清理 NTP 与冲突覆盖键 | `webkit.webprefs.fonts.{standard,sansserif}.{Zyyy,Hans}`（`--sans-font`）、`serif.{Zyyy,Hans}`（`--serif-font`）、`fixed.{Zyyy,Hans}`（`--mono-font`）；`default_font_size`（`--ui-font-size`）、`default_fixed_font_size`（`--code-font-size`） | **绝不修改任何 Chrome 云同步开关**（不触碰 `sync.*`、`Secure Preferences`、`Sync Data` 或 `account_values`）；标签栏字体跟随 Windows 系统；写入期受管关闭 `chrome.exe` + 字段级回滚；`Verify` 检测 `account_values` 云端覆盖并提示 |
| `github-copilot` | Windows 独立桌面端 `github.exe`（`>= v1.8.0`）SQLite `data.db`：始终自动选用 59 套双模式预设中最接近项，写入 `user_settings.appearance.theme.*` 与 `app_state.native-first-paint-theme-v1`（报 `partial`） | `user_settings.terminal.fontFamily`（`--mono-font`）与 `app_state.theme-app-state-v1` 的 `uiFontScale`/`codeFontScale`（显式或 `16px=100%` 换算夹紧 `50–200`） | 仅支持 v1.8.0+ `user_settings` 新表（不兼容旧版 v1.6.0 `theme-settings-v2`）；发现 `COPILOT_HOME` 时自动规范化 Scoop 联接点；写入期受管关闭 `github.exe` + SQLite `BEGIN IMMEDIATE` 字段级回滚 |
| `deepseek-harness` | 官方 Windows 桌面端（已验证 `0.2.2-rc.5` / `0.3.0-rc.4`）：通过内置插件管理器安装或复用双模式主题组件 `0.2.0`，仅升级校验通过的 `0.1.0`，写入浅深色板并设 `ui-theme.preference=system` | 同组件注入 10 项已实证 CSS token：`--dsw-font-family` / `--dsh-font-family-text`、`--dsw-font-mono` / `--dsh-font-family-code` / `--ds-font-family-code` / `--dsh-font-family-terminal`、`--dsh-content-font-size` / `--dsh-content-font-size-secondary`、`--dsh-code-font-size`、`--dsh-terminal-font-size` | 写入期受管关闭 `DeepSeek Harness.exe`；仅字体 Plan 保留现有颜色 token 与模式设置；Rollback 仅撤销本事务修改 |

## 字段清单与版本证据

Field inventory `2026-12-23.v10` 与 Appearance policy `2026-12-23.v25` 随生成器共享显式字段映射，区分 `color`、`font`、`display_property` 和 `theme_structure`；能力状态为 `supported`、`unsupported`、`not-applicable`、`applied`、`verified` 或 `failed`。

- 公开编辑器清单固定为 [vscode-docs commit 8889b05](https://github.com/microsoft/vscode-docs/blob/8889b0542cb2144fb53f5f53bd19c1395e2d9fa1/api/references/theme-color.md) 的 971 项，与 [1.107.1](https://github.com/microsoft/vscode/tree/1.107.1) / [1.140.0](https://github.com/microsoft/vscode/tree/1.140.0) 源码注册交集排除 2 项仅高对比度字段后生成 899 / 960 项。
- 普通正文在实际背景达到 `7:1`，功能/语义/选中文字达到 `4.5:1`，交互边界达到 `3:1`，普通相邻区域目标 `1.2:1`。
- Chrome 属于基于 Google Chrome 158 实机采样与 Chromium `ThemeService` / `WebPreferences` 源码核查的 `verified-chrome-preferences-v1`；GitHub Copilot 桌面端仅支持 `v1.8.0+`（`user_settings` + `app_state.theme-app-state-v1`，`verified-github-copilot-user-settings-v1`）；Windows 高对比度使用 [SPI_GETHIGHCONTRAST](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-systemparametersinfow)，多屏缩放使用非管理员 Win32 `DisplayConfigGetDeviceInfo(-3)` / `DisplayConfigSetDeviceInfo(-4)`。

## Terminal 门槛与诊断

| 字段 | 门槛 / 策略 |
| --- | --- |
| Scheme foreground / ANSI black | 同 Mode 正文 / surface 配对 `>=7:1`；white/brightWhite 使用正文色，brightBlack 使用次要色 |
| `profile.colorScheme` 对 / `adjustIndistinguishableColors` | `>=1.16`；后者 `always`；未知/旧版本使用单 Scheme 并报告 `partial` |
| `profile.tabColor` / `useAcrylic` / `backgroundImage` / `opacity` | 移除固定 `tabColor`、`useAcrylic=false`、`backgroundImage=""`、`opacity=100`（`>=1.12`） |
| `theme` 对 / `window.useMica` / `window.frame` | `theme` 对与 Mica 需 `>=1.17`（Mica 仅 Win11）；`frame`/`unfocusedFrame` 需 `>=1.22` 且 Win11 |
| `profile.font.face` / `profile.font.size` | 仅更新 `profiles.defaults.font`，保留单 Profile 字体覆盖与其他字体属性 |
| PSReadLine 预测与语法色 | 仅 PowerShell Core `>=7`（`pwsh`），不回退 Windows PowerShell；受管块仅 `WT_SESSION` 生效 |

诊断入口 `python .\scripts\terminal_readability_sample.py` 只输出代表性 ANSI 样例，不读写配置（可经 stdin 送入已授权 SSH）。

## 流程、环境变量与限制

- Preview 只保存 Plan；`seed_color`、双 Mode Palette、`typography`、实例与 `APPEARANCE_POLICY` 共同进入 Hash。旧 Plan 须重新 Preview；历史事务 Rollback 独立工作。
- Verify 严格只读。Rollback 仅恢复所选事务实际修改的字段并验证，保留事务后新增的无关修改。
- 环境变量覆盖：`ONE_TONE_<TARGET>_EXECUTABLE/SETTINGS/EXTENSIONS`、`ONE_TONE_CHROME_PREFERENCES`、`ONE_TONE_MATLAB_SETTINGS` / `MATLAB_PREFDIR`、`ONE_TONE_GITHUB_COPILOT_DATA_DB` / `COPILOT_HOME`、`ONE_TONE_ANTIGRAVITY_CONFIG/STORAGE`、`ONE_TONE_CHATGPT_APP_THEME_CONFIG`、`ONE_TONE_POWERSHELL_EXECUTABLE`、`DSH_HOME`。
- 配置 `verified` 与真实桌面渲染验收（`rendering_verification=untested`）相互独立。
