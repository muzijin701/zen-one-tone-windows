# 终端功能文字证据

[English](terminal-readability-evidence.en.md)

日期：2026-10-05。配置侧实现已就绪；完整的渲染验收尚未完成。下文中的 fixture 与数值通过结果并不代表两个宿主中的最终实际渲染颜色。

这是较早的终端任务记录，包含其历史 168 项测试结果与 SSH 传输观测。后续的[主题字段实施证据](theme-field-coverage-evidence.md)已更新当前策略与验证范围；未执行新的桌面 Apply 或 SSH 运行。由于固定版本的解析器不支持，Scheme `selectionForeground` 已被移除。下文中的选区对比度对应 Palette/PSReadLine 选区配对，而非 Scheme 前景能力。

## 来源与已安装能力

- Windows Terminal 可执行文件版本资源：`1.25.2609.30003`。Preview 探测到支持 `adjustIndistinguishableColors = always`；[Microsoft 外观文档](https://learn.microsoft.com/en-us/windows/terminal/customize-settings/profile-appearance#adjust-indistinguishable-colors)定义了该字段，[1.16 发布说明](https://github.com/microsoft/terminal/discussions/13977)确立了枚举基线。两处来源均不保证本规格的全部对比度阈值。
- PowerShell 7：Core `7.6.6`，PSReadLine `2.4.5`，已探测到全部三个公开预测字段。依据用户对 PowerShell 7 的偏好，探测选择 `pwsh` 及其 `CurrentUserAllHosts` Profile，排除 Windows PowerShell。未修改任何已安装的 Profile。
- ChatGPT App 安装包：`26.930.4958.0`。只读检查 `webview/assets/xterm-display-helpers-f861d9073117.js` 显示其主题由计算后的 `--color-codex-terminal-*` CSS token 组装。`terminal-panel-8f2b3c8ddb54.js` 将该主题传给渲染器；随附 xterm 默认 `minimumContrastRatio` 为 `1`，但仅凭库默认值无法确定每个渲染器的实际生效选项。`app-shared-6fb15e58cd7f.css` 将 ANSI `black`/`brightBlack` 映射到三级/次级文本 token，将 `white` 映射到主文本，且独立于 Windows Terminal。目前没有经验证的用户设置暴露完整 ANSI 调色板或最小对比度选项。桌面 TOML 主题匹配仅构成配置证据。未改动任何安装包内容。
- 最新已安装的 One-Tone Plan 显示当前 Seed 为 `#00C853`；本机 Codex CLI 版本为 `0.160.0`。截图中出现的编辑器身份尚未确认；在服务器上发现 `micro`、`nano` 或 `vim` 不能证明其中任意一个是截图中的应用。未猜测或修改任何本地应用主题。

## 生成配置测量结果

对比度由生成的 Scheme 色值按 WCAG 相对亮度计算。`black` 使用同一 Mode 的 Tonal surface；名称表示 ANSI 槽位，而非固定的物理黑/白色。因此默认文字/black 与 white/black 等于正文/表面对比度，black/white 反显具有相同比值。次级列取 `brightBlack` 与代表性 red/green/yellow/blue/purple/cyan 文字在 Scheme 背景上的最小对比度。

| Seed | Mode | 正文/表面 | White/black | 次级最小值 | 选区配对 | 配置结果 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| #00C853 | Light | 7.029 | 7.029 | 5.470 | 6.439 | pass |
| #00C853 | Dark | 8.771 | 8.771 | 8.770 | 6.803 | pass |
| #10B981 | Light | 7.030 | 7.030 | 5.471 | 6.502 | pass |
| #10B981 | Dark | 8.794 | 8.794 | 8.793 | 5.963 | pass |
| #FFD700 | Light | 7.043 | 7.043 | 5.381 | 6.399 | pass |
| #FFD700 | Dark | 8.869 | 8.869 | 8.868 | 11.262 | pass |

这保护了代表性的主正文/白字黑底与反显配对。ANSI `black` 作为前景落在默认表面上时，在原生修正之前不可分辨；`brightBlack` 作为背景、dim 合成、程序自有背景、ANSI256/RGB 及任意组合仍属于独立验收用例。原生修正选项仅在受支持版本上启用，且不宣称保证 7:1/4.5:1。

## 真实 SSH 与视觉矩阵

已以只读方式连入用户提供的既有 SSH 连接。随包诊断脚本通过 stdin 交给远端 `python3 -` 执行，退出码 `0`，输出 40 行包含默认/ANSI16/ANSI256/RGB/dim/reverse 样本；未在远端创建任何文件。这仅验证了真实 SSH 传输与输出覆盖，而非任一 GUI 宿主的实际渲染。远端发现的编辑器版本：micro `2.0.13`、nano `7.2`、Vim `9.1`。远端 Codex CLI 因缺少 `@openai/codex-linux-x64` 无法启动；未尝试安装或修复。

矩阵每一行涵盖双 Mode、全部三个 Seed、真实 Codex CLI、截图编辑器及诊断脚本。这些行中当前正文/路径/状态/占位符/选区/dim/reverse/256/RGB 的实测渲染对比度均为**未测量**。

| 宿主 | 会话 | 视觉结果 | 剩余门禁 |
| --- | --- | --- | --- |
| Windows Terminal | 本地 | untested | 确认真实主题 Apply 与视觉测量；确认截图中的编辑器 |
| Windows Terminal | 真实 SSH | untested | 同样需要宿主检查；远端 Codex 依赖损坏 |
| ChatGPT App 内嵌终端 | 本地 | untested | 完整 ANSI/原生修正无经验证配置入口；测量实际渲染并确认编辑器 |
| ChatGPT App 内嵌终端 | 真实 SSH | untested | 同上 App 限制，外加远端 Codex 依赖损坏 |

可用的 Computer Use 插件规范禁止自动化操作终端应用与 ChatGPT 桌面界面，因此本次会话中的视觉验收保持手动进行。未执行真实主题 Apply 或系统 Mode 切换。请遵循[测试说明](testing.md)，分别记录通过、失败与缺失项，并在该独立门禁完成前保持 `rendering_verification` 为 `untested`。

## 规范审查（Standards）

独立的只读规范审查未发现可操作的既有文档规范违背或设计异味。实现复用了既有的 Field inventory、Plan、Adapter 与 Transaction 边界，未引入新依赖或 TUI 框架。

## 规格审查（Spec）

独立的只读规格审查未发现可操作的运行时偏差或范围蔓延。完整视觉验收、截图编辑器身份确认与远端 Codex 可用性仍是未完成的验收门禁，如上文所述，不作为通过项呈现。

审查摘要：Standards 0 条可操作问题；Spec 0 条可操作运行时问题，另有 3 项已记录的待完成验收门禁。自动化验证使用 `uv run pytest`、Skill 的 `one-tone --help`、Python `compileall`、Markdown 链接检查与 `git diff --check`；未配置类型检查。

最终自动化结果：`uv run pytest -q` —— 168 项通过。CLI 帮助、Python 编译、全部 13 篇受影响文档的本地链接以及工作区/暂存区 diff 空白检查均通过。既有暂存改动已保留；本任务改动仅暂存，未提交或推送。
