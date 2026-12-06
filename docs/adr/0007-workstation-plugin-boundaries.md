# ADR 0007：工作站 Plugin 边界

[English](0007-workstation-plugin-boundaries.en.md)

## 状态

已由 [ADR 0011](0011-single-plugin-antigravity-and-standard-editor-paths.md) 取代 — 2026-11-12（原接受日期：2026-07-26）

## 背景

Marketplace 当时除 One-Tone 外还包含两项工作站能力：桌面整理与基础工具链配置。两项能力都会修改用户可见的 Windows 状态，但各自拥有不同的归属范围、回滚语义与外部工具边界。

桌面能力会删除快捷方式并移动其他桌面内容；工具链能力则保留已有软件，仅安装缺失的 Python、Git、uv 与 Node.js，并优先使用固定 D 盘根目录下的 Scoop。若引入共享运行时或后台服务，会使各自独立分发的 Skill 更难安装、测试与回滚。

## 决策

1. `zen-desktop-zero` 与 `zen-scoop-toolchain` 作为独立的 Plugin 封装，各自包含一个自包含的 Skill 运行时。
2. `zen-desktop-zero` 仅管理当前用户的已解析桌面目录与 `D:\data` 分类目标目录，不处理公共桌面或其他用户。
3. `zen-scoop-toolchain` 仅管理 `D:\software\scoop`，保留 `D:\software` 中的无关内容，且不卸载或重置已有工具。
4. 两个 Plugin 之间不引入共享根运行时，也不安装后台强制执行服务。共享行为先通过文档与外部结果约定表达，直到出现第二个真实实现足以支撑经评审的抽象接缝。
5. 每个 Skill 保留各自的 Preview、显式确认、Apply 与 Verify 边界。桌面文件移动支持按事务 ID 显式回滚；已删除的快捷方式不可恢复。允许回退到 Winget，但当 Windows 自行决定安装路径时须报告路径不一致。

## 影响

- 用户可以独立安装或调用桌面整理与工具链配置能力。
- 测试保持在各自 Plugin 内部，可使用独立的桌面、进程与安装器测试替身。
- 部分工作流逻辑有意在各 Skill 运行时中重复，以维持独立分发并避免过早建设共享基础设施。
- Marketplace 与 Plugin 元数据必须注册这两个新封装，且 README、Skill 与测试文档必须说明它们各自的安全边界。
- 若需增加后台强制执行、大范围删除、跨 Plugin 导入或第三个目录初始化 Plugin，必须另行制定架构决策。

## 否决方案

- 合并为一个综合工作站 Plugin：否决，因为桌面删除与工具链安装具有不同的用户授权与恢复边界。
- 建立共享根运行时：否决，因为当时尚无第二个实现足以证明跨 Plugin 耦合的合理性。
- 通过后台服务拦截非搜索方式的启动：否决，因为 Skill 调用本身就是产品边界，持续强制执行会引入隐蔽的系统状态。
- 让单个 Plugin 接管并清空整个 `D:\data` 或 `D:\software`：否决，因为必须保留既有用户内容。
