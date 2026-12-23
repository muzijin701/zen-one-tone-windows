# 测试说明

[English](testing.en.md)

## 默认验证

在仓库根目录运行：

~~~powershell
uv run --locked --isolated pytest
uv run --project plugin/skills/zen-one-tone-windows one-tone --help
git diff --check
~~~

根项目是测试工具链。`tests/` 校验打包后的 Plugin 与独立 Skill，`tests/runtime/` 包含运行时测试和 fixtures。`zen-one-tone-windows` Skill 的启动器与运行时归属在 `plugin/` 目录下。

## 主题字段工作的必备覆盖

- Palette 测试覆盖浅色和深色双模式、精确 Seed Color 锚点保留、区分的表面角色、被动区域分离以及交互边界分离。
- 回归主色 `#608000`、`#608003` 与 `#6768DD` 通过 Plan 创建校验按钮文字对比度；中灰与单通道邻近色覆盖双模式下预测文字的稳定性、可读性与正文区分度。
- Palette 测试还覆盖纯 OKLCH 显色色调阶梯（`oklch-tonal-ramp-v4-tinted`，[ADR 0029](adr/0029-oklch-tonal-ramp-dual-mode-palette.md)）、Theme anchor 色相保持、标准绿 `#008000` 清晰显色的浅深表面（浅色不冷灰发青、深色不发黑）、温和提亮的非荧光深色强调色与自然彩度、中性种子全部文字角色彻底纯中性（无 HLS 冷蓝偏色）、绿色 `success`/`success_text` 锁定纯绿区间（`H <= 150°`，无青蓝漂移），以及红、黄、青与近黑等极端 Seed Color。
- Palette 与 Plan 测试同时验证 Mode coherence：显式浅/深 Accent 保持同一 Seed Color 身份，对应大面积角色的 OKLCH 明度差在 `0.75` 以内，普通表面不坍缩为近白/近黑，并拒绝不一致的持久化 Mode 配对。
- 浅色模式密集正文使用不透明主文字角色，并在实际表面上达到 `7:1` 对比度；弱化、透明及语义状态颜色仅限次级或状态字段，在适用处沿用 `4.5:1` 目标。
- Plan 测试覆盖双模式 Palette、字段能力预期、拒绝旧版 Appearance policy、冻结 Target 实例校验以及稳定的 Plan Hash。
- DeepSeek Harness 测试覆盖默认 Preview 与 sync 选择、首次安装、后续 Apply 复用、仅在写入前执行受管关闭、fail-closed 退出检查、只读 Verify、回滚与补偿、保留后续字体修改、已知主题冲突以及浅/深文字与焦点对比度。复用检查接受使用不同 gzip 实现压缩的相同 bundle 载荷，并拒绝截断或被篡改的载荷。单元测试使用带命令替身的隔离 profile；随附桌面端安装器可在临时 Harness 主目录与包存储下单独冒烟测试。默认同步启用前已由用户完成 Windows Desktop `0.2.2-rc.5` 验收，见[验收用例](specs/2026-11-29-deepseek-harness-desktop-theme-target.md)。
- Windows 测试覆盖与模式无关的单值输出（`Background`、步进 `AccentColorInactive`、真实 8 槽 RGB0 `AccentPalette`、`SystemUsesLightTheme = 0` 自定义模式）、保留应用模式/自动取色/高对比度设置、跨 `AppsUseLightTheme` 切换无需重跑 Apply 的 `verify` 不变性、多屏壁纸快照/回滚（含对只读系统壁纸的非破坏处理与被删后恢复）、`64x64` 原子 PNG 壁纸生成、回滚时调用 `refresh_theme()`，以及 `>= 3:1` Shell 强调色 / `>= 4.5:1` 桌面表面白字对比度。
- Windows Terminal 测试覆盖配对的 Scheme 与窗口主题（`>= 1.16`/`>= 1.17` 上按 `{"light": "One Tone Light", "dark": "One Tone Dark"}` 跟随应用模式）、JSONC 注释解析与保注释 `settings.json` 修补、所有 Profile 条目、所有公开颜色字段、标签页/标签栏/窗口字段、Win32 版本发现，以及自适应浅/深 PSReadLine 预测色与核心语法色。
- VS Code、TRAE 与 Antigravity IDE 测试覆盖 JSONC 解析与保注释修补、标准公开 Workbench 字段清单（`window.activeBorder`、`window.inactiveBorder`、`editor.selectionForeground`、`gauge.*`）、扩展 TextMate `tokenColors`、Git 装饰字段、精确贡献的浅/深主题标签、启用自动检测设置、`vscode` 验证通过报 `ok`（`trae`/`antigravity-ide` 报 `partial`）、标准 C 盘优先、便携 `data/` 镜像同步，以及保留 Apply 后用户设置与新装扩展的原子字段/条目级回滚。
- ChatGPT App（`chatgpt-app`）测试覆盖全部已验证 v1 颜色字段（`accentSource = custom`、`contrast = 100`、`opaqueWindows = true`）、安全初始化缺失主题表、内联 `semanticColors` 替换、修复双模式主题下的 fonts 表、冻结 Plan `config_path`，以及保留未知配置键与已有字体值的原子回滚。
- Antigravity（`antigravity`）fixture 覆盖跟随系统模式、双模式主题种子表与 Hub 背景缓存。Verify 接受启动兜底色与任一计划背景色，并拒绝无关缓存色或主题种子漂移。事务 fixture 模拟 Apply 与 Verify 之间的宿主刷新；字段级 Rollback 恢复已保存设置并保留 Apply 后的无关修改。
- MATLAB（`matlab`）测试使用 fixture OPC ZIP `matlab.mlsettings` 归档与注入的进程探测/关闭替身（绝不启动或终止真实 MATLAB，也不触碰真实 `%APPDATA%`），覆盖版本/schema 门控（`>= R2025a`，跳过 `<= R2024b`/未初始化/未知 schema，拒绝无效 XML `<release>` 且不回退目录名，拒绝无效或缺失的冻结 `matlab` Plan 实例且不回退实时探测）、跨工作目录变化的绝对路径冻结、逐事务 Snapshot-to-Apply 摘要连续性（`backup_dir/matlab-state.json` 的 `snapshot_sha256`，单适配器跨交错事务复用亦安全）、单次读取校验 + 单次读取结论/`target_instance` 一致性 + 枚举后 `os.replace` 前字节一致性/未重定向路径守卫（阻止最终进程检查前后的并发归档替换）、写前中止与替换后失败区分（`aborted_before_write = true` 跳过 `auto_rollback` 以保护并发编辑，而 Apply 或 Rollback 替换后出错则记录 `changed = true` 并保持可补偿/可恢复；`detect`/`snapshot` 在 `apply` 前失败的目标在多目标回滚时跳过）与版本不匹配拒绝、发现优先级（`ONE_TONE_MATLAB_SETTINGS` > `MATLAB_PREFDIR` > 最新注册表/AppData 并校验目录与归档版本匹配）、严格的 ZIP 重复成员/不支持压缩（`NotImplementedError`）/未知 XML 编码（`LookupError`）/manifest 与分组路径一致性/布尔 `hasValue`/`isVector` 形态及损坏 fail-closed 保护（Apply 后损坏时 `Verify` 报 `failed`）、双模式 `DesktopColors`/`SyntaxHighlightingColors`（含 `HighlightCurrentLineColor` 与 `LineColor`）+ 浅色 RGB 镜像 + `filesystemManifest.xml`、`Verify` 拒绝 `hasValue = false`、多主色下正文 `>= 7:1` 与语法 `>= 4.5:1` 的 WCAG 对比度（覆盖 `BackgroundColor` 与全部高亮背景）、策略版本门控、`Managed process shutdown`（优雅 3 秒 -> 强制结束 -> 不重开 -> 对 `unknown`/存活进程 fail-closed）与 `Live-process write guard`（入口与 `os.replace` 前 TOCTOU 守卫、含 `Process32NextW` 返回 `FALSE` 且错误码 `0` 的 Win32 进程枚举失败、快照后重启竞态、缺 MATLAB 的多目标回滚、重试跳过已恢复目标、`rollback --latest` 跳过零修改或已自动补偿失败事务）、如实 `partial` 报告（`desktop.chrome = unsupported`、`rendering_verification = untested`），以及绑定 Snapshot 路径的子键级 Rollback（拒绝符号链接/联接点重定向路径与不匹配适配器路径，兼容无 `kind`/`modes` 的旧快照），保留 Apply 后用户修改（`RecentFileList`、开关及 `DesktopColors`/`SyntaxHighlightingColors` 中的未受管颜色）与 `GraphicsTheme`。
- Chrome 测试使用 fixture `Preferences` 与 `Local State` 文件及注入的进程探测/关闭替身（绝不启动/终止真实 Chrome，也不触碰 `%LOCALAPPDATA%`），覆盖有符号 32 位 ARGB `user_color2` 编码、单一活动 Profile 发现优先级（`ONE_TONE_CHROME_PREFERENCES` > `Local State` `profile.last_used` > `Default`，含带空格名称如 `Profile 1` 及路径穿越名称的安全回退）、对受管主题/NTP/覆盖键与 `webkit.webprefs` 字体/字号键（同时写入 `Zyyy` 全局与 `Hans` 简体中文脚本）执行 `detect -> snapshot -> apply_with_backup -> verify` 同时保留书签与无关设置、本地只写策略（绝不修改 `sync.themes`、`sync.preferences`、`sync.keep_everything_synced`、`sync.selected_types_per_account` 或 `Secure Preferences`，并对 `account_values` 主题/字体云端覆盖保留 `sync_caveat` 提示）、严格非布尔整型校验与只读漂移/损坏失败、`Managed process shutdown`（优雅 3 秒 -> 强制结束 -> 不重开 -> 对 `unknown`/存活进程 fail-closed）与 `Live-process write guard`（入口、`os.replace` 前竞态、Win32 `Process32NextW` 错误 0 失败、并发篡改 `aborted_before_write`、符号链接/联接点重定向拒绝），以及绑定 Snapshot 路径的字段级 Rollback（仅恢复本次事务触及的键并清理新建空容器，保留 Apply 后编辑，兼容含旧版同步键的 `v10`/`v11` 快照，拒绝旧版 MV3 扩展快照）。
- GitHub Copilot 桌面端（`github-copilot`）测试使用 fixture SQLite `data.db`（含 v1.8.0+ `user_settings`、`app_state` 与 `sessions` 等无关业务表）与注入的进程探测/关闭替身（绝不启动/终止真实 `github.exe`，也不触碰 `%USERPROFILE%\.copilot\data.db`），覆盖 59 套预设目录完整性、确定性 OKLCH 预设匹配（有彩色与中性主色，即使超出容差也始终自动选择并应用最近预设）、发现优先级（`ONE_TONE_GITHUB_COPILOT_DATA_DB` > `COPILOT_HOME/data.db`（含 Scoop 联接点规范化解析）> `%USERPROFILE%\.copilot\data.db`）、缺失数据库/表（含不含 `user_settings` 的旧版 v1.6.0 库）/损坏 JSON/未验证 schema 时的 fail-closed 跳过、v1.8.0+ `user_settings`（`appearance.theme.name`/`appearance.theme.mode`/`appearance.terminal.mode`/`terminal.fontFamily`）与 `app_state`（`theme-app-state-v1` 的显式或由 `16px` 基准推导的 `uiFontScale`/`codeFontScale` 及 `native-first-paint-theme-v1`）、Apply 时安全插入缺失行并在 Rollback 时删除、只读 `verify`（`partial`、`preset_approximated = True`、`AppsUseLightTheme` 不变性、漂移与 Plan 后损坏检测）、`Managed process shutdown` + `Live-process write guard` + 并发快照篡改 `aborted_before_write`、符号链接/路径不匹配拒绝，以及保留 Apply 后无关 `user_settings`/无障碍编辑与业务行的字段级 Rollback。
- 字体、字号与免管理员显示缩放回归（`tests/runtime/test_typography.py`）覆盖纯字体/缩放 Plan（`seed_color = None`）、空请求拒绝、Plan Hash 篡改检测、规范 CSS `px` 到 Terminal（0.5pt 精度）与 MATLAB（整数 pt）自动换算、启动器 `scripts/run_one_tone.py` 默认精简 JSON 输出与 `--verbose` 原始输出，以及全部 11 个目标的 Preview → Apply → Verify → Rollback（含 Windows `TextScaleFactor` 与 `InMemoryDesktopBackend` 多屏实时缩放及非法缩放 fail-closed、Terminal MSIX `WindowsApps\wt.EXE` 的 `Get-AppxPackage` 版本回退与 `px -> pt` 换算、VS Code 家族全部 20 项公开字体/字号键并跳过 VSIX 且同步便携镜像、ChatGPT App `11–24px` 钳制、Antigravity App 离散 `jetski.typeface` 与双处 `fontSize` 同步、MATLAB 全局 `codefont`（`int32` pt，保留 `Style`）及 Live Editor `editor.code`/`editor.normal`（纯数字字符串 pt）、DeepSeek Harness `0.3.0-rc.4` 与 10 项 CSS 排版 Token（含 `--ds-font-family-code` 与 `--dsh-content-font-size-secondary`）、GitHub Copilot v1.8.0+ `user_settings.terminal.fontFamily` + `theme-app-state-v1`）。见 [ADR 0028](adr/0028-decoupled-typography-and-non-admin-scaling.md)。
- Transaction 与 CLI 测试覆盖 `sync`（为未触及的 skipped 目标保留 `skipped` verify 状态）、`rollback --latest`、逐 Target Snapshot、操作持久化、补偿、回滚行为以及 JSON 安全的二进制报告值。

## 测试风格

公开覆盖回归使用独立 fixture，包含 971 个公开文档化的 VS Code ID、35 条 alpha 约束以及从源码提取的 1.107.1/1.140.0 注册集；生成集合必须精确匹配适用交集，排除两个仅限高对比度的字段（`contrastBorder`、`contrastActiveBorder`）。数值回归校验实际合成后的查找背景、按钮/输入框悬停配对、聚焦图标、可区分的 Diff/Merge 区域以及不透明主正文。字体、高对比度、光标/字形与未知偏好保持不变。独立分发的 Skill 包中必须包含运行时 JSON。

Diff 回归在两套编辑器基线与双模式下都将词级高亮合成到行底色之上，检查正文达到 `7:1`、语义 token 与 TextMate scope 达到 `4.5:1`，且填充透明时词边框达到 `3:1`。Git 边栏标记必须互不混淆，活动缩进参考线须比普通参考线更清晰。Windows 回归校验相近深色主色下的标题栏明度顺序以及 7 个主 `AccentPalette` 槽位的降序亮度（包含在纯黑处打平的情形）；即使在 `#2D2D2D` 与 `#2E2E2E` 这类极近色下，非活动标题栏仍须与相近活动色保持可辨步差。

Windows 回归涵盖混合应用/Shell 模式、启用或未知的高对比度、模拟 API 失败、实际 Shell 任务栏能力、透明度漂移以及缺失键恢复。Terminal 覆盖版本/平台门控、实心 defaults/Profile/unfocused 策略、移除固定 `tabColor` 与无效 Scheme `selectionForeground`、保留自定义主题偏好，以及默认选中 `One Tone Dark` 的两套原生变体。ChatGPT 测试修复缺失的语义/字体结构并验证系统外观及全部受管字段。编辑器发现测试覆盖转发/带版本启动器、commit 子目录 `package.json`、未知基线、标准 C 盘优先 + 便携镜像，以及精确贡献路径/类型/标签；任何非框体/token 漂移都会在不写入的情况下令 Verify 失败。

Plan/Transaction 回归在创建 Transaction/Snapshot 之前即拒绝旧版 Appearance policy 和已变更字段契约，同时保持历史 Rollback 独立可用。Preview 必须报告实际能力状态与生成值。Python 编译通过 `uv run python -m compileall -q plugin/skills/zen-one-tone-windows/src` 检查，不安装额外类型检查器或新依赖。来源与视觉限制记录在[字段证据](theme-field-coverage-evidence.md)。

测试跨越最高可用边界并断言外部行为：

- 断言生成的 Palette 与 Plan 数据，而非私有颜色辅助函数调用。
- 断言 JSON、TOML 与 ZIP 产物，而非内部字典拼装。
- 断言 `AdapterResult` 状态与字段能力载荷，而非日志文本。
- 默认测试使用临时文件与 fake 注册表/桌面后端。
- 真实已安装应用仅在单独标记且说明风险的测试中触碰。

fixture 测试通过并不代表真实桌面 Target 渲染了每一个公开字段；人工截图仍是视觉验收的必要条件。

MATLAB R2026a 还会将 5 个受管 Programming Tools 颜色镜像写为 `isVector = false` 且带有效 `1×3 int32` RGB 载荷；测试覆盖接受该格式、Apply 时保留该标记、校验 RGB 数值、Rollback 恢复原项以及拒绝畸形载荷。

聚焦回归门禁还覆盖 TRAE Git 装饰、Windows Terminal PSReadLine 预测色、Windows 浅/深任务栏强调模式切换，以及带清晰活动磁贴白字的真实快速设置截图。当系统忽略请求的浅色模式显示时，任务栏注册表状态不得被视作视觉证据。

运行时 Plan 将 `light` 与 `dark` 两套 Palette 统一保存在规范字段 `palettes` 下；持久化中的旧版 `palette` 字段会被拒绝，而非猜测或迁移。`Plan.palette_for(mode)` 返回副本；单模式 Adapter 使用 Plan 选定模式，配对产物 Adapter 显式覆盖双模式。调用 `generate_palette(seed)` 的既有 v1 调用方保留原单色板结构，新的 Plan 与产物路径一律使用显式模式。

## 终端功能文字验收

[终端规格](specs/2026-10-05-terminal-readability.md)要求双模式下正文达到 `7:1`，其他功能文字在实际渲染背景上达到 `4.5:1`。从 Plan → Adapter → 配置/Transaction 的回归测试覆盖主色 `#00C853`、`#10B981`、`#FFD700`、ANSI 黑色上的主正文/白字、反色配对、语义区分与选区配对，并覆盖支持/老旧/未知宿主版本、defaults/Profile/unfocused 覆盖、只读漂移检测、含缺失字段的精确恢复以及 Profile 写入失败补偿。PowerShell 发现仅选择 `pwsh` 并校验 Core >= 7，绝不回退到 Windows PowerShell。

在 Windows Terminal 与 ChatGPT App 内嵌终端中运行随包 `scripts/terminal_readability_sample.py`。它仅输出合成的默认/ANSI16/ANSI256/RGB/应用背景/dim/反色组合，不读写任何配置。手工选中普通、ANSI、RGB 与 dim 样本。对已授权的真实 SSH 连接，用 PowerShell 7 通过 stdin 发送同一脚本，不复制配置也不安装远端工具：

~~~powershell
Get-Content -Raw .\scripts\terminal_readability_sample.py | ssh <existing-host> python3 -
~~~

对每种 宿主 × 本地/真实 SSH × 浅色/深色 × 三个主色 组合，同时检查真实的 Codex CLI 与已识别版本编辑器，覆盖正文、语法、路径、版本、状态栏、占位符、输入与选中文本。记录宿主/程序版本、实际显示前景/背景、对比度以及视觉通过/失败/未测结论。宿主修正不保证满足这些阈值，dim/选区合成必须以最终渲染色为准。配置 `verified`、诊断传输与捕获输出均不能替代该矩阵验收。

真实主题变更须遵循 `sync` 或 Preview → 确认 Plan Apply → 只读 Verify → Transaction Rollback，不得自动切换 Windows 主题模式。ChatGPT App 内嵌终端的完整 ANSI/原生修正因已验证用户 schema 无入口而保持不受支持。未识别的本地程序、缺失或损坏的远端 Codex CLI、或无法完成的视觉检查均须标为未测，不得宣称完整验收。当前实测与剩余门禁见[证据记录](terminal-readability-evidence.md)。仓库未配置类型检查器；Python 编译随 fixture 测试一并检查，不新增依赖。

## 主题兼容性回归

- Chrome 覆盖未登录与已登录 Profile 的本地只写策略（绝不修改任何 `sync.*` 开关与 `Secure Preferences`）、`account_values` 主题/字体覆盖提示以及兼容含旧同步键的历史快照回滚。见 [ADR 0028](adr/0028-decoupled-typography-and-non-admin-scaling.md)。
- ChatGPT App 覆盖仅含有效 `[desktop]` 表的首次初始化，以及保留后续对无关桌面设置、主题键和其他表修改的字段级 Rollback。
- GitHub Copilot 覆盖 v1.8.0+ `user_settings` 与 `app_state.theme-app-state-v1` 的首次写入、始终自动选择最近预设、对缺失 `user_settings` 表的旧版库 fail-closed 跳过，以及保留后续无关 `user_settings`/业务表编辑的字段级 Rollback。见 [ADR 0024](adr/0024-bind-theme-compatibility-to-plan.md)。

## 范围与恢复回归

将 Node.js 加入 PATH 后运行默认套件，即可在隔离的桌面配置中执行随包的 Harness `host.js`。没有 Node.js 时跳过两项注入测试。fixture 覆盖升级失败与恢复、清单损坏、Terminal 嵌套注释、Chrome 显式空值、Copilot 行内编辑与首屏漂移、高对比度、显示器热插拔和相邻主色。这些检查不涉及真实桌面渲染。
