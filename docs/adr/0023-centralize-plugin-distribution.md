# ADR 0023 · 通过公共插件市场分发 One-Tone

[English](0023-centralize-plugin-distribution.en.md)

## Status

Accepted · 2026-11-30。[公共插件市场](https://github.com/muzijin701/agent-plugin-marketplace)已上线。维护者已确认 Grok Build 的公共市场安装和 Codex 桌面端的显示验收。

## Context

[ADR 0012](0012-single-plugin-package-layout.md) 通过 `plugin/` 定义安装包边界。[ADR 0013](0013-cross-agent-plugin-distribution.md) 把源码仓库的市场入口作为多个宿主的安装渠道。如今 One-Tone 和视频号笔记各自维护一份单条目目录，用户需要分别添加来源。将仓库根目录作为安装包的试装也确认，Codex CLI 会将开发文档和测试带入缓存。

## Decision

由独立的 `agent-plugin-marketplace` 公共插件市场登记 One-Tone。市场接受外部 PR，由维护者审核。One-Tone 条目使用 `git-subdir` 指向本仓库的 `plugin/`，并固定到经过验证的公开发布提交。延续 ADR 0012 的包边界。本 ADR 更新 ADR 0013 中以源码仓库市场为主要入口的决定，独立 Skill 安装和 Antigravity 直装继续使用同一个包。

随包交付个人狸花猫主标识的浅色和深色 PNG，并通过宿主支持的清单字段引用。插件 README 也可在包内展示标识。

## Consequences

市场名进入安装 ID。兼容市场入口随本次迁移退役。已有用户先安装 `zen-one-tone-windows@agent-plugin-marketplace` 并验证 Skill，再停用旧安装。跨仓库来源和固定提交由市场仓库检查，源码仓库检查包、独立 Skill 和运行时。

[Codex 打包指南](https://developers.openai.com/plugins/build/plugins#marketplace-metadata) · [Claude Code 市场参考](https://code.claude.com/docs/en/plugins/marketplace-reference#git-subdir-plugin-source)

## 分发说明 · 2026-12-03

公共市场是宿主原生插件的统一备选入口；项目仍优先推荐独立 Skill 安装，以覆盖不使用市场的宿主。测试和开发文档留在 `plugin/` 外。只有交付的插件包有变化才升版本；同步两份插件清单与 Skill 运行时版本，通过检查后打版本标签，再更新市场固定提交。仅改插件包外的文档或测试无需重新发布；GitHub Release 可按需创建。

用户通常先打开项目 README，因此中英文 README 都直接给出原生插件安装命令，不要求跳转到市场仓库。市场 README 继续提供通用命令，两处需保持一致。[固定版本决策](https://github.com/muzijin701/agent-plugin-marketplace/blob/main/docs/adr/0001-pin-tagged-plugin-releases.md)由市场维护。
