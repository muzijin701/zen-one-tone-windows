# ADR 0028：解耦的字体字号、免管理员显示缩放与本地化 Chrome 策略

[English](0028-decoupled-typography-and-non-admin-scaling.en.md)

## Status

已接受（2026-12-23）。本决策保持 [ADR 0012](0012-single-plugin-package-layout.md) 的单插件单 Skill 自包含边界，扩展 [ADR 0027](0027-continuous-seed-color-palette.md) 的 Plan 与 Appearance policy 契约，并**取代** [ADR 0020](0020-chrome-theme-sync-isolation.md) 与 [ADR 0025](0025-isolate-chrome-theme-sync-for-primary-account.md) 中关于自动修改 Chrome 云同步开关的决定。

## Context

在 Windows 11 英文界面（`en-US`）环境下，仅统一配色无法解决浏览器与桌面应用的中文字体回退、字号不统一以及屏幕缩放一致性问题。将字体管理拆成独立插件或第二个 Skill 会导致重复维护约 11 个目标的适配器与进程关闭守卫，并在先后修改同一配置文件（如 Chrome `Preferences`、VS Code / Terminal `settings.json`）时产生回滚冲突。同时，Chrome 158 的「In your Google Account」模式下，字体与大量通用浏览器设置共处 `Settings`（`preferences`）同步大类，离线改写同步开关既可能误伤用户其他浏览器设置的云同步，也无法将本地修改直接推送到 Google 云端；Windows 11 则禁止无管理员权限修改全局系统字体族，但原生提供免管理员的 `TextScaleFactor` 与活动显示器实时 DPI 缩放接口。

## Decision

1. **留在单插件单 Skill 中，并将配色与排版/缩放解耦**：在 `zen-one-tone-windows` 内新增独立可选的 `typography` 维度（`sans_font`、`mono_font`、`serif_font`、`ui_font_size`、`code_font_size`、`windows_text_scale`、`display_scales`、`antigravity_font`、`copilot_ui_scale`、`copilot_code_scale`），与可选的 `seed_color` 共同纳入同一个 `Plan`、Hash 与事务回滚账本。未请求的维度保持原样。
2. **全新对称命令行接口**：`preview` 与 `sync` 统一采用具名参数（`--seed-color` 与各字体/字号/缩放选项均可选，至少提供一项），不再强制要求主色位置参数；将 `APPEARANCE_POLICY` 升级至 `2026-12-23.v21`，`_INVENTORY_VERSION` 升级至 `2026-12-23.v9`。
3. **全面覆盖 11 个实证目标并移除 `cursor`**：全部 11 个受支持目标均纳入实证边界（包含 Windows 免管理员 `TextScaleFactor` 与活动显示器 DPI 缩放、MATLAB `R2026a` `codefont`、Antigravity `jetski.typeface` 离散三档、DeepSeek Harness 实证 CSS token 与 GitHub Copilot 缩放控字号）；彻底移除不再支持的 `cursor` 特判与活跃文档条目。
4. **Chrome 一律不修改云同步开关**：无论是主题色还是字体/字号，Chrome 适配器仅离线原子修改本地 `Preferences` 的主题与 `webkit.webprefs`（`Zyyy` + `Hans`），绝不改写 `sync.themes`、`sync.preferences` 或 `sync.selected_types_per_account`。`Verify` 检测 `account_values` 是否存在云端覆盖冲突并如实提示。
5. **Skill 交互改为设计树分轮提问（不强制宿主弹窗）**：重写 `SKILL.md`，在用户输入不全时按设计树分轮提问并附推荐默认值，兼容所有 CLI 与桌面端 Agent 宿主。

## Consequences

- 用户可以在同一个可验证、可回滚的事务模型下单独调配色、单独调字体字号/屏幕缩放，或一次完成全部外观统一，彻底消除跨工具改同一配置文件的回滚冲突。
- 旧命令行（位置参数 `preview '#22C55E'`）与旧版 Plan（`v20` 及更早）不再兼容，须改用具名参数重新 Preview；现有事务回滚继续基于快照独立运行。
- Chrome 用户在开启「主题」或「设置」云同步时，本地修改不会被工具擅自断网或关闭同步；若云端存在同字段覆盖，`Verify` 会明确提示，由用户自行决定是在 Chrome 内修改云端还是手动调整同步开关。
