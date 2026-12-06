# ADR 0021：基于 OKLCH 预设匹配与 SQLite `app_state` 字段级更新的 GitHub Copilot 桌面端（`github-copilot`）Target

[English](0021-github-copilot-desktop-preset-matched-target.en.md)

## 状态

已接受 — 2026-11-29；扩展 [ADR 0006](0006-mode-coherence-and-system-following.md)、[ADR 0010](0010-evidence-backed-appearance-policy.md) 与 [ADR 0019](0019-managed-process-shutdown-and-reliability.md)。

关于兼容性修订与当前实现状态，参见 [ADR 0024](0024-bind-theme-compatibility-to-plan.md)。

## 背景

对官方 Windows 版 GitHub Copilot 桌面端（`github.exe`，`github/app` v1.5.0，Tauri + WebView2）及其本地持久化的检查确立了四项经验事实：

1. **固定的 59 个双模式预设目录，无外部自定义色板 API**：
   - Tauri 前端内置了 59 个命名配色预设（从 `A cup of coffee`、`GitHub` 到 `Django Reborn Again`、`Blue Dolphin`、`Tokyo Night`、`Monokai Pro Spectrum`、`Monochrome Stone` 等）。这 59 个预设全部同时定义了 `light` 与 `dark` 变体（`bg`、`fg`、`ansi`、`ansiBright`），`AppearanceSettingsView` 通过 `bg` 与 `ansi.b` 驱动界面表面与焦点颜色，并经由 `(prefers-color-scheme: dark)` 解析 `mode = "system"` 与 `terminalMode = "system"`。
   - 未知的 `themeName` 值会静默回退到 `GitHub`；在不篡改已签名的 `github.exe` 二进制文件的前提下，不存在外部主题目录、CSS 注入钩子或动态 Seed Color 接口。
2. **主题状态与实时会话/账号数据共用 `~/.copilot/data.db`**：
   - 主题偏好持久化在 SQLite 表 `app_state` 中，包括 `key = 'theme-settings-v2'`（`version: 6` JSON 包装体，内含 `state.themeName`、`state.mode`、`state.terminalMode`，以及 `highContrast`、`colorMode`、`colorVisionProfile`、`uiFontScale`、`codeFontScale`、`showPointerOnHover`、`recentThemes` 等无障碍与字体缩放偏好）和 `key = 'native-first-paint-theme-v1'`（`{"mode","tone","color"}`，用于 WebView 水合前的原生窗口首屏背景绘制）。
   - `data.db` 同时保存着活动工作区、会话、账号与自动化表；`github.exe` 运行时持有 `app-owner.lock` 并在退出时回写状态。
3. **同家族其他 GitHub Copilot 界面具有不同边界**：
   - VS Code Copilot Chat 已继承 One-Tone 的 `vscode` Workbench 主题（`chat.*`）。
   - GitHub Copilot CLI（`~/.copilot/settings.json`）仅暴露 5 个内置预设（`default`、`github`、`dim`、`high-contrast`、`colorblind`），其中 `default` 跟随终端的 ANSI-16 颜色；与 `chatgpt-app` 排除 Codex CLI 保持一致，One-Tone 不将 CLI 工具作为独立 Target 管理。

## 决策

1. **新增默认的 `Preset-matched theme` Target `github-copilot`（仅限桌面端）**：
   - 将 `github-copilot` 纳入 `DEFAULT_TARGETS`（由 9 个扩展至 10 个）。未安装的机器、缺失 `data.db`、缺失 `app_state` 表、JSON 损坏或未知 Schema（`theme-settings-v2.version != 6`）均失效封闭并报告 `skipped`（绝不凭空创建空白数据库或修补 `github.exe`）。
   - 当 `data.db` 与 `app_state` 存在但尚无 `theme-settings-v2` 行（首次初始化安装且尚未打开外观设置）时，`Apply` 安全插入一条有效的 `version: 6` 记录，`Rollback` 则将其删除恢复为缺失状态。
2. **在 `Plan` 中冻结确定性 OKLCH 预设匹配**：
   - 在 `create_plan()` 期间，在 OKLCH 空间中从已验证的 v1.5.0 59 预设目录里选择视觉最接近的预设：低彩度中性主色（`C < 0.03`）优先选择背景/强调综合彩度最小的预设（`Monochrome Stone` / `Monochrome`）；有彩色主色则按 `light_bg`、`dark_bg`、`light_accent`（`ansi.b`）与 `dark_accent`（`ansi.b`）的色相对齐评分，并加入无彩度惩罚使带色调的预设胜出。
   - 将 `data_db_path`、`schema_version = 6`、`preset_name`、`preset_score`、`preset_catalog_version`、`light_bg` 与 `dark_bg` 冻结在 Plan Hash 覆盖的 `target_instances["github-copilot"]` 中。`load_plan()` 要求存在冻结的 `github-copilot` 实例、绝对路径 `data_db_path`、有效的 `schema_version == 6` 以及已知的 `preset_name`，且不回退到实时发现。
3. **在 `Managed process shutdown` 与 `Live-process write guard` 保护下执行 SQLite 事务作用域的字段级 Apply 与 Rollback**：
   - `Preview` 与 `Verify` 严格保持只读（使用 `sqlite3` `?mode=ro` URI，绝不启动或终止 `github.exe`，也不产生 WAL/SHM 副作用）。
   - 写入操作（`sync` / `apply` / `rollback`）对 `github.exe` 执行 `Managed process shutdown`（3 秒优雅退出超时、强制终止兜底、不自动重启），并在开启写入事务前及 `BEGIN IMMEDIATE` 之后、`COMMIT` 之前两次通过失效封闭的 `Live-process write guard` 复核，同时校验路径未被重定向及写前快照摘要（覆盖两行 `app_state` 的 `snapshot_state_sha256`）。
   - **绝不整文件替换 `data.db`**。仅在 `BEGIN IMMEDIATE` 事务内更新 `state.themeName`、`state.mode = "system"`、`state.terminalMode = "system"` 以及 `native-first-paint-theme-v1`，保留 `highContrast`、`colorMode`、`colorVisionProfile`、`uiFontScale`、`codeFontScale`、`showPointerOnHover`、`recentThemes` 及所有无关数据表。
   - `Rollback` 仅恢复 `theme-settings-v2` 中的这 3 个受管键（若原本缺失则删除该行）并恢复 `native-first-paint-theme-v1`，完整保留 Apply 之后的无障碍、字体与会话变更。
4. **如实报告 `partial`（`preset_approximated`）并升级策略版本（`2026-11-29.v13` / `2026-11-29.v7`）**：
   - 在 `FIELD_INVENTORY["github-copilot"]` 中将 `custom.seedPalette` 记录为 `unsupported`。由于应用使用固定内置预设近似呈现 `Seed Color`，`Apply` 与 `Verify` 报告 `status = "partial"`，附带 `preset_approximated = True`、`matched_preset` 及 `rendering_verification = "untested"`。
   - `Verify` 在切换 `AppsUseLightTheme` 浅/深色时保持不变（校验 `mode == "system"`、`terminalMode == "system"`、`themeName == preset_name` 与有效的 `native-first-paint-theme-v1` 结构），并在锁定数据库缺失、被重定向、损坏或发生漂移时报告 `failed`。
   - 将 `APPEARANCE_POLICY["revision"]` 升至 `"2026-11-29.v13"`，`_INVENTORY_VERSION` 升至 `"2026-11-29.v7"`。

## 影响

- GitHub Copilot 桌面端用户无需冒会话/工作区数据库损坏或破坏签名二进制文件的风险，即可与其他 9 个 Target 一同获得确定性、跟随系统的浅/深主题协调。
- 用户获得如实的 `partial`（`preset_approximated`）状态及确切的匹配预设名称，而非虚假宣称像素级还原 Seed Color。
- `v12` 及更早的旧 Plan 须重新执行 `Preview`，历史 Transaction Rollback 仍保持独立。

## 否决方案

- **在上游提供自定义色板前完全跳过 GitHub Copilot 桌面端**：被用户否决，改为在 One-Tone 非侵入安全边界内采用确定性预设匹配。
- **修补 `github.exe` 或 WebView2 资源以注入自定义 CSS/色板**：否决，因为会篡改已签名的应用二进制文件且每次更新都会失效。
- **Rollback 时整文件备份/恢复 `data.db`**：否决，因为 `data.db` 保存着活动会话、工作区、账号与自动化数据，整库回滚会造成数据丢失。
- **托管 GitHub Copilot CLI（`~/.copilot/settings.json`）或强制 `highContrast = false`**：否决，以与 Codex CLI 一致地将 CLI 工具排除在范围之外，并尊重用户的无障碍偏好。
