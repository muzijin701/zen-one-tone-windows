# ADR 0026 — 校验 Antigravity Hub 背景缓存

[English](0026-verify-antigravity-hub-background-cache.en.md)

## Context

Antigravity 桌面端 2.38.0 启动时读取 `app_storage.json` 的 `hubSurfaceBackgroundColor`。页面加载后会把实际 CSS `--background` 写回该字段。浅色模式下已观察到应用把启动兜底色 `#4C554E` 更新为 Plan 的浅色背景 `#D7E8DB`，触发了 [ADR 0017](0017-mode-independent-single-value-surfaces.md) 的固定值校验。临时配置复现表明，回写如果发生在 Apply 的校验之前，还会触发补偿回滚。

## Decision

Apply 继续写入 Seed Color 派生的启动兜底色。Verify 要求系统跟随设置与两套主题种子均匹配 Plan，Hub 缓存接受启动兜底色、Plan 浅色背景或 Plan 深色背景。缓存可能短暂保留切换前的模式，因此三种值均有效。其他颜色视为配置偏差。

## Consequences

现有 Plan 可直接用更新后的运行时复查。Snapshot 与 Rollback 继续按字段恢复原始缓存值。真实界面的深色回写和渲染验收另行记录。

## Status

已接受，2026-12-04。
