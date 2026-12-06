# ADR 0009：可移植 Shell 集成与任务栏模式恢复

[English](0009-portable-shell-integration-and-taskbar-mode-recovery.en.md)

## 状态

已接受 — 2026-08-03

## 背景

浅色模式下的真实截图暴露出三个仅靠共享 `foreground` 角色无法解决的缺口：

- TRAE 的 Git 状态装饰使用了公开的 `gitDecoration.*` 字段，但此前未纳入 Field inventory。
- PowerShell/PSReadLine 的行内预测由 Shell 自身渲染，而非由 Windows Terminal 的配色方案控制，且其 Profile 配置具有依赖宿主环境的发现与回滚需求。
- Windows 任务栏强调色显示此前仅在深色模式下应用，模式切换后可能丢失用户要求的任务栏颜色。

Skill 必须保持可移植、可分发，不能假定固定的用户路径、盘符、包管理器、PowerShell 版本、PSReadLine 版本或特定机器上的颜色，同时也必须维持既有的 Target 与事务安全边界。

## 决策

1. 在既有 Field inventory 中扩展公开的 Git decoration 字段及基于证据的语义映射，复用现有 Palette 语义角色而不新增独立的 Git 色板。
2. 将 PSReadLine 预测颜色作为 `terminal` Target 的可选子能力，而非新增顶层 Target。在 Preview 阶段发现宿主 Profile 与受支持的公开字段，将解析结果持久化到 Plan 中，并仅对 Windows Terminal 会话集成实施 Snapshot、Apply、Verify 与 Rollback。
3. 新增专用的 `prediction_foreground` Palette 角色。使用既有 OKLCH/OKLab 实现从 Seed 派生的互补/三角色相候选中生成：在浅色与深色间保持同一色相家族，针对各自终端表面独立调整明度与彩度，避开邻近的语义文字色相，要求 `ΔE_OK >= 0.20` 且对比度 `>= 4.5:1`，目标 OKLCH 彩度约 `0.10` 并设受控放宽上限。将行内预测与未选中的列表预测文字映射到该角色，将选中预测映射到既有的选区前景/背景对。不修改预测来源或快捷键绑定。
4. 在浅色与深色模式下尝试并校验相同的任务栏强调色显示状态，不改动 Windows 系统模式、自动配色、高对比度，也不引入后台监听进程。将浅色模式下的原生系统限制如实报告为 `partial` 或 `unsupported` 能力。
5. 所有新行为均限定在公开、可发现且经过版本能力检查的接缝之后。未知字段、不受支持的宿主及未公开配置保持原样不动。

## 影响

- TRAE 与 VS Code 的 Git 状态在不改动普通资源管理器标签的前提下保持清晰可读。
- Windows Terminal 预测文字与已输入命令之间形成清晰视觉区分，同时仍与生成的 Palette 保持协调。
- 预测颜色不再依赖 `muted_foreground`（后者对比度虽可合规，但与 `foreground` 的视觉差异过小）。当严格中性无法满足可见距离目标时，基于 Seed 的色相搜索可引入受控彩度。
- `terminal` 事务可能同时包含 Windows Terminal 设置与已发现的 PowerShell Profile；可选 Shell 子能力失败时可报告 `partial`，而不会掩盖配色方案本身的成功更新。
- 跨模式切换时会检验用户要求的任务栏状态，但部分 Windows 构建版本在浅色模式下仍会报告原生限制。
- Preview 与 Verify 增加已发现宿主的元数据，夹具测试须覆盖多种 PowerShell/PSReadLine 能力组合。

## 否决方案

- 将 Git decoration 视同普通 `foreground`：会使带色调的浅色表面残留默认绿色状态文字。
- 只改 Windows Terminal `foreground`：无法控制 PSReadLine 预测渲染。
- 新增固定的 `powershell` 顶层 Target：会为仅限定于 Windows Terminal 的能力膨胀面向用户的目标模型。
- 硬编码 `$PROFILE` 路径、安装版本或单机 ANSI 颜色：会破坏可移植性与分发能力。
- 复用 `muted_foreground` 作为预测颜色：仅可读并不能保证与已输入命令有明显区分。
- 要求严格低彩度中性或固定预测色相：真实浅色模式截图已证明这可能通过对比度检查但视觉上仍易混淆。
- 运行后台模式监听器：为一个无需监听即可校验和报告的问题增加了服务与状态边界。
- 将 `ColorPrevalence` 注册表写入成功等同于 Windows 视觉上实际显示浅色任务栏强调色。
