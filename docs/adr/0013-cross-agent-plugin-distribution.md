# ADR 0013：跨 Agent 宿主分发单一 One-Tone Skill

[English](0013-cross-agent-plugin-distribution.en.md)

## 状态

已接受（2026-11-18）。[ADR 0023](0023-centralize-plugin-distribution.md) 更新了 Marketplace 归属与迁移路径。

## 背景

[ADR 0012](0012-single-plugin-package-layout.md) 定义了单一 Plugin 与可独立安装的 Skill。One-Tone 需要面向拥有不同原生安装格式的多个 Agent 宿主进行分发。

## 决策

推荐使用 `skills` CLI 进行独立 Skill 安装。同时维护 Codex、Claude Code、Antigravity、Grok Build 与 GitHub Copilot CLI 的原生 CLI 插件安装入口。Claude Code、Codex、Grok Build 与 Copilot CLI 共用一份位于 `.claude-plugin/marketplace.json`、指向 `./plugin` 的仓库级 Marketplace 索引，而 Antigravity 直接从仓库 URL 安装 `./plugin`。在 `plugin/` 内部，Codex、Antigravity、Grok Build 与 Copilot CLI 共用 Agent Plugins 1.0 清单（`plugin/plugin.json`，Codex 展示元数据放在 `extensions.com.openai` 下），Claude Code 使用 `plugin/.claude-plugin/plugin.json`。所有分发渠道交付的都是位于 `plugin/skills/zen-one-tone-windows/` 的同一份 Skill 与运行时。保留仅显式调用 Skill 的行为及既有的 Codex 安装标识符。

## 影响

仓库文档与测试保留在 Plugin 之外。测试套件负责校验 Marketplace 索引与包清单。本地客户端安装检查覆盖 Codex、Claude Code 与 Antigravity；维护者可在目标客户端版本上验证 Grok Build 与 Copilot CLI。宿主支持描述的是分发与调用能力，Target 矩阵定义的是主题集成支持范围。
