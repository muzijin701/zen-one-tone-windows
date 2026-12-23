# 架构说明

[English](architecture.en.md)

## 插件分发

可安装的 Plugin 位于 `plugin/` 目录，文档和测试工具链位于仓库根目录。公共插件市场按固定提交引用该插件包，Antigravity 则从源码仓库的 GitHub URL 发现并安装同一份插件包。安装包边界见 [ADR 0012](adr/0012-single-plugin-package-layout.md)，公共插件市场归属与迁移见 [ADR 0023](adr/0023-centralize-plugin-distribution.md)。

~~~text
.
├─ plugin/
│  ├─ plugin.json
│  ├─ .claude-plugin/plugin.json
│  ├─ README.md
│  ├─ assets/
│  └─ skills/zen-one-tone-windows/
│     ├─ SKILL.md
│     ├─ agents/
│     ├─ references/
│     ├─ scripts/
│     └─ 运行时项目
├─ tests/
│  ├─ README.md
│  ├─ test_docs_layout.py
│  ├─ test_plugin.py
│  ├─ test_skill.py
│  └─ runtime/
├─ docs/
│  ├─ README.md
│  ├─ agents/
│  ├─ specs/
│  ├─ adr/
│  ├─ supported-apps.md
│  ├─ architecture.md
│  └─ testing.md
├─ GLOSSARY.md
├─ CHANGELOG.md
├─ LICENSE
└─ pyproject.toml
~~~

Plugin 是宿主可安装的封装单元，Skill 是可独立分发的能力单元。Skill 运行时归属于其 Skill 包内，不得依赖插件市场根目录或其他 Plugin。

## 运行时边界（Seam）

- **Plan 与 Palette 生成**是最高层共享边界，负责 Seed Color、Mode 与 Visual role 的计算。
- **各 Target Adapter** 是下一层边界，负责将公开 Color field 映射到 Palette 角色，以及执行 Detect、Snapshot、Apply、Verify 和 Rollback。
- **Transaction 持久化**是安全边界，记录每个 Target 的操作结果，并将失败补偿限制在失败 Target 内部。
- **Field inventory** 是文档与测试边界，定义预期字段覆盖范围，避免测试耦合到私有实现细节。
- **Marketplace 元数据**是安装边界，仅指向 `zen-one-tone-windows` Plugin 封装，不包含运行时逻辑。

不要引入共享运行时或跨 Plugin 的导入层。复用仓库工具链与文档约定，而不是隐式运行时耦合。

## 职责分工

- 公共插件市场：登记可安装的 `zen-one-tone-windows` Plugin。
- Plugin 包：提供宿主元数据并封装 Skill。
- Skill 包：为单一能力提供指令、参考资料、启动器与运行时。
- 根测试项目：运行 Plugin、Skill 与运行时测试。
- Palette：显式生成浅色/深色 Visual role，保持同一 Seed Color 下的 Mode coherence，将对应大面积角色的 OKLCH 明度差限制在 `0.75` 以内，强制 `muted_foreground` 与 `foreground` 的层次差（`ΔE_OK >= 0.08`），保持浅色表面通透、深色表面沉稳且具有清晰的 OKLCH 感知步进，将低存在感 `border` 与 `>= 3:1` 的交互 `accent` 分离，保持语义文字色相（`accent_text`、`error_text`、`warning_text`、`success_text`、`info_text`、`purple_text`、`cyan_text`）清晰可辨且不与 Seed 冲突，并校验文字可读性、区域分离与跨 Mode 一致性。
- Plan：对 Seed Color、双 Mode Palette、选定 Target、已解析实例、实际字段能力以及当前 Appearance policy 计算 Hash。旧策略或变更后的字段契约在创建任何 Transaction/Snapshot 前均需重新 Preview；历史 Transaction 的 Rollback 独立于 Plan 加载。`palettes` 是唯一持久化的色板表示；`mode` 仅作为默认呈现选项，不切换 Windows 系统模式。
- Storage：校验安全路径组件，解析 JSONC（`strip_jsonc`/`loads_jsonc`），在保留注释的前提下修补顶层 JSONC 键（`patch_jsonc_object`，带语义校验与安全回退），并执行原子文本/字节写入（`atomic_write_text`/`atomic_write_bytes`）。
- Transaction：以可 JSON 序列化的报告值持久化 Apply 日志，保存 Snapshot 并协调失败补偿。
- Target Adapters：将公开字段清单映射到 Palette 角色，在 Preview 阶段解析并冻结单一 Active Target 实例（含 `chatgpt-app` 的 `config_path`），并报告 `windows`、`terminal`、`vscode`、`trae`、`antigravity-ide`、`chatgpt-app`、`antigravity`、`matlab`、`chrome`、`github-copilot` 与 `deepseek-harness` 的字段级能力。
- MATLAB Adapter（`matlab`）：通过离线原子更新 `matlab.mlsettings`（OPC ZIP）管理 `>= R2025a` Web 桌面版本（已在 `R2026a` 验证）。Preview 冻结绝对路径 `settings_path` 与有效的 `>= R2025a` `release`（拒绝无效 XML `<release>`，不回退目录名，自动发现时拒绝目录与归档版本不匹配），严格校验 ZIP 成员唯一性、`filesystemManifest.xml` 与受管 `settings.json` 分组（含 `isVector` 形态与值编码；损坏时 fail-closed，锁定实例损坏时 `Verify` 报 `failed`）。Apply 按请求写入配色（`matlab.appearance.MATLABTheme = "System"`、双模式 `DesktopColors`/`SyntaxHighlightingColors` 与浅色 RGB 镜像，保证正文在 `BackgroundColor` 及高亮底色上达到 `>= 7:1`、语法达到 `>= 4.5:1`）和/或字体字号（全局 `matlab.fonts.codefont` 与 Live Editor `matlab.fonts.editor.{code,normal}`，规范 CSS `px` 自动换算为整数 `pt`，保留 `Style`），同时保留 `GraphicsTheme` 与未请求的维度及功能开关。`Verify` 要求 `hasValue = true` 与预期 `isVector`。工具栏/顶部壳层保持未修改（配色报 `partial`，仅字体报 `ok`，且 `rendering_verification = untested`）。写入操作（`sync`/`apply`/`rollback`）期间执行 `Managed process shutdown` 关闭运行中的 `MATLAB.exe`（先优雅关闭最多 3 秒，再强制结束，不自动重开），并在入口与 `os.replace` 前执行 fail-closed 的 `Live-process write guard`（要求 `Process32NextW` 正常返回 `ERROR_NO_MORE_FILES`）：枚举失败或进程仍存活时阻止 Apply（`skipped`、`changed = false`，不触发伪 `auto_rollback`）与 Rollback（`failed`）。Rollback 以 Snapshot 的 `settings_path` 为准（路径不匹配则失败），仅恢复受管键及受修改的子键（兼容缺少 `kind`/`modes` 的旧快照），保留 Apply 后的用户修改。`TransactionStore.rollback` 重试时跳过未触及的 skipped 目标与已校验恢复的目标；`TransactionStore.latest_transaction_id()` 跳过零修改或已完全自动补偿的失败事务，确保 `rollback --latest` 选中最近可恢复事务。
- Chrome Adapter（`chrome`，仅限 Windows 版 Google Chrome，`verified-chrome-preferences-v1`）：Preview 冻结单一活动 Profile 的 `Preferences` 文件（优先级 `ONE_TONE_CHROME_PREFERENCES` > `Local State` 的 `profile.last_used` > `Default`，不猜测 Edge/Brave 或其他 Chromium 浏览器）；Apply 按请求仅在本地原子写入受管主题键（`color_scheme2 = 0`、`color_variant2 = 1` 即 `kTonalSpot`、`follows_system_colors = false`、由 `Seed Color` 编码的有符号 32 位 ARGB `user_color2`、`extensions.theme.id = "user_color_theme_id"`，并移除 6 个冲突与 NTP 覆盖键）和/或网页字体与字号键（`webkit.webprefs.fonts.{standard,sansserif,serif,fixed}.{Zyyy,Hans}`、`default_font_size`、`default_fixed_font_size`）。按 [ADR 0028](adr/0028-decoupled-typography-and-non-admin-scaling.md) **绝不修改任何 Chrome 云端同步开关**（不触碰 `sync.*`、`Secure Preferences`、`Sync Data` 或 `account_values`）。写入期对 `chrome.exe` 执行 `Managed process shutdown`（优雅 3 秒 -> 强制结束 -> 不重开），结合入口与 `os.replace` 前的 fail-closed `Live-process write guard` 以及未重定向路径/摘要连续性检查；`Verify` 严格校验受管键并检测 `account_values` 云端覆盖（存在时标 `sync_caveat = true`），匹配后报告 `ok`（`rendering_verification = untested`）；Rollback 绑定 Snapshot 路径，按字段恢复本次事务触及的键（保留兼容含旧同步键的历史快照，不支持已废弃的 MV3 扩展快照）。
- GitHub Copilot Adapter（`github-copilot`，仅限独立 Windows 桌面端 `github.exe` `>= v1.8.0`，不含 Copilot CLI 或 VS Code Copilot Chat，不再兼容旧版 v1.6.0 `theme-settings-v2`）：Preview 冻结 `data.db`（优先级 `ONE_TONE_GITHUB_COPILOT_DATA_DB` > `COPILOT_HOME/data.db` 含 Scoop 联接点规范化 > `%USERPROFILE%\.copilot\data.db`）以及从 59 套内置双模式预设中经确定性 OKLab 匹配选出的最近 `Preset-matched theme`（始终自动应用）；缺失数据库、`user_settings` 表或未知 schema 时 fail-closed 跳过，不创建数据库也不修改 `github.exe`。写入期对 `github.exe` 执行 `Managed process shutdown`、入口/提交时 `Live-process write guard` 与快照摘要校验，在 SQLite `BEGIN IMMEDIATE` 事务中按请求更新 `user_settings`（`appearance.theme.name`、`appearance.theme.mode="system"`、`appearance.terminal.mode="system"`、`terminal.fontFamily`）与 `app_state`（`native-first-paint-theme-v1`、`theme-app-state-v1` 的 `uiFontScale`/`codeFontScale`），保留无关 `user_settings`/无障碍偏好和所有业务表。`Verify` 以只读方式（`?mode=ro`）检查并如实报告 `partial`（含配色时 `preset_approximated = True`，`rendering_verification = "untested"`）；Rollback 绑定 Snapshot 路径执行字段级恢复。
- Terminal Adapter 同时负责可选的 Shell/PSReadLine 子能力：Preview 发现 PowerShell 7 `pwsh` Profile 与公开预测色字段，Apply/Verify/Rollback 仅使用 Plan 持久化输入并保留无关 Profile 内容。受管 `WT_SESSION` 代码块在启动时读取 `AppsUseLightTheme`，为预测色与核心 PSReadLine 语法 token 选择匹配的浅色/深色配色。默认发现排除 Windows PowerShell，显式指定可执行文件覆盖时也必须校验为 Core >= 7。未安装 PowerShell 7 时跳过预测色子能力，不改动用户的默认 Terminal Profile。
- Terminal 原生前景色修正在 Preview 阶段从可执行文件版本资源中发现（优先 Win32 `GetFileVersionInfoW`，回退 `pwsh`，兼容 Scoop shim）。Windows Terminal >= 1.16 支持 `adjustIndistinguishableColors = always` 及成对 `{"light", "dark"}` `colorScheme`；>= 1.17 支持成对 `{"light", "dark"}` `theme`；未知或更低版本保留不支持的设置并报 `partial`。已解析的可执行文件、版本与能力存入带 Hash 的 Terminal 实例中，Apply/Verify 不再重新探测其他宿主。defaults、所有 Profile 与已有 unfocused 外观通过成对的 `One Tone Light` / `One Tone Dark` 配色方案与窗口主题跟随 Windows 应用模式。JSON 恢复复用原子文本写入器；Profile 写入失败会导致该 Target 失败并触发事务补偿。
- 显式浅色/深色 Palette 的 `foreground` 在 `surface` 上强制达到 7:1；遗留的省略 Mode 生成器保留原有契约。Terminal 黑色使用 `surface`，白色/亮白使用 `foreground`，亮黑使用 `muted_foreground`，保护黑底上的正文/白字与反色配对。单一 ANSI 调色板无法覆盖程序任意指定的颜色组合，宿主原生修正也不保证达到全部验收阈值。
- Antigravity `Verify` 从 Plan 冻结的路径读取双模式主题变体和 Hub 背景缓存：缓存接受启动兜底色或任一计划背景色，并要求双模式主题变体与跟随系统模式均匹配。见 [ADR 0026](adr/0026-verify-antigravity-hub-background-cache.md)。
- 配置匹配与渲染验收相互独立。Terminal、ChatGPT App 和 Antigravity 的结果均携带 `rendering_verification = untested`。ChatGPT App 内嵌 xterm 读取其自有 CSS token，已验证桌面 TOML schema 不提供完整 ANSI/最小对比度入口；在不修改应用安装包、不猜测私有字段的前提下保持不受支持。仅在复现具名且标明版本的本地程序并找到受支持配置入口后，才会新增对应配置。
- 编辑器实例解析：优先采用标准 C 盘用户配置（`%APPDATA%\<App>\User\settings.json` 与 `~/.<app>/extensions`），同时将已发现的 Scoop 便携 `data/` 或启动器目录纳入 `mirror_targets` 进行同步 Snapshot/Apply/Verify/Rollback，不破坏 Scoop 目录结构。解析启动器的 Workbench 元数据（包括带 commit hash 的资源子目录），并将 `1.x` 版本规范化（`<1.140` -> `1.107.1`，`>=1.140` -> `1.140.0`）。
- CLI：暴露 `sync`（`Preview → Apply → Verify`，为未写入的目标保留 `skipped` 状态）、`preview`、`apply`、`verify` 与 `rollback [--latest]`，不绕过安全工作流，并输出递归 JSON 安全的机读报告。

## 测试布局

可随包分发的 `vscode_fields.json` 是公开颜色角色、适用条件、基线与实际背景配对的单一显式逐字段映射。独立测试 fixture 存放固定公开 ID 集合、文档 Hash、透明度约束与源码提取的注册集。运行时清单与生成器复用该映射，测试则将生成产物与独立来源清单逐项比对。Terminal 字段清单同样直接复用其生成表，不维护平行手工键列表。

Appearance policy v13（`2026-11-29.v13`）在 v12 基础上新增 `github-copilot`（`preset_matched_system_following_sqlite_field_level`：在 Plan 中冻结 59 套双模式预设的确定性 OKLCH 匹配、写入期对 `github.exe` 执行 `Managed process shutdown` + `Live-process write guard`、通过 SQLite `BEGIN IMMEDIATE` 对 `~/.copilot/data.db` 的 `app_state` 做字段级更新/回滚，并如实报 `partial`），并保留 v12 的条件式 `Chrome theme sync isolation`（`native_preferences_system_following_tonal_spot_clean_ntp_sync_isolated`：关闭 `sync.themes` 与 `sync.data_type_status_for_sync_to_signin.themes`、展开 `sync.keep_everything_synced = false` 并保留标准同步项、移除 `browser.theme.saved_local_theme`、在 Verify 强制校验隔离并在 Rollback 按字段恢复受改同步键）以及 v11 的写入期 `Managed process shutdown`（`graceful_3s_then_force_no_relaunch`，覆盖 `chrome` 与 `matlab`）、Chrome NTP 清理、冻结 `chatgpt-app` `config_path`、`antigravity`/`chatgpt-app`/VS Code 家族的原子字段/条目级回滚、带安全回退的保注释 JSONC 修补、优化的双模式色板生成（`generate_mode_palettes`）、无需后台常驻的与模式无关单值 OKLCH 表面（`mode_independent_surface`、`mode_independent_inactive_titlebar`、Shell 强调色 / 8 槽 `AccentPalette`）、`matlab.contrast_guard`、`matlab.MATLABTheme = "System"`、Windows 透明效果关闭、Windows 自定义模式（`SystemUsesLightTheme = 0`，保留 `AppsUseLightTheme`）、`IDesktopWallpaper` 多屏壁纸/背景快照应用验证回滚（采用紧凑 `64x64` 纯色 PNG，对现有系统壁纸非破坏性回滚）、按版本/平台门控的实心 Terminal 字段与跟随系统的 `One Tone Light`/`One Tone Dark` 配对主题/方案及自适应 PSReadLine 语法/预测色，以及 ChatGPT App `system` 外观。字体/显示偏好与未知键均予保留；ChatGPT App 在有效 `config.toml` 上安全初始化缺失的主题/字体表。Windows 区分实际应用/Shell 模式并使用 `SPI_GETHIGHCONTRAST`，未知或启用的高对比度安全跳过。注册表机制与公开稳定 schema 分开报告。编辑器叠层保留 alpha，对比度按合成后实际背景计算，语义 Diff/Merge 区域保持可辨；`vscode` 与 `chrome` 在通过标准覆盖验证后报 `ok`，`trae`/`antigravity-ide`/`matlab`/`github-copilot` 因不支持的壳层/AI/固定预设表面保持 `partial`。Chrome 使用 `Seed-driven native theme`（`kTonalSpot`）原生跟随 Windows 浅/深切换。

Appearance policy v15（`2026-11-29.v15`）纳入 `deepseek-harness` Target，并在 Apply 与 Rollback 写入前执行受管关闭。经用户桌面端验收后，默认目标集已包含该目标。Preview 冻结桌面端可执行文件、Harness 主目录、安装动作与本地 bundle 摘要；Apply 使用锁定桌面端自带的 Node 运行时处理 YAML，并调用其插件管理器完成首次安装。受管归档与色板存放在桌面 profile 下，启动 bundle 通过宿主主题 API 注册浅/深两套变体；Rollback 保留无关 profile 设置。见 [ADR 0022](adr/0022-deepseek-harness-theme-bundle.md)。

当前 Appearance policy（`2026-12-23.v25`，`oklch-tonal-ramp-v4-tinted` + 解耦排版与免管理员显示缩放）在 `2026-12-05.v20` 基础上引入纯 OKLCH 显色色调阶梯双模式配色引擎（保留清晰可辨的浅深主题色感、温和提亮的非荧光深色强调色、纯中性/极微同色温正文、锁定纯绿 `success` 防青蓝偏移与二分提速）、可选的 `typography` 维度（统一以 CSS `px` 输入，`terminal` 与 `matlab` 自动换算 `pt = px × 0.75`）、对称具名 CLI（`--seed-color` 与各排版/缩放项均可选）、全部 11 个目标的完整公开字体/字号/缩放适配（VS Code 家族 20 项字体键含 Markdown/Chat/Notebook、MATLAB 全局与 Live Editor 字体、GitHub Copilot 仅支持 v1.8.0+ `user_settings` + `terminal.fontFamily` + 始终自动套用最接近预设、DeepSeek Harness `0.3.0-rc.4` `engines.dsh` 兼容与 `--ds-font-family-code` / `--dsh-content-font-size-secondary`）、彻底移除 `cursor`，并将 Chrome 调整为纯本地写入且绝不修改任何云端同步开关。见 [ADR 0026](adr/0026-verify-antigravity-hub-background-cache.md) · [ADR 0027](adr/0027-continuous-seed-color-palette.md) · [ADR 0028](adr/0028-decoupled-typography-and-non-admin-scaling.md) · [ADR 0029](adr/0029-oklch-tonal-ramp-dual-mode-palette.md)。

Verify 逐项比对完整的浅/深产物与精确编辑器贡献，而非仅抽查代表性框体颜色。Preview 报告实际能力与生成值，不写入任何产物。私有 AI 字段、显式 `account_values` 云端主题覆盖、Chromium 内部派生色值及完整内嵌终端控制仍受限，且渲染效果仍标为未测。详见[字段证据](theme-field-coverage-evidence.md)。

根目录 `tests/` 校验 Plugin 封装与可独立安装的 Skill，`tests/runtime/` 使用 fixture 验证 Skill 运行时。根测试项目与 Skill 运行时使用各自独立的 uv 项目。

新事务记录哪些目标必须提供受管字段清单，并在回滚前校验清单摘要。显示器 ID 绑定和 Harness 升级路径见 [ADR 0030](adr/0030-transaction-scope-and-display-binding.md)。
