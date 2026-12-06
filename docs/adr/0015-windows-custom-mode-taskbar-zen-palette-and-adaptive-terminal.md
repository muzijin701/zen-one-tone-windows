# ADR 0015：用于原生任务栏强调色的 Windows 自定义模式、Zen 色板细化、自适应终端与缺陷修复

[English](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.en.md)

## 状态

已接受 — 2026-11-19；修订 [ADR 0004](0004-appearance-safe-palette.md)、[ADR 0006](0006-mode-coherence-and-system-following.md)、[ADR 0009](0009-portable-shell-integration-and-taskbar-mode-recovery.md)、[ADR 0011](0011-single-plugin-antigravity-and-standard-editor-paths.md) 与 [ADR 0014](0014-windows-desktop-wallpaper-mode-matching-and-palette-refinement.md)；其中单值表面的模式匹配由 [ADR 0017](0017-mode-independent-single-value-surfaces.md) 修订。

## 背景

真实 Windows 11 检查与用户评审暴露出若干架构矛盾与具体缺陷：

1. **模式切换导致任务栏强调色丢失**：只要 `SystemUsesLightTheme = 1`（浅色 Shell），Windows 10/11“设置”就会禁用并主动把 `Personalize\ColorPrevalence` 重置为 `0`。此前 `WindowsAdapter` 绕过“设置”直接写入 `ColorPrevalence = 1` 而不改 `SystemUsesLightTheme`，结果一打开“设置”就会抹掉任务栏强调色。原生 Windows 自定义模式（`SystemUsesLightTheme = 0`，保留 `AppsUseLightTheme`）是 Windows 在不运行后台守护进程的情况下，同时原生支持并持久化浅色应用与任务栏强调色的唯一方式。
2. **自定义模式下的壁纸匹配**：一旦为原生任务栏强调色显示将 `SystemUsesLightTheme` 设为 `0`，继续按 `SystemUsesLightTheme` 匹配桌面壁纸（ADR 0014）就会让浅色应用配上深色壁纸。桌面壁纸与桌面兜底底色应改为跟随 `AppsUseLightTheme`。
3. **Windows `AccentPalette` 缺陷与过度压暗的 Shell 强调色**：对真实 Windows 11 注册表的检查确认，`AccentPalette` 使用 8 个按最浅到最深排列的 `[R, G, B, 0]` 槽位（`Light3, Light2, Light1, Base, Dark1, Dark2, Dark3, Extra`）。此前代码不仅把字节序反写成 `[B, G, R, 0]`、槽位顺序颠倒，还在 sRGB 中将 `_shell_accent` 压暗到 `4.5:1` 并叠加 +20% 白色余量，把 `#22C55E` 这类鲜明主色变成发闷的 `#00672E`，并在非对称颜色上导致色相反转。
4. **Zen 色板观感与僵硬的装饰阈值冲突**：强制要求每对相邻大面积表面达到 `1.2:1` WCAG 对比度，并要求所有结构边框与选区达到 `3:1`，导致浅色表面发灰发暗（`#D7E6D9`）、深色表面发白发飘（`L = 0.30..0.38`）、编辑器分割线过重，且带 Seed 色相的语法记号与固定语义色相冲突（例如绿色 `keyword` 与 `string` 撞色）。
5. **Windows Terminal 与 PSReadLine 的浅/深自适应**：ADR 0011 将 Windows Terminal 锁死为 `One Tone Dark` 并硬编码深色 PSReadLine 预测配色。用户在切换 Windows 应用模式时，期望 Terminal 与 PSReadLine（包括预测和 `Command`/`Parameter`/`Comment` 等核心语法记号）能无缝跟随 `AppsUseLightTheme`，避免浅色背景上出现黄色文字难以辨认的退化。
6. **跨目标缺陷与高价值缺口**：
   - `WindowsAdapter.rollback()` 漏掉了 `refresh_theme()`，且多显示器 `snapshot()` 仅保存了 0 号显示器的壁纸。
   - `VSCodeFamilyAdapter` 与 `TerminalAdapter` 使用严格 `json.loads()`，遇到 JSONC 注释或尾随逗号即报错。
   - `VSCodeFamilyAdapter.verify()` 即使对标准 VS Code 也始终报告 `partial`（`ai_panel_supported` 默认为 `False`），且 `tokenColors` 仅包含 8 条极简 TextMate 作用域。
   - `TerminalAdapter._discover_native_correction()` 仅为了读取 `wt.exe` 的 Win32 文件版本就依赖 `pwsh`。
   - `ChromeAdapter._tint()` 传入的是原始 HLS 亮度而非 Chromium 以 `0.5` 为中性的 HSL 偏移语义，且浅/深主题清单使用了相同的显示名称。
   - `CodexAdapter` 会跳过尚未初始化桌面主题表的有效 `~/.codex/config.toml` 文件。

## 决策

1. **采用 Windows 自定义模式以实现原生任务栏强调色（修订 ADR 0006、0009、0014）**：
   - Apply 时，`WindowsAdapter` 设置 `SystemUsesLightTheme = 0`（深色 Shell）与 `Personalize\ColorPrevalence = 1`，同时**保留 `AppsUseLightTheme`**（应用模式）并严格维持零后台守护进程。
   - Snapshot 记录原始 `SystemUsesLightTheme`、全部受管注册表键与逐显示器壁纸路径；Rollback 完整恢复上述内容（含逐显示器壁纸）并调用 `refresh_theme()`。
   - 桌面壁纸、桌面兜底底色、`AccentColorInactive` 与 Antigravity `hubSurfaceBackgroundColor` 的 `Effective Windows mode` 改为跟随 `AppsUseLightTheme`（缺失时回退至 `plan.mode`）。
2. **修正 Windows 8 槽位 `AccentPalette` 与满足 `>= 3.0:1` 的图标安全 Shell 强调色**：
   - 以真实的 Windows `[R, G, B, 0]` 字节序和 `[Light3, Light2, Light1, Base, Dark1, Dark2, Dark3, Extra]` 槽位顺序写入 `AccentPalette`。
   - 在 OKLCH 中派生 `shell_accent`，面向白色系统图标满足 WCAG `>= 3.0:1` 的非文字/图形对比度（在保持 Seed 色相与活力的同时确保任务栏与快捷设置图标清晰），并从有效应用模式的 `surface_subtle` 派生非活动标题栏颜色。
3. **Zen 色板细化（修订 ADR 0004、0014）**：
   - 坚守严格的文字可读性底线：密集正文 `>= 7:1`，功能/次要/语义/状态文字 `>= 4.5:1`。
   - 为浅色表面（明亮通透）与深色表面（沉稳柔和）采用干净的 OKLCH 感知明度阶梯，不再对装饰性大面积区域强加僵硬的 `1.2:1` 亮度跃迁。
   - 区分低存在感的 `Structural border`（`border`）与高对比度的 `Interactive boundary`（`accent` / 焦点环 `>= 3:1`）；柔化 `selection_background` 同时保持 `selection_foreground >= 4.5:1`；使非文字语义填充具备模式感知，并避免 `accent_text` 与固定语义文字色相（`success_text`、`info_text`、`error_text`、`warning_text`）发生 Seed 色相碰撞。
4. **跟随系统的 Windows Terminal 与自适应 PSReadLine（取代 ADR 0011 决策 #3）**：
   - 在 Windows Terminal `>= 1.17` 上将顶层 `theme` 设为 `{"light": "One Tone Light", "dark": "One Tone Dark"}`；在 `>= 1.16` 上将 defaults、全部 profile 与 `unfocusedAppearance` 的 `colorScheme` 设为 `{"light": "One Tone Light", "dark": "One Tone Dark"}`。
   - 更新受管的 PowerShell 7 `$PROFILE` 代码块（受 `WT_SESSION` 守卫），在启动时读取 `AppsUseLightTheme` 并同时为 PSReadLine 预测与核心语法记号（`Command`、`Parameter`、`Operator`、`Variable`、`String`、`Number`、`Comment`、`Keyword`、`Member`、`Type`、`Error`、`Selection`、`Emphasis`、`Default`）应用对应的浅色或深色配色。
   - 通过 Win32 `GetFileVersionInfoW`（`ctypes.windll.version`）查询 `wt.exe` 版本并以 `pwsh` 兜底，使 Terminal 能力发现不再因缺少 `pwsh` 而失败。
5. **跨目标可靠性与覆盖率修复**：
   - 在 VS Code 家族与 Windows Terminal 的配置读取器中支持 JSONC 注释与尾随逗号。
   - 为 `vscode` 设置 `ai_panel_supported = True`（全量校验通过时报告 `ok`），同时让 `trae` 与 `antigravity-ide` 因私有 AI 面板继续保持 `partial`；扩展常见非语义语言（Markdown、JSON、YAML、HTML/JSX、CSS、标点/运算符）的 TextMate `tokenColors`；使初始 `workbench.colorTheme` 与当前 `AppsUseLightTheme` 对齐。
   - 按 Chromium 以 `0.5` 为中性的 HSL 偏移契约修复 `ChromeAdapter._tint()`，并明确区分浅/深清单显示名（`One Tone <plan_id> Light` / `Dark`）。
   - 允许 `CodexAdapter` 在已存在的有效 `~/.codex/config.toml` 中安全初始化缺失的 `[desktop.appearanceLightChromeTheme]` / `[desktop.appearanceDarkChromeTheme]` 表并安全更新内联 `semanticColors`。
   - 将 `APPEARANCE_POLICY` 版本号升至 `2026-11-19.v6`，使旧 Plan 必须通过 Preview 重新生成，而历史 Rollback 仍保持独立。

## 影响

- 浅色应用用户无需运行任何后台守护进程，即可同时获得浅色桌面壁纸、浅色应用/编辑器/终端，以及真正原生且持久的任务栏强调色。
- 在 Windows“默认应用模式”中切换浅色与深色时，任务栏强调色保持稳定，编辑器、Terminal、ChatGPT App 与 Antigravity 自动跟随切换；重新运行 `sync` 即可更新壁纸与单模式表面。
- Windows Shell 强调色在开始菜单、任务栏、标题栏与快捷设置上均呈现准确的 RGB 色相，且 Rollback 能完整恢复原始 Shell 模式、逐显示器壁纸并立即刷新资源管理器。
- 编辑器、Terminal 与 Chrome 主题在真实用户配置（含 JSONC 注释与全新安装的 ChatGPT App）上显得更克制、清爽且不易出错。

## 否决方案

- **运行后台监听器或计划任务在 Windows 模式变化时重新应用颜色**：否决，以保持零后台守护进程、可预测的事务模型。
- **在浅色 Shell（`SystemUsesLightTheme = 1`）下强写 `Personalize\ColorPrevalence = 1`**：否决，因为 Windows“设置”会主动将其改回 `0` 并重置 `StartColorMenu`。
- **继续托管经典 Win32 `Control Panel\Colors\Hilight`**：暂缓，因为它影响旧版 Win32 对话框且需要注销重新登录才能完全生效。
