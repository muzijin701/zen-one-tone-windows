# Windows GitHub Copilot 桌面端主题 Target 开发说明

[English](2026-11-29-github-copilot-desktop-theme-target.en.md)

## Problem Statement

Windows 上的 GitHub Copilot 桌面端（`github.exe`，`github/app` v1.5.0，基于 Tauri + WebView2）将 59 套双模式内置预设直接编译进应用程序包，既不提供外部自定义色板/Hex 注入接口，也不会动态读取任意 `Seed Color`；同时，其主题设置（`theme-settings-v2` 与 `native-first-paint-theme-v1`）与用户会话、工作区、账号等核心业务数据共同存放在 `~/.copilot/data.db` 的 `app_state` 表中，并在运行期被 `github.exe` 锁定及在退出时回写覆盖。

因此需要一个严守 One-Tone 不改二进制包、不整库替换 `data.db`、只读 Preview/Verify 与写前防覆盖边界的独立 Adapter，在不损伤个人无障碍偏好与会话数据的前提下尽量协调其外观。

## Solution

新增独立 Target `github-copilot`（加入默认 10 个 Target 列表；不包含 GitHub Copilot CLI，且 VS Code Copilot Chat 扩展继续由 `vscode` Target 覆盖），通过 **Preset-matched theme** 与 SQLite 字段级事务读写接入：

- **Preview**：严格只读，按确定性优先级解析 `data.db` 并校验 `app_state` 表及 `theme-settings-v2` schema（`version == 6`），在 OKLCH 空间从 59 套已验证内置双模式预设中选出视觉最接近的预设名，将 `data_db_path`、`schema_version`、`preset_name`、`preset_score`、`preset_catalog_version`、`light_bg` 和 `dark_bg` 冻结纳入 Plan Hash。
- **Apply**：在写前先执行 `Managed process shutdown`（温和关闭 `github.exe` 最多等待 3 秒，超时再强杀，写完不自动重开）与入口/提交前二次 fail-closed `Live-process write guard`；核验快照摘要 `snapshot_state_sha256` 后，在 SQLite `BEGIN IMMEDIATE` 事务内仅更新 `theme-settings-v2.state` 中的 `themeName`、`mode = "system"`、`terminalMode = "system"` 及 `native-first-paint-theme-v1`（行缺失时安全初始化合法 `version: 6` 行）。因非精确 `Seed Color`，返回 `partial`（`preset_approximated = True`）。
- **Verify**：严格只读（`?mode=ro` URI，不写 WAL/SHM、不触碰进程），核对冻结 `data.db` 内 `themeName`、`mode = "system"`、`terminalMode = "system"` 与 `native-first-paint-theme-v1` 合法性（切换 `AppsUseLightTheme` 不破坏校验）；匹配返回 `partial`（`verified = True`、`preset_approximated = True`、`rendering_verification = "untested"`），漂移或锁定库损坏返回 `failed`。
- **Rollback**：经 `Managed process shutdown` 与 `Live-process write guard` 复核后，在 SQLite 事务内按快照路径绑定执行字段级还原——若原先缺失 `theme-settings-v2` 则整行删除，原先存在则仅还原 `themeName`/`mode`/`terminalMode` 三键并恢复 `native-first-paint-theme-v1`，完整保留 Apply 之后用户的无障碍/字体改动与所有业务表（如 `sessions`、`workspaces`）。

## Implementation Decisions

- **实例发现与 Fail-Closed 边界**：
  1. 路径优先级：`ONE_TONE_GITHUB_COPILOT_DATA_DB` > `COPILOT_HOME/data.db` > `%USERPROFILE%\.copilot\data.db`；全部规范化为绝对路径并拒绝符号链接/目录联接重定向。
  2. 未安装、`data.db` 缺失或缺少 `app_state` 表时安全 `skipped`（绝不凭空建库）。
  3. 已有 `theme-settings-v2` 行但 JSON 非法或 `version != 6`（或 `native-first-paint-theme-v1` JSON 非法）时 fail-closed `skipped`；Plan 锁定后事后损坏则在 Verify 报 `failed`。
- **OKLCH 近似预设匹配规则**：
  - 使用已从 `github.exe` v1.5.0 提取并固化的 59 套双模式（`light` + `dark`）预设目录（含 `bg` 与 `ansi.b` 强调色）。
  - 低色度中性 `Seed Color`（OKLCH `C < 0.03`）按最小综合背景/强调色色度优先匹配中性预设（如 `Monochrome Stone` / `Monochrome`）。
  - 彩色 `Seed Color` 在 OKLCH 空间综合对比 `light_bg`（0.25）、`dark_bg`（0.30）、`light_accent`（0.225）和 `dark_accent`（0.225）的色相距离，并对低饱和槽位加惩罚，按 `(score, preset_name)` 确定性决胜。
- **受管字段、保留项与不支持项**：
  - 受管字段：`app_state.theme-settings-v2.state.themeName`、`mode`（`"system"`）、`terminalMode`（`"system"`）及 `app_state.native-first-paint-theme-v1`。
  - 保留项（`not-applicable`）：`highContrast`、`colorMode`、`colorVisionProfile`、`uiFontScale`、`codeFontScale`、`showPointerOnHover`、`recentThemes` 及所有无关表/行。
  - 不支持项（`unsupported`）：`custom.seedPalette`（应用本身不支持任意自定义 Hex/色板）。
- **政策与清单版本升级**：
  - `APPEARANCE_POLICY["revision"]` 升至 `2026-11-29.v13`，`_INVENTORY_VERSION` 升至 `2026-11-29.v7`。

## Testing Decisions

- 全程使用临时目录 `tmp_path` 构造的夹具 SQLite `data.db`（含 `app_state` 与无关业务表 `sessions`）及注入的进程探测/关闭器，**绝不触碰真实 `%USERPROFILE%\.copilot\data.db` 或真实 `github.exe`**。
- 覆盖 59 套预设目录完整性、多色相 OKLCH 匹配稳定性、发现优先级与 fail-closed 边界、行存在与行缺失双路径的 `detect -> snapshot -> apply -> verify -> rollback` 往返、跨 `AppsUseLightTheme` 校验不变性、并发修改 `aborted_before_write`、进程守卫与 CLI 端到端测试。

## Out of Scope

- GitHub Copilot CLI（`~/.copilot/settings.json`；用户可自行切至 `/settings theme default` 继承受管 Windows Terminal ANSI 配色）。
- VS Code Copilot Chat 扩展（已由 `vscode` Target 覆盖）。
- 修改 `github.exe` 二进制、WebView2 `EBWebView` 缓存或强制覆盖 `highContrast` / 字体缩放。

## References

- [ADR 0021](../adr/0021-github-copilot-desktop-preset-matched-target.md)
- [GLOSSARY.md](../../GLOSSARY.md)
