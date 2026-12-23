# One-Tone 领域术语

[English](GLOSSARY.en.md)

One-Tone 统一受支持 Windows 目标的配色、字体字号与免管理员缩放，并通过事务验证和恢复。

[架构边界](docs/architecture.md) · [验证说明](docs/testing.md)

## 颜色与外观

**Seed Color**  
用户选定的主题源颜色，也是主题的视觉身份来源。

**Palette**  
从同一 **Seed Color** 派生的一组 **Visual role** 色值。

**Theme anchor**  
**Seed Color** 在主题强调和表面中保留的视觉身份，包含无彩色的中性与近中性色的细微色偏。

**Tonal surface**  
围绕 **Theme anchor** 的低彩度背景角色，按明度区分相邻区域。

**Mode-independent tonal surface**  
与应用浅深模式无关的中深调 **Tonal surface**，用于 Windows 壁纸、桌面底色、非活动标题栏及 Antigravity Hub 启动兜底。

**Seed-driven native theme**  
由宿主根据 **Seed Color** 和系统模式生成配色的主题。One-Tone 校验交给宿主的输入。

**Preset-matched theme**  
宿主内置预设中感知上最接近目标 **Palette** 的主题。超出容差需由用户明确接受。

**Appearance-safe Palette**  
满足正文 7:1、功能与语义文字 4.5:1、交互边界 3:1，同时保持层级、主题身份和状态可辨的 **Palette**。

**Semantic status color**  
表达错误、警告、成功等状态的 **Visual role**，通过可控的明度、边界或图标保持与主题强调可辨。

**Structural border**  
用于分隔邻接区域的低存在感结构线。

**Interactive boundary**  
用于标识焦点、活动控件或其他交互态的边界。

**Visual role**  
**Palette** 中有稳定视觉语义的角色，如 surface、foreground、selection 或 border。

**Adjacent UI region**  
同一视图中需要彼此分辨的相邻区域，如工具栏与内容区。

**Color field**  
**Target** **Appearance field** 中接受颜色或色调的子集。

**Appearance field**  
**Target** 的颜色、字体、透明度或外观行为设置。字段可受管、保留或不受支持。

**Appearance policy**  
**Plan** 冻结并纳入 Hash 的外观处理边界，包括受管设置和保留项。

**Solid appearance**  
受管窗口使用实心背景的策略。选择、Diff 等装饰叠层仍可保留所需透明度。

**Example Seed Color**  
仅用于文档和命令示例的参考主色。

**Field Evidence Matrix**  
按 **Target**、**Mode** 和界面状态记录字段来源、实际语义、相邻区域与可读性证据的资料。

**Dense primary text**  
需要持续阅读或快速识别的普通正文，如编辑器、终端、表格和导航文本。

**Terminal functional text**  
终端中承载内容、操作或状态的文字，包括 ANSI、路径、提示及选择态。

**Native foreground correction**  
终端宿主按实际背景修正难以区分的前景色的能力。

**Configuration match**  
**Verify** 发现当前受管配置符合 **Plan** 的结果。

**Rendering acceptance**  
在明确的宿主、程序、模式、主色和会话中检查实际渲染的前景、背景及可读性。

**Git decoration**  
文件旁显示的 Git 语义状态，如 added、modified 或 conflicting。

**Inline prediction**  
Shell 命令编辑器在输入后、接受前显示的预测补全文字。

**Neutral primary text**  
为 **Dense primary text** 保持阅读清晰度的低彩度、近中性文字角色。

**Prediction foreground**  
用于行内或未选中列表预测的文字角色，通过明暗与普通正文区分。

**Accent color**  
用于强调控件、链接、标题栏或边框的用户可见颜色。

**Taskbar accent display**  
Windows 深色 Shell 原生在开始菜单和任务栏显示 **Accent color** 的能力。应用可继续使用用户选择的模式。

**Windows Shell active tile**  
Windows Shell 中承载白色系统图标的活动强调区域。

**Desktop wallpaper state**  
Explorer 在各显示器上实际使用的壁纸路径及桌面底色。

**Typography profile**
用户在 **Plan** 中选定的字体族、字号、离散字体预设与免管理员缩放参数集合，与 **Seed Color** 彼此解耦，未指定的维度保持原样。

**Non-admin display scaling**
无需管理员权限即可调整并回滚的 Windows 用户级缩放设置，包括辅助功能文本大小与活动显示器 DPI 缩放档位。

**Discrete font preset**
目标应用只提供固定枚举字体而非任意字体名时的可选预设集合（如 Antigravity 的内置字体档位）。

**Scale-mapped typography**
目标应用只暴露缩放百分比而非像素字号时，按明确基准换算或由用户直接指定的缩放映射。

## 目标与分发

**Marketplace**  
供 Agent 宿主发现和安装 **Plugin** 的目录。

**公共插件市场**  
面向公众并接受插件条目贡献的 **Marketplace**。

**兼容市场入口**  
迁移期间供已有安装过渡的源仓库旧 **Marketplace** 入口。

**独立 Skill 安装**  
将 **Skill package** 直接安装到 Agent 宿主的方式。

**发布提交**  
对应明确插件版本、可由市场登记的源码提交。

**Plugin**  
供宿主安装、包含 **Skill package** 和随包资源的发布单元。

**Skill package**  
包含指令、参考资料和运行时，可独立分发的能力单元。

**Agent 宿主**  
安装和调用 One-Tone Skill 的客户端。

**Target**  
独立的 Windows 系统或应用主题集成。可用目标和版本见[支持应用](docs/supported-apps.md)。

**ChatGPT desktop app**  
Windows 版 ChatGPT 桌面界面主题目标 `chatgpt-app`。Codex CLI/TUI 属于单独的终端程序。

**DeepSeek Harness Desktop**  
官方 Windows 桌面端主题目标 `deepseek-harness`，覆盖会话、侧栏、输入区和常用控件。

**Harness theme bundle**  
在 DeepSeek Harness 桌面 profile 中启用、随启动加载两种 **Mode** 配色的组件。

**Antigravity desktop app**  
跟随系统切换双模式主题的 Antigravity Hub 桌面端目标 `antigravity`。

**Hub background cache**  
Antigravity Hub 首屏使用的单个背景色，可由宿主在渲染后刷新。

**Antigravity IDE**  
与 VS Code、TRAE 共享 Workbench 主题管理边界的编辑器目标 `antigravity-ide`。

**MATLAB desktop app**  
Windows MATLAB Web 桌面的主题目标 `matlab`，覆盖内容和语法配色。安装包窗口装饰及图窗主题不受管。

**Live-process write guard**  
目标进程仍在运行或退出状态无法确认时阻止写入的安全边界。

**Managed process shutdown**  
在受保护的写入前关闭应用并确认退出的流程。用户自行重开应用。

**GitHub Copilot desktop app**  
独立 Windows 桌面端 `github.exe` 的主题目标 `github-copilot`，使用 **Preset-matched theme**。

**Chrome desktop browser**  
仅覆盖 Windows Google Chrome 的目标 `chrome`，为活动 Profile 设置 **Seed-driven native theme**。

**Chrome theme sync isolation**  
停用当前主账号或旧版全量同步 Profile 的主题同步，保留书签、密码和扩展等其他同步项。

**Standard editor configuration priority**  
VS Code 家族优先使用标准用户目录，并管理已发现的便携镜像的实例选择规则。

**Theme registration**  
**Target** 登记主题扩展或主题包，使其进入可选主题清单。

**Active Target instance**  
本次 **Plan** 选定的启动器、用户配置及适用的扩展目录组合。

**Theme activation**  
**Target** 将已登记主题设置为当前主题。

**Window opacity mode**  
ChatGPT 桌面窗口在实心绘制与透明合成间选择的外观设置。

**Theme typography**  
ChatGPT 桌面主题按 **Mode** 保存的界面和代码字体偏好。

**Canonical theme artifact**  
某个 **Mode** 面向用户的正式主题产物。

**Skill-local runtime root**  
由 **Skill package** 安装目录决定的默认运行时位置，容纳计划、事务与生成产物。

**Field inventory**  
**Target** 指定版本的 **Appearance field** 核查清单，区分公开字段与已验证能力。

**Capability status**  
实际字段状态，如 supported、applied、verified、failed、unsupported 或 not-applicable。

**Mode**  
同一 **Seed Color** 对应的浅色或深色主题呈现变体。

**Mode coherence**  
同一 **Seed Color** 的浅深 **Mode** 共享主题身份和相邻区域层级。

## 工作流程

**Plan**  
**Preview** 生成的带 Hash 的操作计划，冻结主色、色板、目标实例、外观策略和能力预期。

**Transaction**  
一次 **Apply** 的持久化记录，包含各 **Target** 的快照与操作结果。

**Serialized report value**  
**Transaction** 中可写入 JSON 的报告值，供用户和工具查看状态。恢复以 **Snapshot** 为准。

**Snapshot**  
在修改目标之前保存的原始状态，只用于所属 **Transaction** 的恢复。

**Preview**  
仅检测目标并生成 **Plan** 的阶段。

**Apply**  
校验 **Plan** 后修改获准目标的阶段。

**Verify**  
只读地比较当前受管配置与 **Plan** 预期的阶段。

**Rollback**  
按指定 **Transaction** 的 **Snapshot** 或产物记录恢复状态并校验的阶段。

**Partial**  
目标级表示部分能力完成并有明确限制。聚合级表示至少一个目标成功，且仍有失败、跳过或部分完成项。
