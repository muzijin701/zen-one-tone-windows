# 浅色模式基于证据的文字可读性开发说明

[English](2026-08-03-light-text-evidence-and-readability.en.md)

状态：ready-for-agent

## 问题陈述

用户反馈即使生成的 Palette 通过了当前的数值对比度校验，受支持应用的浅色主题文字在肉眼观感上仍然偏糊。提供的截图展示了这一失效模式：普通标签与命令输出虽然技术上可见，但在周围带色调的 surface 上显得发虚、偏弱。

当前流程拥有共享的 Palette Seam 与 Target Adapters，但尚未区分以下全部情况：

- 共享的浅色 `foreground` 角色彩度过高或偏弱；
- 某项 Dense primary text 字段被映射到了 `muted_foreground` 或状态色；
- 某字段实际渲染的背景与 Palette 校验所用的背景不一致；
- 某 Target 状态需要独立的前景/背景配对；
- 私有或未文档化的字段应保持不受支持。

既有浅色主题表明，可读性依赖显式的字段/状态映射、不透明的低彩度主正文色，以及专用于非活动或占位文本的弱化角色。项目需要一种基于证据的方式来总结这些映射，同时既不抄袭其他主题的具体色值，也不引入第二套事实来源。

## 解决方案

围绕现有的共享 Palette 与 Field inventory seam 构建基于证据的浅色可读性改进。

现有 Field inventory 成为 Field Evidence Matrix 的唯一结构化数据源。每个相关 Color field 记录其文本类别、预期背景角色、不透明度策略、官方字段来源、版本基线以及参考主题证据。已安装 VS Code 与 TRAE 版本的内置浅色主题作为主要行为证据；官方 schema 定义字段语义；用户主题仅作补充参考。

浅色模式的 Dense primary text 继续使用现有的 `foreground` Visual role，但浅色生成器将其生成为不透明、低彩度的 Neutral primary text，且必须在对应实际 surface 上达到 `7:1` 对比度。`background_foreground` 继续用于深色背景，`muted_foreground` 继续用于非活动、占位与说明文本。

只有当 Windows、Windows Terminal、VS Code、TRAE、Codex 和 Chrome 在代表性 Seed Color `#10B981` 与 `#FFD700` 下同时通过 fixture 测试与真实浅色截图验收时，实现才视为验收通过。

## 用户故事

1. 作为 Windows 用户，我希望受支持桌面表面的浅色模式文字清晰可读，使统一主题不会让普通标签显得发灰发淡。
2. 作为 Windows Terminal 用户，我希望浅色模式下的默认命令输出与 Profile 文本保持清晰，便于长时间阅读。
3. 作为 Windows Terminal 用户，我希望标签页、标签栏与窗口标签针对其真实背景选用正确的前景色，避免窗口外观文字误用偏弱的正文色。
4. 作为 VS Code 用户，我希望编辑器正文使用不透明的中性主前景色，使代码与文本在浅色编辑器表面上保持清晰。
5. 作为 VS Code 用户，我希望面板、侧边栏、活动栏、标题栏、状态栏与标签页文字采用适配字段的前景色，避免工作台出现局部发糊区域。
6. 作为 VS Code 用户，我希望菜单、输入框、列表、浮层组件、面包屑与设置项在内置浅色主题予以区分的位置具有显式前景/背景配对，保持次级界面清晰可读。
7. 作为 TRAE 用户，我希望标准 VS Code 浅色字段获得同等可读性处理，确保不同编辑器变体的通用工作台保持一致。
8. 作为 TRAE 用户，我希望可发现的 TRAE 专属字段在映射前经过证据核查，避免猜测不受支持的私有字段。
9. 作为 Codex 用户，我希望浅色主题的 `ink` 与普通阅读正文使用中性高对比度角色，在保持其他位置 Seed Color 身份的同时确保应用可读。
10. 作为 Chrome 用户，我希望工具栏、标签页、书签栏、地址栏与新标签页文字在其生成的浅色背景上清晰可读，避免浏览器外观发白。
11. 作为用户，我希望 Seed Color 身份继续体现在 Tonal surface、Accent、边框、选区与语义状态中，使中性化主正文不会抹去主题视觉身份。
12. 作为用户，我希望非活动、占位与说明文字保持视觉次级而不至于难以辨认，维持界面层级。
13. 作为用户，我希望选中控件与状态消息保留各自可读的前景/背景配对，使选区、错误、警告与成功状态清晰可辨。
14. 作为用户，我希望语法高亮与 ANSI 语义色继续与普通阅读正文区分开，避免代码与终端状态退化为单色主题。
15. 作为用户，我希望浅色主正文在两个代表性 Seed Color 下都保持可读，确保修复并非只针对某一个绿色或黄色输入调参。
16. 作为用户，我希望 Preview 与 Verify 暴露字段级证据与能力状态，使 `partial` 结果能说明哪些字段受支持以及如何映射。
17. 作为用户，我希望未文档化的不受支持字段保持原样并报告为 `unsupported` 或 `partial`，避免工具改动未知应用行为。
18. 作为维护者，我希望 Field Evidence Matrix 源自现有 Field inventory，防止测试、报告与文档悄然漂移。
19. 作为维护者，我希望已安装版本的内置主题与官方 schema 作为证据记录在案，使后续字段映射调整具备可审查依据。
20. 作为维护者，我希望共享 Palette Seam 先于各 Target 专属 seam 被测试，使通用可读性缺陷一次修复而无需在每个 Adapter 中重复修补。
21. 作为维护者，我希望 Adapter 测试拦截将 Dense primary text 映射到 `muted_foreground`、透明色或状态色的情况，让字段映射回归尽早暴露。
22. 作为维护者，我希望 fixture 测试保持确定性、真实截图保持独立的人工门禁，确保默认测试套件可靠且不伪称证明了视觉渲染。
23. 作为维护者，我希望既有 Preview → Apply → Verify → Rollback 安全契约不变，确保可读性改进不削弱可逆性。

## 实现决策

- 最高实现 Seam 是共享 Palette 生成器。它负责浅色 `foreground` 生成及既有对比度/外观校验，不感知 Target 专属字段名。
- 现有 Field inventory 仍是唯一结构化注册表。在其字段条目中扩展文本类别、配对背景角色、不透明度策略、参考主题与证据来源，而不引入第二套注册表。
- 面向人类阅读的 Field Evidence Matrix 由同一份清单数据派生，记录公开语义、Mode、UI 状态、相邻 UI region、预期 Visual role、预期背景角色、来源与版本基线。
- 证据来源优先级为：已安装版本的内置浅色主题 > 官方公开主题 schema > 用户主题（仅作补充证据）。互联网上的任意主题颜色不作为规范依据。
- Dense primary text 包含编辑器与终端正文、命令输出、面板、侧边栏、标签页、菜单、工具栏、浏览器文本与 Codex `ink`。
- Dense primary text 不包含语法高亮、ANSI 语义色、选区文本、禁用文本、占位文本、说明文本及错误/警告/成功状态文本。
- 浅色 Dense primary text 使用现有 `foreground` Visual role，由生成器产出为不透明、低彩度的 Neutral primary text，而非高彩度带 Seed 色偏的灰。
- `background_foreground` 继续用于深背景；`muted_foreground` 继续用于非活动、占位与说明字段；既有语义 `*_text` 角色继续承担语法、ANSI 与状态语义。
- 初期不新增 `neutral_foreground` Palette 角色；只有当 Field Evidence Matrix 证明现有角色无法表达该语义区分时才可引入新角色。
- 浅色 Dense primary text 在其实际 surface 上须达到 `7:1` 对比度；其他普通或状态文本沿用适用的 `4.5:1` 目标，深背景文本保持 `7:1`。
- Dense primary text 必须不透明，不得使用 `muted_foreground`、透明色或语义状态色。背景、选区与装饰区域在 Target schema 支持时仍可使用透明度。
- 各 Target Adapter 继续负责将公开字段映射到 Visual role 与实际背景配对，不得直接抄袭参考主题色值。
- 修复顺序遵循最小共享 Seam：多 Target 共同失效时修共享浅色 `foreground` 生成；单 Target 或单字段失效时修对应 Adapter；无法验证的私有字段保持 `unsupported` 或 `partial`。
- Windows 系统模式、自动取色、高对比度设置、Chrome 手动激活及全部既有 Preview/Apply/Verify/Rollback 契约保持不变。
- 本次变更覆盖全部六个 Target 以及两个代表性浅色 Seed Color：`#10B981` 与 `#FFD700`。

## 测试决策

- 测试在最高可用 Seam 断言外部行为：检查生成的 Palette/Plan 数据、字段清单报告、JSON/TOML/主题产物及 AdapterResult 元数据，而非私有配色辅助函数调用。
- Palette 测试覆盖浅色 Neutral primary text、不透明度、实际浅色表面上 `7:1` Dense primary text 对比度、既有的 `4.5:1` 次级/状态对比度、深背景 `7:1`、表面分离，以及非文字角色对 Seed Color 身份的保留。
- Field inventory 测试覆盖新增的证据元数据、稳定的来源/版本字段、文本分类与配对背景角色，同时验证既有清单消费方继续获得字段级能力信息。
- VS Code 家族测试将生成的浅色主题字段与基于证据的映射对照，涵盖编辑器、终端、面板、侧边栏、活动栏、标题栏、状态栏、标签页、列表、菜单、输入框、浮层组件、面包屑、设置、链接与诊断信息。
- Windows Terminal 测试将浅色 Scheme 字段、默认前景/背景配对、标签页/窗口文本字段及 ANSI/状态映射与清单对照；语义 ANSI 色不按 Dense primary text 处理。
- Codex 测试验证浅色 `ink` 与已知浅色表字段使用中性主色角色，语义色保持专用角色，且未知配置键原样保留。
- Chrome 测试检查浅色 manifest 颜色以及工具栏、标签页、书签栏、新标签页和地址栏文本相对预期背景角色的配对。
- Windows 测试验证受支持的用户可见输出保持安全，且可读性改动不会改变系统模式、自动取色或高对比度行为。
- 回归测试显式拦截将 Dense primary text 字段映射到 `muted_foreground`、透明值或语义状态色的情况。
- 两轮人工截图验收覆盖全部六个 Target 在浅色模式下使用 `#10B981` 与 `#FFD700` 的表现；fixture 套件通过不足以构成视觉验收。
- 复用仓库既有的 Palette 测试、Field inventory 报告、Adapter 产物测试、fixture 替身及独立真机检查模式，不引入新测试框架或运行时服务。
- 仅文档规划阶段的验证命令为 `git diff --check`；运行时实现阶段须额外运行仓库标准测试与 CLI 检查。

## 范围之外

- 修改深色模式行为（为确保 Mode coherence 所需的双模式测试除外）。
- 将 VS Code、TRAE 或其他既有主题的具体色值直接复制到 One-Tone 输出中。
- 将所有文字字段一刀切抬高到 `7:1`；次级、语义与状态字段保留各自角色与适用阈值。
- 除上述颜色映射外的字体、字重、布局、间距、渲染引擎、动画或无障碍设置。
- 无法发现与验证的未文档化或私有 Target 字段。
- 新增第二份 Field inventory、新的主题插件框架、数据库、后台监听服务或渲染服务。
- Chrome 自动激活或 Windows 模式自动切换。
- 提交用户个人截图，或将提供的局部截图替代六 Target 验收矩阵。

## 补充说明

- 已确认的架构权衡是：将浅色 Dense primary text 中性化，同时在表面与强调角色中保留 Seed Color 身份。
- 已采纳的决策理由记录于 ADR 0008；Field Evidence Matrix、Dense primary text 与 Neutral primary text 已纳入项目术语表。
- 实现应先更新带版本的 Field inventory 及其证据报告，再调整 Adapter 映射，确保每处映射变更都有据可查。
- 仅在 fixture 输出、字段级报告与生成产物全部通过后再采集真实截图；发现的问题应归类为共享 Palette 缺陷、Adapter 映射问题、Target 渲染限制或不受支持字段。
