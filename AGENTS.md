# One-Tone 项目协作规则

One-Tone 是可验证、可回滚的 Windows 主题、字体字号与免管理员显示缩放统一工具，流程为 Preview → Apply → Verify → Rollback。支持范围以 [Target 矩阵](plugin/skills/zen-one-tone-windows/references/targets.md)为准。

## 先读入口

- 探索前读[术语表](GLOSSARY.md)、[架构](docs/architecture.md)、[测试](docs/testing.md)和相关 [ADR](docs/adr/README.md)。
- 新增术语、改动设计或验收条件时读[领域文档规则](docs/agents/domain.md)。处理 Issue 或 triage 时分别读 [Issue 规则](docs/agents/issue-tracker.md)和[标签规则](docs/agents/triage-labels.md)。

## 分发与安全

- 保持独立 Skill 可运行。运行时归 Skill，开发项目、测试和开发文档留在插件包外。安装文档先列 Skills CLI，再列原生安装。插件包变更才触发版本更新，发布时先验证源码再更新市场。见 [ADR 0023](docs/adr/0023-centralize-plugin-distribution.md)。
- Preview 只生成 Plan。Apply 必须使用已有 Plan 并校验 Hash。用户输入不全时按设计树分轮提问并给出推荐默认值（不强制依赖宿主弹窗）。只处理用户所选范围内、经矩阵确认的 11 个支持目标。Chrome 一律不改写云端同步开关，Windows 仅管理免管理员缩放项。
- 写入前逐目标 Snapshot，每步持久化事务记录，相关配置和记录原子写入。目标失败只补偿该目标，补偿失败报告 `failed`。聚合 `partial` 必须有成功目标。
- Verify 只读。Rollback 仅恢复所选事务自己的快照或产物元数据，并校验恢复。校验所有路径组件，只清理工具生成的数据。
- 写入期受管关闭、字段边界和实现约束见[架构](docs/architecture.md)。默认测试使用 fixture，真实桌面测试单独标记并说明风险。

## 本地验证

~~~powershell
uv run --locked --isolated pytest -v
uv run --project plugin/skills/zen-one-tone-windows one-tone --help
git diff --check
~~~

## 文档同步

支持范围、命令、状态、结构或验收变化时按需同步以下入口。

- 用户与分发文档：[README](README.md) / [EN](README.en.md)、[支持应用](docs/supported-apps.md) / [EN](docs/supported-apps.en.md)、[插件 README](plugin/README.md) / [EN](plugin/README.en.md)。
- 版本与术语：[更新日志](CHANGELOG.md) / [EN](CHANGELOG.en.md)、[术语表](GLOSSARY.md) / [EN](GLOSSARY.en.md)。
- 开发与运行时：[文档索引](docs/README.md) / [EN](docs/README.en.md)、[架构](docs/architecture.md) / [EN](docs/architecture.en.md)、[测试](docs/testing.md) / [EN](docs/testing.en.md)、[SKILL.md](plugin/skills/zen-one-tone-windows/SKILL.md) 和 [Target 矩阵](plugin/skills/zen-one-tone-windows/references/targets.md)。
