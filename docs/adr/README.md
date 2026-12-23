# 架构决策记录（ADR）

[English](README.en.md)

本目录以编号 Markdown 文件记录长期有效的架构决策，例如 `0001-skill-runtime-boundary.md`。

当某项决策改变模块边界、持久化契约、目标支持边界或可分发包结构时，应新增 ADR。常规实现说明仍保留在对应的架构文档或测试文档中。

每篇 ADR 应包含：

1. 背景（Context）
2. 决策（Decision）
3. 影响（Consequences）
4. 状态（Status）

历史设计与实施记录不会自动成为 ADR；仅将长期有效的架构决策沉淀到本目录。

关于字段覆盖、规范 Plan Palette 集合、面向用户的主题一致性、系统模式跟随、工作站 Plugin 边界以及基于证据的浅色文字可读性的已接受决策，分别记录在 [0001-theme-field-coverage-and-separation.md](0001-theme-field-coverage-and-separation.md)、[0002-plan-palette-single-source.md](0002-plan-palette-single-source.md)、[0003-user-facing-theme-coherence.md](0003-user-facing-theme-coherence.md)、[0006-mode-coherence-and-system-following.md](0006-mode-coherence-and-system-following.md)、[0007-workstation-plugin-boundaries.md](0007-workstation-plugin-boundaries.md) 与 [0008-light-text-evidence-and-readability.md](0008-light-text-evidence-and-readability.md) 中。

[ADR 0010](0010-evidence-backed-appearance-policy.md) 记录了固定版本的公开/已注册字段交集、带 Hash 的外观策略升级以及独立的历史 Rollback。它落实了明确的系统跟随与实心外观规格，同时不改写早期决策记录。

[ADR 0012](0012-single-plugin-package-layout.md) 记录了单插件源码布局以及可安装包的边界。

[ADR 0013](0013-cross-agent-plugin-distribution.md) 记录了受支持的分发渠道与共享 Skill package。

[ADR 0014](0014-windows-desktop-wallpaper-mode-matching-and-palette-refinement.md) 记录了 `IDesktopWallpaper` 多显示器同步与校验、无后台常驻进程的有效 Windows 模式匹配、OKLCH 色板层级与 ANSI 细化，以及 Windows Terminal 浅色主题修复。

[ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.md) 记录了用于原生任务栏强调色显示的 Windows 自定义模式（`SystemUsesLightTheme = 0`，保留 `AppsUseLightTheme`）、跟随应用模式的壁纸匹配、满足 `>= 3:1` 图标对比度的真实 8 槽位 RGB0 `AccentPalette`、Zen 色板层级与边框细化、跟随系统的 Windows Terminal 与自适应 PSReadLine 语法配色，以及跨目标可靠性修复。

[ADR 0016](0016-matlab-desktop-mlsettings-target.md) 记录了新增 Windows MATLAB 桌面端（`matlab`，`>= R2025a`，以 `R2026a` 为基线）Target，采用离线原子更新 `matlab.mlsettings`、`Live-process write guard`、字段级 Rollback、如实报告 `partial`（不修改安装包），并保留 `GraphicsTheme` 及功能开关。

[ADR 0017](0017-mode-independent-single-value-surfaces.md) 记录了将所有单值且不自动切换的输出（Windows 壁纸、桌面兜底底色、`AccentColorInactive`、Shell 强调色及 Antigravity `hubSurfaceBackgroundColor`）改为基于 `Seed Color` 的模式无关 OKLCH 派生，退役 `Effective Windows mode`，使切换 `AppsUseLightTheme` 后无需重跑 `sync` 或引入后台守护进程即可继续通过 `verify`。

[ADR 0018](0018-chrome-native-preferences-dynamic-theme.md) 记录了用离线原子更新 Google Chrome 原生 `Preferences`（由 `Seed Color` 编码的 `user_color2`、`kTonalSpot`、支持系统浅深热切换的 `color_scheme2 = 0`）替代 Chrome 的双 Manifest V3 静态主题扩展，配备失效封闭的 `Live-process write guard`、字段级 Snapshot/Rollback、单活动 Profile 冻结、如实的 Chrome Sync 提示，并将 `APPEARANCE_POLICY` 升至 `2026-11-24.v10`。

[ADR 0019](0019-managed-process-shutdown-and-reliability.md) 记录了为 `chrome` 与 `matlab` 引入写入阶段默认的 `Managed process shutdown`（3 秒优雅退出超时、强制终止、不自动重启、失效封闭兜底），将 Chrome 清理范围扩展至新标签页自定义背景键，修复 `_sync()` 跳过目标的校验逻辑与 Windows 只读壁纸回滚，冻结 `chatgpt-app` 实例，将 `antigravity`/`chatgpt-app`/VS Code 家族回滚升级为原子/字段级，新增保留注释且具安全回退的 JSONC 补丁逻辑，优化双模式色板生成，并将 `APPEARANCE_POLICY` 升至 `2026-11-25.v11`。

[ADR 0020](0020-chrome-theme-sync-isolation.md) 记录了自动条件式 `Chrome theme sync isolation`（设置 `sync.keep_everything_synced = false` 并保留标准同步类型、`sync.themes = false`、`sync.data_type_status_for_sync_to_signin.themes = false`，强制删除 `browser.theme.saved_local_theme`，严格 `Verify` 漂移检测，字段级 `Rollback`，不改动非同步 Profile 且不触碰 `Secure Preferences`/`Sync Data`/`account_values`），并将 `APPEARANCE_POLICY` 升至 `2026-11-25.v12`、`_INVENTORY_VERSION` 升至 `2026-11-25.v6`。

[ADR 0021](0021-github-copilot-desktop-preset-matched-target.md) 记录了新增 Windows GitHub Copilot 桌面端（`github-copilot`，以 `v1.5.0` 为基线）Target，采用 `Preset-matched theme`（在 59 个内置双模式预设上进行确定性 OKLCH 匹配）、针对 `github.exe` 的 `Managed process shutdown` 与失效封闭 `Live-process write guard`、在 `data.db` 中执行 SQLite `app_state` 行/字段级 `Apply` 与 `Rollback`、如实报告 `partial`（`preset_approximated`），并将 `APPEARANCE_POLICY` 升至 `2026-11-29.v13`、`_INVENTORY_VERSION` 升至 `2026-11-29.v7`。

[ADR 0022](0022-deepseek-harness-theme-bundle.md) 记录了官方 Windows 版 DeepSeek Harness 的启动加载主题组件、确认后 Apply 安装、受管关闭与系统外观设置，并已纳入默认同步。

[ADR 0023](0023-centralize-plugin-distribution.md) 记录了通过共享公共插件市场分发、已有安装的过渡路径以及随包交付的个人品牌标识。

[ADR 0024](0024-bind-theme-compatibility-to-plan.md) 记录了与 Plan 绑定的 Chrome 同步隔离以及与版本绑定的 GitHub Copilot 主题更新与回滚的已接受设计。已验证的 Copilot Apply 基线为 v7。

[ADR 0025](0025-isolate-chrome-theme-sync-for-primary-account.md) 记录 Chrome 主账号的主题同步隔离、按账号回滚和重启验收要求。

[ADR 0026](0026-verify-antigravity-hub-background-cache.md) 记录 Antigravity Hub 启动背景缓存的回写行为与校验规则。

[ADR 0027](0027-continuous-seed-color-palette.md) 记录全 sRGB 连续配色、目标验收边界及旧 Plan／快照的兼容性切断。

[ADR 0028](0028-decoupled-typography-and-non-admin-scaling.md) 记录解耦的字体/字号与免管理员显示缩放架构、全新对称 CLI、全部 11 个目标的排版与缩放边界、移除 `cursor`，以及 Chrome 一律不改写云端同步开关的本地化策略（取代 ADR 0020/0025 的同步开关自动修改）。

[ADR 0029](0029-oklch-tonal-ramp-dual-mode-palette.md) 记录纯 OKLCH 显色色调阶梯双模式配色引擎（`oklch-tonal-ramp-v4-tinted`）、清晰显色的浅深表面、温和提亮的自然强调色、移除遗留 HLS 固定冷蓝正文、禁止绿色语义色漂移至青蓝、二分求解提速及默认示例色改用标准绿 `#008000`。

[ADR 0030](0030-transaction-scope-and-display-binding.md) 记录显示器选择冻结、字段级恢复校验和可回滚的 Harness 组件升级。
