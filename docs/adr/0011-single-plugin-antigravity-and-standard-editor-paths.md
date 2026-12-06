# ADR 0011：聚焦单一插件、新增 Antigravity 目标、终端默认深色与 C 盘标准编辑器路径优先

[English](0011-single-plugin-antigravity-and-standard-editor-paths.en.md)

## 状态

已接受 — 2026-11-12；取代 [ADR 0007](0007-workstation-plugin-boundaries.md)，并扩展 [ADR 0004](0004-appearance-safe-palette.md)、[ADR 0006](0006-mode-coherence-and-system-following.md) 与 [ADR 0010](0010-evidence-backed-appearance-policy.md)。

## 背景

1. 仓库此前除 `zen-one-tone-windows` 外，还包含两个辅助工作站插件（`zen-desktop-zero` 与 `zen-scoop-toolchain`）。用户决定将仓库完全聚焦于 `zen-one-tone-windows`，彻底移除其余两个插件。
2. 在 `palette.py` 中，将浅/深 OKLCH 表面明度差上限设为 `0.35`，迫使浅色模式表面压暗至 `L ≈ 0.686`（沉闷的中灰），而 `accent_text` 从中性前景派生时会回退到硬编码的蓝色色相（`0.58`）。
3. Windows Terminal 此前使用成对的 `light`/`dark` 主题选择；用户要求 Windows Terminal 在 `theme`、`window.applicationTheme`、`defaults.colorScheme`、所有 profile 的 `colorScheme`、`unfocusedAppearance.colorScheme` 与 `WT_SESSION` PSReadLine 预测中默认使用 `One Tone Dark`，同时继续注册 `One Tone Light` 与 `One Tone Dark`。
4. 用户同时使用 Google Antigravity 2.0（`antigravity`）与 Antigravity IDE（`antigravity-ide`），并希望 VS Code、TRAE 与 Antigravity IDE 即便通过 Scoop 安装，也优先使用 C 盘标准配置路径（`%APPDATA%\<Editor>\User\settings.json` 与 `~/.<editor>/extensions`），且不改动 Scoop 的安装布局。
5. 在 Skill 工作流中，仅在 Skill 层需要用户选择时使用 Agent 的结构化提问弹窗（`ask_question`），而 CLI 应提供单步命令 `one-tone sync <seed_color>`（`Preview → Apply → Verify`）以及默认回滚最近事务的 `one-tone rollback`。

## 决策

1. **单一插件**：从 `plugins/`、`tests/`、`docs/` 与 `.agents/plugins/marketplace.json` 中移除 `zen-desktop-zero` 与 `zen-scoop-toolchain`，仅保留 `zen-one-tone-windows`。
2. **OKLCH 色板细化**：将 `MODE_TONAL_LIGHTNESS_DELTA` 提高至 `0.75`，`MODE_LIGHT_SURFACE_MAX_LUMINANCE` 提高至 `0.96`，使浅色模式采用清爽明亮的色调表面（`L ≈ 0.82..0.97`），深色模式采用沉稳分层的深色表面（`L ≈ 0.17..0.34`）。从 Seed Color 的 OKLCH 色相派生 `accent_text`（并从固定 OKLCH 色相与受控彩度派生语义色 `error_text`、`warning_text`、`success_text`），同时确保在 `surface` 上达到 `>= 4.5:1` 对比度且中性 `foreground` 达到 `>= 7:1` 对比度。
3. **Windows Terminal 默认深色主题**：将 Windows Terminal 的当前 `theme` 设为 `"One Tone Dark"`（`< 1.17` 版本设为 `"dark"`），`window.applicationTheme` 设为 `"dark"`，并在 `defaults`、全部 profile 与 `unfocusedAppearance` 中将 `colorScheme` 设为 `"One Tone Dark"`，同时继续向 `schemes` 与 `themes` 写入 `One Tone Light` 和 `One Tone Dark`。
4. **新增目标（`antigravity` 与 `antigravity-ide`）**：
   - `antigravity`：管理 `~/.gemini/config/config.json`（`userSettings.themeMode = "THEME_MODE_INHERIT"`、`customThemeSeedsLight`、`customThemeSeedsDark` 及其全部 5 个种子键）与 `%APPDATA%\Antigravity\app_storage.json`（`hubSurfaceBackgroundColor`）。
   - `antigravity-ide`：复用 `VSCodeFamilyAdapter`，采用标准路径 `%APPDATA%\Antigravity IDE\User\settings.json` 与 `~/.antigravity-ide/extensions`。
5. **C 盘标准路径优先与便携目录镜像**：`resolve_editor_spec` 将 `standard` C 盘路径排在 `portable` 与 `launcher` 路径之前，执行编辑器 CLI 命令时显式传入 `--user-data-dir` 与 `--extensions-dir`，并将已存在的便携/启动器目录记录在 `mirror_targets` 中，使 `VSCodeFamilyAdapter` 同时对 C 盘标准目录与已存在的便携 `data/` 目录执行 Snapshot、Apply、Verify 与 Rollback。
6. **扩展字段覆盖与版本回退映射**：为 ChatGPT App 主题补充 `accentSource = "custom"`，为 Windows 补充 `AccentColorInactive` 与 `Control Panel\Colors\Background`，为 VS Code 家族主题补充 `window.activeBorder`、`window.inactiveBorder`、`editor.selectionForeground` 与 `gauge.*`。支持已验证的 Workbench 基线 `1.107.0`、`1.107.1`、`1.140.0` 与 `1.145.3`，并将 `package.json` 中的其他有效语义版本号映射到最接近的已验证基线，而不再直接跳过。
7. **精简 Skill 与 CLI 工作流**：在 CLI 中新增 `one-tone sync` 与 `one-tone rollback [--latest]`，同时完整保留 `preview`、`apply`、`verify` 与 `rollback <transaction_id>`。弹窗选择严格限定在 Agent Skill 层。
