# ADR 0012：单插件包目录布局

[English](0012-single-plugin-package-layout.en.md)

## 状态

已接受（2026-11-18）。[ADR 0023](0023-centralize-plugin-distribution.md) 更新了 Marketplace 归属，同时保留此包边界。

## 背景

[ADR 0011](0011-single-plugin-antigravity-and-standard-editor-paths.md) 将仓库收束为仅含 One-Tone，但源码目录树与测试层级仍沿用早期的多插件目录结构。Codex 虽然支持以仓库根目录作为 Plugin，但安装时会把仓库开发文件一并复制进缓存。[Codex 打包文档](https://developers.openai.com/plugins/build/plugins#how-local-marketplaces-work)

## 决策

使用 `plugin/` 作为唯一 Plugin 的根目录，使用 `plugin/skills/zen-one-tone-windows/` 作为自包含的 Skill package。根目录 Marketplace 指向 `plugin/`。Codex 与独立 Skill 安装共用同一个 Skill package。仓库文档与测试套件保留在 Plugin 包之外。若未来需要第二个可独立安装的 Plugin，再重新评估多插件布局。

分发校验放在 `tests/` 根目录，运行时测试放在 `tests/runtime/`。

## 影响

保留 Marketplace、Plugin 与 Skill 名称，以及 Skill 相对 Plugin 根目录的路径。[Skill-local runtime root](0005-skill-local-runtime-root.md) 继续作为 Plan、Transaction 与 Rollback 的持久化边界。7 月 26 日的精简规格记录了那次清理的目录约束，本 ADR 规范新的目录布局。

本次布局迁移仅涉及仓库文件。
