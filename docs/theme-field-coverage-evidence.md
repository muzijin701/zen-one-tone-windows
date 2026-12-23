# 主题字段实施证据（摘要与基线索引）

[English](theme-field-coverage-evidence.en.md)

> [!NOTE]
> 本文档自 `2026-12-23` 起同步更新至当前基线（Appearance policy `2026-12-23.v25` / Field inventory `2026-12-23.v10`）。本记录区分公开清单、安装版本能力、配置回读与真实渲染；配置 `verified` 不等同于视觉渲染验收。

## 固定来源与适用性

| Target | 固定来源 / 证据 | 当前输出与边界 |
| --- | --- | --- |
| VS Code / TRAE / Antigravity IDE | [公开文档 commit 8889b05](https://github.com/microsoft/vscode-docs/blob/8889b0542cb2144fb53f5f53bd19c1395e2d9fa1/api/references/theme-color.md)；[VS Code 1.107.1](https://github.com/microsoft/vscode/tree/1.107.1) / [1.140.0](https://github.com/microsoft/vscode/tree/1.140.0) 的 registerColor、ANSI 注册、扩展 contributes.colors 与 20 项公开字体/字号配置 | 971 个公开 ID，注册交集分别 901 / 962；排除仅高对比度适用的 2 项（`contrastBorder`、`contrastActiveBorder`）后生成 899 / 960 项配色，并覆盖全部 20 项公开字体/字号键（编辑器、终端、Markdown 预览、调试控制台、SCM、Chat、Notebook、Inlay Hints、Inline Suggest）；保留 JSONC 注释与字段/条目级原子回滚 |
| Windows Terminal | [v1.25.2733.0 schema](https://github.com/microsoft/terminal/blob/v1.25.2733.0/doc/cascadia/profiles.schema.json)，并核查 1.16、1.17、1.22 schema | Scheme 无 `selectionForeground`；`colorScheme` 对与 `adjustIndistinguishableColors` 需 `>=1.16`，`theme` 对/Mica `>=1.17`，`frame`/`unfocusedFrame` `>=1.22`；`profiles.defaults.font.size` 使用 pt 单位并由规范 CSS px 自动换算（`px * 0.75`，0.5pt 精度）；支持保留 JSONC 注释与自适应 `pwsh` PSReadLine |
| Chrome | Google Chrome 158 实机采样与 Chromium `ThemeService`/`WebPreferences`（`verified-chrome-preferences-v1`，[ADR 0028](adr/0028-decoupled-typography-and-non-admin-scaling.md)） | 本地原子写入原生主题键与 `webkit.webprefs.fonts.{standard,sansserif,serif,fixed}.{Zyyy,Hans}`、`default_font_size`、`default_fixed_font_size`，清理 NTP 与冲突覆盖键；**绝不改写任何 Chrome 云同步开关**（不碰 `sync.*`、`Secure Preferences`/`Sync Data`/`account_values`），`Verify` 检测 `account_values` 冲突并提示 |
| Windows | 已核查用户注册表机制、`IDesktopWallpaper` COM、[SPI_GETHIGHCONTRAST API](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-systemparametersinfow) 与免管理员 `DisplayConfigGetDeviceInfo(-3)` / `DisplayConfigSetDeviceInfo(-4)` | `EnableTransparency=0`；`SystemUsesLightTheme=0` 保持 `AppsUseLightTheme` 不变；壁纸与非活动标题栏使用模式无关表面；免管理员管理 `TextScaleFactor` 与活动显示器实时 DPI 缩放，绝不碰 `HKLM` 系统字体注册表 |
| ChatGPT App | 已验证 `chatgpt-app-config-v1` TOML 运行时 schema | `appearanceTheme=system`、双模式主题表与 `fonts.{ui,code}`、`contrast=100`、`opaqueWindows=true`、`semanticColors` 及 `sansFontSize`/`pagesFontSize`/`codeFontSize`；Plan 冻结 `config_path` 并按事务受管字段原子回滚 |
| Antigravity | 已验证 `verified-antigravity-config-v1`（`config.json` + `app_storage.json`） | 校验 `THEME_MODE_INHERIT`、两套 `customThemeSeeds*`、Hub 启动背景缓存、离散三档 `jetski.typeface`（`system`/`inter`/`google-sans`）及双文件字号（`userSettings.fontSize` / `jetski.fontSize`），支持字段级原子回滚。[Hub 回写证据](adr/0026-verify-antigravity-hub-background-cache.md) |
| MATLAB | MATLAB `>= R2025a`（实测 `R2026a`）`matlab.mlsettings` OPC ZIP（`verified-matlab-mlsettings-v1`） | `MATLABTheme=System`、双模式 `DesktopColors`/`SyntaxHighlightingColors`、Light RGB 镜像，以及全局 `matlab.fonts.codefont.{Name,Size}`（`1x1 int32` pt，保留 `Style`）与 Live Editor `matlab.fonts.editor.{code,normal}.{Name,Size}`（纯数字 JSON 字符串 pt，保留各级标题字号），所有字号均由 CSS px 自动换算为整数 pt（`round(px * 0.75)`）；不改安装包 `themes.json`，窗口 Chrome 报 `unsupported`/`partial` |
| GitHub Copilot desktop app | `github.exe` v1.8.0+ 内置 59 套双模式预设与 `data.db` `user_settings` / `app_state`（`verified-github-copilot-user-settings-v1`，[ADR 0024](adr/0024-bind-theme-compatibility-to-plan.md)） | 仅支持 v1.8.0+ 存储结构（不再兼容旧版 v1.6.0 `theme-settings-v2`）：配色在 OKLab 空间始终自动匹配并应用最近预设（写入 `user_settings` 的 `appearance.theme.name`/`appearance.theme.mode`/`appearance.terminal.mode` 与 `app_state.native-first-paint-theme-v1`，报告 `partial` + `preset_approximated`），终端字体写入 `user_settings.terminal.fontFamily`，缩放字号写入 `app_state.theme-app-state-v1` 的 `uiFontScale`/`codeFontScale`，保留无关设置与全部业务表，`custom.seedPalette` 标 `unsupported` |
| DeepSeek Harness | 官方 Windows 桌面端 `0.2.2-rc.5` / `0.3.0-rc.4` [design-platform.css](https://github.com/deepseek-ai/deepseek-harness/blob/9c2670d3bce5275e0d1610272958121af87787bb/packages/client/ui-theme/src/styles/design-platform.css) token 与桌面 profile 主题组件（[ADR 0022](adr/0022-deepseek-harness-theme-bundle.md)） | Plan 冻结桌面可执行文件、Harness 主目录与本地组件摘要；`engines.dsh` 支持 `0.2.2-rc.5 \|\| 0.3.0-rc.4`；Apply 安装或复用双模式启动组件、注入浅深色板及 10 项已实证 `--dsw-*`/`--ds-*`/`--dsh-*` 字体字号 CSS token（含 `--ds-font-family-code` 与 `--dsh-content-font-size-secondary`），Rollback 仅撤销本事务修改并保留后续无关配置 |

## 安全策略与验证说明

- `Appearance policy 2026-12-23.v25`（纯 OKLCH 显色色调阶梯 `oklch-tonal-ramp-v4-tinted` + 解耦排版/规范 CSS px 换算/免管理员缩放 + Copilot v1.8.0 `user_settings`）、双模式 Palette、`typography`、冻结实例与字段能力共同纳入 Plan Hash；旧版 Plan 已停用（[ADR 0028](adr/0028-decoupled-typography-and-non-admin-scaling.md) · [ADR 0029](adr/0029-oklch-tonal-ramp-dual-mode-palette.md)），新版事务 Rollback 独立于 Plan 加载。
- `chrome`、`matlab`、`github-copilot` 与 `deepseek-harness` 在写操作阶段采用 `Managed process shutdown`（先温和关闭 3 秒再强杀、写完不自动重开），并由入口与提交/`os.replace` 前二次 fail-closed `Live-process write guard` 复核退出。
- 实心窗口策略不把编辑器装饰叠层机械改为不透明；文字按真实合成背景验算。
- 真实 Windows 桌面渲染、TRAE/Antigravity IDE 私有 AI 面板、MATLAB 工具条 Chrome、Chrome 内部 Material 3 派生色阶、ChatGPT App 内嵌终端与真实 SSH 仍以 `rendering_verification = untested` 报告，需结合人工视觉验收（详见 [测试说明](testing.md)）。
