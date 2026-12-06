# ADR 0016：基于离线 `matlab.mlsettings` 与活跃进程写保护的 MATLAB 桌面端（`matlab`）Target

[English](0016-matlab-desktop-mlsettings-target.en.md)

## 状态

已接受 — 2026-11-22；扩展 [ADR 0006](0006-mode-coherence-and-system-following.md) 与 [ADR 0010](0010-evidence-backed-appearance-policy.md)。

## 背景

从 MATLAB R2025a 起（本地已在 R2026a / `26.1.0.3203278` 上验证），MathWorks 用基于 Web 的桌面替代了旧版 Java Swing 桌面（`matlab.prf`），并将用户偏好存储在 `%APPDATA%\MathWorks\MATLAB\<release>\matlab.mlsettings`（一个包含 `fsroot/settingstree/.../settings.json` 与 `metadata/filesystemManifest.xml` 的 OPC ZIP 归档文件）中。

在隔离的 `MATLAB_PREFDIR` 下对 R2026a 进行的实验确立了四项约束：

1. **存在双模式内容/语法颜色，但窗口外壳固定**：`matlab.appearance.MATLABTheme` 支持 `"System"`（通过 `prefers-color-scheme` 跟随 Windows 浅/深色），颜色偏好面板在 `matlab.colors.DesktopColors`（`BackgroundColor`、`ForegroundColor`）与 `matlab.colors.SyntaxHighlightingColors`（语法、命令行窗口、Code Analyzer、`HighlightCurrentLineColor` 与 `LineColor`）中持久化独立的 `"light"` 与 `"dark"` 覆盖值，同时在 `matlab.colors.*`、`matlab.colors.commandwindow.*`、`matlab.colors.programmingtools.*` 与 `matlab.editor.displaysettings.*` 下镜像浅色模式 RGB `[R G B]`（`int32`）键。然而，Toolstrip、Header（`#004073`）、Sidebar 及窗口外壳 token 位于安装包内部（`toolbox/matlab/ui_themes/resources/themes.json`），不提供用户级覆盖。
2. **官方 CLI 与扩展不满足 One-Tone 的安全契约**：Windows 上的 `matlab -batch` 禁止修改设置；常规启动 MATLAB 会触发启动脚本与迁移副作用；而 MathWorks 的 `matlab-color-theme-extensions`（`.p` 脚本）将每个 JSON 文件绑定到单一 `DesktopTheme`（`Light` 或 `Dark`），缺乏干净的双模式 Snapshot/Rollback 语义。
3. **离线 OPC ZIP 补丁运行干净**：原子性地修补 `matlab.mlsettings`（更新目标 `settings.json` 条目与 `metadata/filesystemManifest.xml`）后，MATLAB 加载零警告（全部受管键的 `hasPersonalValue = 1`），且回滚后能干净恢复为 `hasPersonalValue = 0`。
4. **活跃进程覆盖风险**：正在运行的 `MATLAB.exe` 不会热重载外部对 `matlab.mlsettings` 的修改，且只要该运行会话写入任何无关设置（例如退出时保存布局或最近文件列表），就会将内存中的设置树重新序列化回磁盘，抹掉外部改动。

## 决策

1. **为已验证的 `>= R2025a` Web 桌面版本新增默认 Target `matlab`**：
   - 将 `matlab` 纳入默认 Target 集合（由 8 个扩展至 9 个）。未安装 MATLAB 的机器、旧版 Java 桌面版本（`<= R2024b`）、尚未生成 `matlab.mlsettings` 的未初始化安装，或无法识别的 `mlsettings` Schema（`fsroot/schema.json != "com.mathworks/settings/jsonschema/1-1-0"`）均安全报告 `skipped`。
   - 明确将该集成记录为**已验证的运行时 Schema**（以 R2026a 为基线），而非 MathWorks 官方公开文件格式承诺。
2. **单一 Active Target instance 发现（在 Preview 中冻结）**：
   - 在 Preview 中按确定性优先级解析唯一实例：（1）显式覆盖（`ONE_TONE_MATLAB_SETTINGS` 或 `MATLAB_PREFDIR`）；（2）通过 `HKLM\SOFTWARE\MathWorks\MATLAB\*`（`MATLABROOT` + `VersionInfo.xml`）与 `%APPDATA%\MathWorks\MATLAB\R20*` 发现的、拥有有效 `matlab.mlsettings` 的最新已验证 `>= R2025a` 版本（跳过归档内声明的 `release` 与目录/注册表版本不一致的候选）。将 `settings_path` 与 `matlab_root` 规范化为绝对路径，并将 `settings_path` 与 `release` 一并持久化到带 Hash 的 Plan 中；只要目标包含 `"matlab"`，`load_plan()` 就要求存在冻结的 `target_instances["matlab"]` 条目（且提供 `target_instances` 时 `build_target_adapters()` 绝不回退到实时发现）。Apply、Verify 与 Rollback 强制校验未重定向的绝对路径（拒绝解析后与冻结路径不一致的符号链接或联接点）以及精确版本匹配，绝不凭空伪造新的 `matlab.mlsettings`。
3. **受管颜色边界、对比度保护、零安装包改动与如实 `partial` 状态**：
   - 绝不修改 MATLAB 安装文件（如 `themes.json`）。将窗口外壳报告为 `unsupported`，`rendering_verification = untested`，并将整体已验证目标状态报告为 `partial`。
   - 设置 `matlab.appearance.MATLABTheme = "System"`，并写入 `DesktopColors`、`SyntaxHighlightingColors`（含 `HighlightCurrentLineColor` 与 `LineColor`）的浅/深覆盖值以及浅色模式 RGB 镜像键。在全部受管 MATLAB 背景上强制执行 WCAG 对比度约束（`ForegroundColor`/`CodeColor`/`NormalColor` 在 `BackgroundColor` 与 `HighlightCurrentLineColor` 上 `>= 7:1`；所有语法/输出/Code Analyzer 文字颜色在 `BackgroundColor`、`HighlightCurrentLineColor`、`AutofixHighlightColor` 与 `VariableHighlightColor` 上 `>= 4.5:1`）。保留 `matlab.appearance.figure.GraphicsTheme`、字体、功能开关（`HighlightCurrentLine`、`ShowLine`、`HighlightAutofixes`、`AutomaticallyHighlightVariables`、`ShowVariablesWithSharedScope`）及全部无关设置。
   - 每次操作仅将 `matlab.mlsettings` 读入内存校验一次（`io.BytesIO(raw_bytes)`）；确保 `Apply` 读取的归档摘要与该事务 `Snapshot` 捕获的摘要完全一致（`snapshot_sha256`）；并在 `os.replace` 前的防护中先执行最终进程检查，随后紧接在 `os.replace` 之前再次确认冻结路径未被重定向且磁盘字节仍与已校验输入一致（防止在快照、校验、进程枚举与替换之间发生 TOCTOU 归档替换）。在写入或校验前严格验证 ZIP 成员唯一性（拒绝重复条目名）、`metadata/mwcorePropertiesReleaseInfo.xml` 中的 `<release>`（拒绝无效/空值而不回退至目录名）、`metadata/filesystemManifest.xml`（根标签、子标签、路径唯一性与目标文件存在性）及所有受管 `settings.json` 组（含严格布尔 `hasValue`、标量/向量 `isVector` 形态与值编码）；损坏的归档采用失效封闭处理而不覆盖原始字节；当 Plan 锁定的实例损坏时，`Verify` 报告 `failed`（而非 `skipped`），并要求每个受管设置均具备 `hasValue = true` 及预期的 `isVector`。
4. **失效封闭的 `Live-process write guard` 与幂等回滚语义**：
   - `Preview` 与 `Verify` 严格保持只读，绝不启动 MATLAB。
   - 在 `Apply` 或 `Rollback` 写入 `matlab.mlsettings` 之前——以及关闭临时 ZIP 后、紧接 `os.replace` 之前（随后进行最终路径/字节一致性复核）——通过带显式 ctypes 原型的 Win32 进程枚举检查 `MATLAB.exe` 是否正在运行，并采用**失效封闭**处理（要求 `Process32NextW` 以 `ERROR_NO_MORE_FILES` 终止；错误码 `0` 或任何其他枚举错误均阻止写入）。绝不杀死用户进程或在退出时必被覆盖的情况下静默写入磁盘：`Apply` 返回 `skipped`（`changed = false`）并明确提示关闭 MATLAB 后重试，而 `Rollback` 失效封闭返回 `failed`，避免误导用户以为回滚成功。
   - `apply_plan` 区分写入前中止（`changed = false` 且 `aborted_before_write = true`，以及 `changed = false` 的 `skipped`）与写入后失败，仅对后者执行 `auto_rollback`，避免补偿逻辑覆盖并发改动；`TransactionStore.rollback` 跳过未触动（跳过或写前中止）或已校验恢复的 Target（防止重试回滚时覆盖恢复后的用户编辑），且若零个 Target 被回滚仍报告 `FAILED`；`TransactionStore.latest_transaction_id()` 跳过零修改或已完全自动补偿的失败事务，使 `rollback --latest` 仅选中可恢复的事务。
5. **绑定至 Snapshot 路径的子键级 Rollback**：
   - Snapshot 同时记录原始 `matlab.mlsettings` 归档与每个受管设置键应用前的精确状态（`present + value` 或 `absent`）；对于 `DesktopColors` / `SyntaxHighlightingColors`，记录到每个受管的 `mode -> subkey` 条目。
   - Rollback 以 Snapshot 的绝对 `settings_path` 为权威依据（拒绝将冻结快照路径重定向到其他文件的符号链接/联接点，以及即便版本相同但绑定到不同路径的 Adapter 或元数据），在该 `matlab.mlsettings` 内执行**字段级与子键级恢复**（含即时兼容缺少 `kind`/`modes` 的旧快照），完整保留 Apply 之后的无关用户改动——包括无关设置（`RecentFileList`、布局）以及在 `DesktopColors` / `SyntaxHighlightingColors` 中新增的非受管颜色。
6. **将 `APPEARANCE_POLICY` 版本号升至 `2026-11-22.v8`**：
   - 在 `APPEARANCE_POLICY` 中记录 `matlab` 的外观与对比度保护策略并升级版本号，使旧 Plan（含 `v7`）必须重新执行 Preview，而历史 Transaction Rollback 仍保持独立。

## 影响

- Windows MATLAB R2025a+ 用户在不改动 MATLAB 二进制文件、不运行后台守护进程的情况下，即可获得跟随 Windows 应用模式自动切换的浅/深色内容、编辑器、命令行窗口与语法配色协调效果。
- Toolstrip 与标题栏外壳保持原生浅/深色，并如实呈报为 `partial` / `unsupported`。
- 正在运行的 MATLAB 会话免受静默数据丢失或主题被覆盖的风险，且回滚主题绝不会抹掉 Apply 之后产生的最近文件记录或布局修改。

## 否决方案

- **调用 `matlab -batch` 或启动 MATLAB 通过 `settings` API 写入**：否决，因为 Windows 上 `-batch` 明确禁止修改设置，且常规启动会改变状态并执行启动脚本，破坏只读 Preview/Verify 与干净的事务边界。
- **仅生成 `matlab-color-theme-extensions` JSON 产物供手动导入**：否决作为主方案，因为每个 JSON 只能绑定单一 `DesktopTheme`，缺乏与其他桌面 Target 对等的双模式 Snapshot/Rollback 能力。
- **Rollback 时整文件替换 `matlab.mlsettings`**：否决，因为会丢弃 Apply 之后的无关用户改动（`RecentFileList`、窗口布局、Toolstrip 偏好）。
- **修补 `toolbox/matlab/ui_themes/resources/themes.json`**：否决，因为修改应用程序安装包违反 One-Tone 的安全边界，且会在 MATLAB 更新时失效。
