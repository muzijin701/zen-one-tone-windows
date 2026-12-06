# DeepSeek Harness Windows 桌面主题首版

[English](2026-11-29-deepseek-harness-desktop-theme-target.en.md)

`deepseek-harness` 已纳入默认同步。2026-11-29 用户确认通过官方 Windows Desktop `0.2.2-rc.5` 的真实桌面验收。首版覆盖会话、侧栏、输入区和常用控件的浅深配色及实心外观。浏览器版、TUI、第三方桌面壳、壁纸、视频和透明度调节功能留在首版范围之外。 [ADR 0022](../adr/0022-deepseek-harness-theme-bundle.md)

## 用户流程

1. Preview 识别官方桌面安装及桌面 profile，列出受管范围、首次安装动作和跟随系统设置，并将实例和预期变化固定在 Plan 中。遇到缺失安装、未知版本或已知主题冲突时给出跳过原因。
2. 确认后，Apply 在需要写入时尝试关闭正在运行的 Harness，等待 3 秒后仍在运行则强制结束，并复核退出。通过 Harness 的插件管理入口自动安装和启用 One-Tone 的主题组件，或复用已启用的兼容版本。Apply 保存同一 Seed Color 生成的浅深配色，将桌面 profile 外观设为跟随系统。应用下次启动时自动生效。
3. Verify 只读检查安装、启用记录、双模式色板和有效模式配置，并区分配置匹配与实际加载。Rollback 恢复原有外观偏好和受管色板，只撤销本事务引入的组件状态改动。
4. 默认 `sync` 包含 DeepSeek Harness。各 Target 按自己的事务结果处理。

## 验收

- 使用隔离 profile 验证第一次安装、启动自动加载、重复同步、只读 Verify、安装失败补偿和 Rollback。验证原有插件与无关设置得以保留，已知冲突有明确的跳过原因。
- 在官方 Windows 桌面端检查浅→深→浅切换、冷启动和回滚后的渲染。受管背景检查正文 `7:1`、功能与状态文字 `4.5:1`、交互焦点边界 `3:1`。原生标题栏的启动色和组件加载后的颜色分别记录。 [现有测试约定](../testing.md)
