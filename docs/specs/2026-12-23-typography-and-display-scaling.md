# 解耦的字体、字号与免管理员显示缩放规格

[English](2026-12-23-typography-and-display-scaling.en.md)

本规格定义 `zen-one-tone-windows` 新增的 **Typography profile**（字体族、字号、离散字体预设与 **Non-admin display scaling**）、Chrome 本地化不改同步开关策略、移除 `cursor` 目标、全新对称命令行接口，以及修复本机实测发现的适配器缺陷。架构取舍见 [ADR 0028](../adr/0028-decoupled-typography-and-non-admin-scaling.md)。

## 1. 目标与边界

1. **与配色完全解耦**：同一套 `Preview → Apply → Verify → Rollback` 事务模型同时支持「仅配色」「仅字体/字号/缩放」「配色 + 字体/字号/缩放」三种用法。不传某维度参数时，该维度字段 100% 保持原样。
2. **全新对称命令接口**：`preview` 与 `sync` 统一使用具名选项（至少传入 `--seed-color` 或任意一项字体/字号/缩放选项）：
   - 配色：`--seed-color '#RRGGBB'`
   - 字体与字号：`--sans-font`、`--mono-font`、`--serif-font`、`--ui-font-size`（CSS `px`，`8–72`）、`--code-font-size`（CSS `px`，`8–72`）
   - Windows 免管理员缩放：`--windows-text-scale`（`100–225`）、`--display-scale`（支持统一档位如 `125` 或按屏指定 `MonitorName=125`，可重复传入）
   - 离散/缩放目标显式项：`--antigravity-font`（`system` / `inter` / `google-sans`）、`--copilot-ui-scale`（`50–200`）、`--copilot-code-scale`（`50–200`）
   - 范围：`--targets`（默认全部 11 个支持目标；彻底移除 `cursor` 特判与文档支持条目）
3. **不修改 Chrome 任何云同步开关**：无论改主题色还是改字体/字号，均只修改本机 `Preferences`，绝不改写 `sync.themes`、`sync.preferences` 或 `sync.selected_types_per_account`；`Verify` 自动检查 `account_values` 冲突并如实提示。
4. **不修改 Windows 管理员注册表**：绝不写入 `HKLM` 字体替换或 `FontLink`；仅管理免管理员权限的 `HKCU\Software\Microsoft\Accessibility\TextScaleFactor` 与活动显示器实时 DPI 缩放。

## 2. 全部 11 个目标的字段映射

| 目标 | 字体族 / 离散预设 | 字号 / 缩放 | 说明与回滚边界 |
| --- | --- | --- | --- |
| `windows` | 不支持（免管理员约束） | `HKCU\Software\Microsoft\Accessibility\TextScaleFactor`；活动显示器 DPI 缩放（`DisplayConfigGetDeviceInfo(-3)` / `DisplayConfigSetDeviceInfo(-4)`） | Preview 冻结各屏名称、当前档位与允许档位列表；逐屏校验允许档位并即时生效与回滚 |
| `chrome` | `webkit.webprefs.fonts.{standard,sansserif}.{Zyyy,Hans}`（`sans_font`）、`serif.{Zyyy,Hans}`（`serif_font`）、`fixed.{Zyyy,Hans}`（`mono_font`） | `webkit.webprefs.default_font_size`（`ui_font_size`）、`default_fixed_font_size`（`code_font_size`） | 受管关闭 + 原子写入 + 字段级回滚（还原原始缺失/`null`）；绝不改写任何云同步开关 |
| `terminal` | `profiles.defaults.font.face`（`mono_font`） | `profiles.defaults.font.size`（`code_font_size` 自动按 `px × 0.75` 换算为 `pt`，保留 `0.5pt` 精度） | 保留单个 Profile 已有字体覆盖与 JSONC 注释；修复 MSIX `WindowsApps\wt.EXE` 版本探测回退 `Get-AppxPackage` |
| `vscode` / `trae` / `antigravity-ide` | 等宽：`editor` / `terminal.integrated` / `debug.console` / `chat.editor` / `notebook.output` / `editor.inlayHints` / `editor.inlineSuggest`；正文：`markdown.preview` / `scm.input` / `chat` / `notebook.markup` | 共 20 项公开字体与字号键（等宽用 `code_font_size`，正文用 `ui_font_size`） | JSONC 保注释修补并镜像便携目录；仅字体 Plan 不触碰 VSIX 扩展 |
| `chatgpt-app` | `desktop.appearanceLightChromeTheme.fonts.{ui,code}` 与 `desktop.appearanceDarkChromeTheme.fonts.{ui,code}` | `desktop.sansFontSize`、`desktop.pagesFontSize`（`ui_font_size`，`11–24`）；`desktop.codeFontSize`（`code_font_size`，`11–24`） | 字段级 TOML 更新与回滚，保留其他 `[desktop]` 与 `.fonts` 键 |
| `antigravity` | `app_storage.json["jetski.typeface"]`（`system` / `inter` / `google-sans`） | `config.json["userSettings"]["fontSize"]`（int）与 `app_storage.json["jetski.fontSize"]`（str） | 同步双文件字号；未传 `--antigravity-font` 时如仅传 `--sans-font` 诚实报字体族 `unsupported` |
| `matlab` | 全局 `matlab/fonts/codefont`（`mono_font`）与 Live Editor `matlab/fonts/editor/{code,normal}`（`mono_font` / `sans_font`） | 全局 `codefont.Size`（`1×1 int32` `mwdata`）与 Live Editor `editor.{code,normal}.Size`（纯数字字符串），均自动按 `round(px × 0.75)` 换算为 `pt` | 保留 `Style` 与其他设置组；维护 `filesystemManifest.xml`；沿用受管关闭与子键级回滚 |
| `deepseek-harness` | 通过 `dsh_bundle` 注入 `--dsw-font-family` / `--dsh-font-family-text`、`--dsw-font-mono` / `--dsh-font-family-code` / `--ds-font-family-code` / `--dsh-font-family-terminal` | `--dsh-content-font-size`、`--dsh-content-font-size-secondary`、`--dsh-code-font-size`、`--dsh-terminal-font-size`（共 10 项 CSS token） | 兼容实测 `0.2.2-rc.5` 与 `0.3.0-rc.4`（核验 `engines.dsh` 与内嵌插件 CLI）；支持仅字体或组合 Plan |
| `github-copilot` | `user_settings.terminal.fontFamily`（`mono_font`） | `app_state.theme-app-state-v1` 的 `uiFontScale`、`codeFontScale`（仅支持 v1.8.0+ `user_settings` + `theme-app-state-v1`，不再兼容 v1.6.0） | 配色始终自动选用最接近预设并报 `partial`；字号支持显式缩放或按 `16px = 100%` 换算（夹紧 `50–200`）；规范化 `COPILOT_HOME` Scoop 联接点 |

## 3. Skill 交互与验收

- 重写 [SKILL.md](../../plugin/skills/zen-one-tone-windows/SKILL.md)：采用设计树分轮提问（每轮仅问前置条件已齐的最小决策集合并给推荐默认值），不强制绑定宿主弹窗；输入已齐备时直接执行。
- 全部 11 个目标具备基于 fixture 的 Preview → Apply → Verify → Rollback 单元测试，覆盖仅配色、仅字体/缩放、组合 Plan、字段级回滚保留后续修改，以及上述 3 项本机 Bug 回归测试。
