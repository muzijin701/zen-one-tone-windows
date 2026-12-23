# 支持的应用与限制

[English](supported-apps.en.md) · [返回使用指南](../README.md)

`zen-one-tone-windows` 支持 **Windows 10 22H2+（build >= 19045）** 与 **Windows 11 22H2+（build >= 22621）**，默认覆盖以下 11 个目标。配色、字体/字号与免管理员缩放彼此独立，未请求的维度保持原样。

| 目标 | 配色支持范围 | 字体 / 字号 / 缩放支持 | 使用提示与限制 |
| --- | --- | --- | --- |
| Windows 系统 | 多屏壁纸、任务栏与开始菜单主题色、标题栏、透明效果开关 | 免管理员辅助功能文本缩放（`100%–225%`）与所有活动显示器实时 DPI 缩放 | 绝不改管理员级系统字体注册表；任务栏搜索弹窗（`SearchHost.exe`）微软不支持强调色着色；配色会关闭透明效果 |
| Windows Terminal | 浅色/深色双配色方案、光标、选区、窗口与标签页样式（含 `pwsh` 预测色） | 默认等宽字体与字号（`profiles.defaults.font`，自动按 `px × 0.75` 换算为 `pt`） | 保留单 Profile 字体覆盖、内边距与快捷键；兼容应用商店 MSIX 版本检测 |
| VS Code | 编辑器界面、语法高亮与常见扩展颜色 | 20 项公开字体/字号（编辑器、终端、调试控制台、Markdown 预览、Git 输入框、Chat、Notebook 与内联提示） | 兼容标准版与 Scoop 便携版；仅改字体时不触碰主题扩展 |
| TRAE | 编辑器公开界面与语法颜色 | 同 VS Code 20 项字体与字号设置 | 私有 AI 面板不支持配色（配色报 `partial`，仅改字体报 `ok`） |
| Antigravity IDE | 编辑器界面与双主题扩展 | 同 VS Code 20 项字体与字号设置 | 私有 AI 面板不支持配色（配色报 `partial`，仅改字体报 `ok`） |
| Antigravity | 桌面端浅/深主题种子色与启动背景色 | 内置三档离散字体（`system` / `inter` / `google-sans`）与字号 | 不支持任意字体名；改字号会同步更新 `config.json` 与 `app_storage.json` |
| ChatGPT App | 桌面端浅/深主题与强调色 | 双模式 `ui`/`code` 字体族，以及正文/页面/代码字号（`11–24`） | 需手动重启生效；侧栏透明度和内嵌终端不支持修改 |
| Google Chrome | 活跃 Profile 原生动态主题，清理新标签页自定义背景 | 网页视口 `standard`/`sansserif`/`serif`/`fixed`（`Zyyy`+`Hans`）与默认/等宽字号 | **写入前会自动关闭运行中的 Chrome**（不自动重开）；**绝不修改任何云端同步开关**；标签栏/地址栏字体跟随 Windows 系统不受 `webprefs` 控制 |
| MATLAB（`>= R2025a`） | 桌面端浅/深配色与语法高亮 | 全局 `matlab.fonts.codefont` 与 Live Editor `editor.code`/`editor.normal`（自动按 `px × 0.75` 换算为 `pt`，保留 `Style`） | **写入前会自动关闭运行中的 MATLAB**；工具栏等未开放区域保持原样（配色报 `partial`）；`R2024b` 及更早版本自动跳过 |
| GitHub Copilot 桌面端（`>= v1.8.0`） | 独立桌面端主题（始终从 59 套内置双模式预设自动选用最接近项，写入 `user_settings`） | `terminal.fontFamily` 等宽字体及 `uiFontScale`/`codeFontScale` 百分比缩放 | **写入前会自动关闭运行中的 Copilot 桌面端**；仅支持 v1.8.0+ `user_settings` + `theme-app-state-v1` 与 Scoop 联接点，不再兼容旧版 v1.6.0 |
| DeepSeek Harness | 官方 Windows 桌面端（`0.2.2-rc.5` / `0.3.0-rc.4`）主题组件 | 同一组件注入正文/次级正文/代码/Markdown 行内代码/终端字体族与字号 CSS token | **写入前会自动关闭运行中的程序**，重开后自动加载 |

## 注意事项

- **先保存工作**：修改或回滚时，Chrome、MATLAB、GitHub Copilot 桌面端和 DeepSeek Harness 会被自动关闭，工具不会替你重开。
- **状态含义**：`ok` 表示全部受管项生效；`partial` 表示受软件版本、近似预设或私有界面限制仅部分生效；`failed` 表示失败并已自动回滚该目标；`skipped` 表示未安装、版本不满足或本次未请求该目标的适用维度而安全跳过。
- **随时恢复**：卸载插件前，建议先让 Agent 运行一次 `rollback --latest` 恢复原有桌面外观。
