# 更新日志

[English](CHANGELOG.en.md)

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
