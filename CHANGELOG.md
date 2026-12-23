# 更新日志

[English](CHANGELOG.en.md)

## v0.3.0 (2026-12-23)

### 破坏性变更

- `preview` 与 `sync` 改为对称具名参数（如 `--seed-color '#008000'`、`--sans-font`、`--mono-font`），不再接受旧版主色位置参数；升级至外观策略 `2026-12-23.v25`，旧版 Plan 需重新执行 `preview` 后再应用，已有事务的回滚仍独立可用。
- 移除 `cursor` 目标特判，并停止支持 GitHub Copilot 旧版 v1.6.0（`theme-settings-v2`），仅支持 v1.8.0+（`user_settings` + `theme-app-state-v1`）。
- Chrome 改为纯本地写入，不再自动修改任何云端同步开关（`sync.*`）；如存在 `account_values` 云端覆盖，`verify` 会明确提示。升级前如需恢复旧版改动过的同步开关，仍可使用历史事务回滚。

### 新增功能

- 新增与配色完全解耦的字体、字号与免管理员显示缩放能力，覆盖全部 11 个受支持目标：支持单独调配色、单独调字体/缩放或一次组合同步，未指定的维度与个人设置保持原样。
- Windows 支持免管理员辅助功能文本缩放（`TextScaleFactor`）与多显示器实时 DPI 缩放，绝不修改 `HKLM` 管理员字体注册表。
- 统一按 CSS `px` 输入字号，自动换算为 Windows Terminal（`0.5pt` 精度）与 MATLAB（整数 `pt`）字号；扩展 VS Code 家族 20 项公开字体/字号键、MATLAB 全局与 Live Editor 字体、Chrome `Zyyy`/`Hans` 网页字体、Antigravity 离散字体与双文件字号同步、DeepSeek Harness 10 项 CSS 排版 Token，以及 GitHub Copilot `terminal.fontFamily` 与界面/代码缩放。

### 改进与修复

- 显示缩放核对 Preview 选定的屏幕，高对比度下仍可单独缩放。Terminal 字体与 Copilot 缩放回滚保留无关编辑。恢复清单丢失或损坏时停止回滚。（#23 @muzijin701）
- Harness 支持同时加载字体与配色。Apply 可将校验通过的 `0.1.0` 主题组件升级至 `0.2.0`，Rollback 可恢复旧组件。（#23 @muzijin701）
- 重构双模式配色引擎为纯 OKLCH 显色色调阶梯（`oklch-tonal-ramp-v4-tinted`）：保留浅深模式清晰的主题底色辨识度与自然彩度，温和提亮深色强调色，彻底移除遗留 HLS 冷蓝正文并锁定绿色 `success` 不向青蓝漂移，单次生成速度大幅提升。
- 修复 Windows Terminal MSIX（`WindowsApps\wt.EXE`）版本探测、GitHub Copilot `COPILOT_HOME` Scoop 联接点路径规范化，以及 DeepSeek Harness `0.3.0-rc.4` 插件引擎兼容。
- GitHub Copilot 桌面端始终自动选用最接近的内置双模式预设并如实报告 `partial`；Skill 启动器 `scripts/run_one_tone.py` 默认输出精简 JSON（可通过 `--verbose` 查看全量字段）。

### 文档与分发

- 重写 `SKILL.md` 为设计树分轮提问并补充精选主色、中英双语字体搭配与字号档位参考；默认示例主色改为标准绿 `#008000`。
- 同步更新插件对外展示元数据（「统一 Windows 外观」）、领域术语表、ADR 0028/0029、规格说明与全部中英双语文档。

## v0.2.1 (2026-12-06)

### 文档

- 新增 MIT 许可证与双语更新日志，补齐仓库核心与历史文档中英双语版本，并将领域术语集中到 `GLOSSARY.md`。
- 更新支持范围导航及写入前关闭应用（含 DeepSeek Harness）的提示，精简 Agent 协作规则。

### 开发与分发

- 补齐双语插件元数据和数组型常用提示词，移除 `author` 个人邮箱，修正根开发项目名称。
- 增加文档链接与版本一致性检查、Windows CI，以及从双语更新日志生成发布说明的标签工作流。

## v0.2.0 (2026-12-05)

### 破坏性变更

- 新配色策略停用旧 Plan 和旧事务快照。升级前如需恢复旧主题，请使用旧版完成回滚。升级后重新 Preview，再应用新 Plan。

### 改进

- 所有 sRGB 主色使用连续配色，改善近灰色稳定性、正文与语义文字对比度，以及编辑器行内差异的可读性。
- GitHub Copilot 桌面端按浅深两套色板匹配预设。偏差超限时默认保留现有主题，明确接受后才应用。
- 新增支持应用一览，明确各目标的能力和限制。

## v0.1.3 (2026-12-04)

- 隔离 Chrome 当前主账号的主题同步，保留其他同步设置，并支持回滚原主题开关。
- Antigravity Hub 校验接受当前浅色或深色背景，避免启动后误报。

## v0.1.2 (2026-11-30)

- 通过公共插件市场分发，并保留 Skills CLI 和 Antigravity 直接安装入口。

## v0.1.1 (2026-11-30)

- 首个带标签的版本。默认同步覆盖 Windows、Terminal、编辑器、ChatGPT、Antigravity、MATLAB、Chrome、GitHub Copilot 桌面端和 DeepSeek Harness。
- 为 Chrome、MATLAB、GitHub Copilot 桌面端和 DeepSeek Harness 提供写入前受管关闭与事务回滚。

## v0.1.0 (2026-11-18)

- 首次以 `zen-one-tone-windows` 插件清单记录的版本，未打标签。插件与独立 Skill 共用一套运行时，提供 Preview、Apply、Verify 和 Rollback。
