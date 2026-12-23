# ADR 0030 · 将写入和恢复限定在所选范围内

[English](0030-transaction-scope-and-display-binding.en.md)

## Status

已接受，适用于 Appearance policy `2026-12-23.v25`。

## Context

Preview 后用户可能更换显示器，Apply 后也可能在同一文件或数据库行内修改其他设置。若缺少受管字段清单，仅调整字体的事务可能在回滚时覆盖无关主题。

## Decision

- 按 Preview 冻结的显示器清单解析选择器，要求实时选择结果的 ID 集合一致、缩放档位有效。拒绝有歧义的名称。高对比度下仍允许单独调整缩放。
- 在 Transaction 中标记需要受管字段清单的新 Snapshot。写入目标前保存清单及其 SHA-256 校验值。记录缺失或不一致时回滚失败，保留历史快照读取逻辑。
- Terminal 仅字体 Plan 只恢复请求的字体键。保留 Copilot 后续增加的状态字段，区分 Chrome 缺失的容器与显式 `null`。
- 仅当 Harness 已登记的归档与安装文件符合已知 `0.1.0` 构建时，才通过宿主插件管理器升级。冻结原归档摘要并保留文件用于补偿与回滚。

## Consequences

更新后需重新 Preview。历史事务仍可独立于 Plan 加载进行恢复。请完整保留事务目录中的所有记录。
