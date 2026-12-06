# ADR 0006：模式一致性与系统模式跟随

[English](0006-mode-coherence-and-system-following.en.md)

## 状态

已接受 — 2026-07-26；由 [ADR 0011](0011-single-plugin-antigravity-and-standard-editor-paths.md) 更新 — 2026-11-12；取代 ADR 0003 中保留自动检测设置的部分。

One-Tone 将浅色与深色保持为同一 Seed Color 的两种变体：对应的大面积角色保留其色相与明暗排序，同时允许清爽明亮的浅色表面（`MODE_TONAL_LIGHTNESS_DELTA = 0.75`、`MODE_LIGHT_SURFACE_MAX_LUMINANCE = 0.96`）。对于支持成对主题的 Target（VS Code、TRAE、Antigravity IDE、ChatGPT App 与 Antigravity 2.0），Apply 会启用原生系统模式跟随；Windows Terminal 默认使用 `One Tone Dark`（同时仍注册浅色与深色两套配色方案与主题），Chrome 保持手动切换，且绝不修改 Windows 系统模式或通过后台服务监听系统模式变化。
