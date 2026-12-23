# zen-one-tone-windows

[English](README.en.md)

![个人狸花猫标识](assets/logo.png)

统一 Windows 桌面、壁纸与常用软件的主题配色、字体字号及免管理员显示缩放，支持预览、验证与回滚。

- 按 [安装指南](https://github.com/muzijin701/zen-one-tone-windows) 添加插件或独立 Skill。
- 在 Agent 中选中 `zen-one-tone-windows` 并提供主色（如 `#008000`）或字体/字号/缩放需求。执行流程见 [Skill](skills/zen-one-tone-windows/SKILL.md)。
- 每次修改前都会自动保存快照，可通过 `rollback --latest` 恢复。写入前会关闭运行中的 Chrome、MATLAB、GitHub Copilot 桌面端和 DeepSeek Harness，请先保存工作。
