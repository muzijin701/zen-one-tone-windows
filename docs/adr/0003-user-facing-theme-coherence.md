# ADR 0003：面向用户的主题一致性与字段证据

[English](0003-user-facing-theme-coherence.en.md)

## 状态

已接受 — 2026-07-25；其中保留自动检测设置的部分由 ADR 0006 取代。

## 背景

One-Tone 旨在将用户的 Seed Color 一致地应用到 Windows、Windows Terminal、VS Code、TRAE、Codex 与 Chrome。Windows 系统浅色/深色模式属于既有的用户偏好，既不是 Seed Color 的来源，也不是 One-Tone 可以静默更改的设置。

有几类 Target 行为很容易混淆：

- Mode Palette 并非 Windows 系统模式；
- Windows Accent color 与 Taskbar accent display 是两个不同概念；
- 编辑器扩展可能已注册，但其主题未必处于激活状态；
- Chrome 需要独立的静态浅色/深色主题，并会生成多种文件格式；
- 技术字段清单并不等于向用户解释实际可见效果的说明。

## 决策

1. Seed Color 是跨所有 Target 的唯一视觉来源。浅色与深色是该 Seed Color 的两种呈现变体。One-Tone 不修改 Windows 系统模式、自动选取强调色或高对比度设置。
2. Windows 分别报告 Accent color 与 Taskbar accent display。浅色与深色模式均尝试启用 Taskbar accent display；浅色模式下的原生系统限制报告为 `partial`，但不导致整个 Windows Target 失败。这取代了早期的浅色模式 `not-applicable` 规则，详见 ADR 0009。
3. VS Code 与 TRAE 安装一个成对主题扩展。主题激活使用扩展清单中精确声明的浅色/深色标签。既有的 `window.autoDetectColorScheme` 偏好予以保留，不静默启用或禁用自动切换。
4. Chrome 仅暴露两个面向用户的规范未打包目录：Light 与 Dark。ZIP 压缩包、兼容别名与事务副本属于内部产物，不得作为额外主题呈现给用户。
5. 每个 Target 都维护带版本标识的 Field inventory，记录官方来源、版本基线、技术字段、Visual role、Mode 支持情况与能力状态。缺乏稳定官方 Schema 的字段不予猜测；TRAE 专属字段仅在经发现并可验证时使用。
6. 面向用户的 Preview 与 Verify 按视觉区域分组展示字段，仅在可展开的详情中显示技术字段与证据。用户应按 Target 和 Mode 选择主题，而非按原始配置键或生成的文件名选择。

## 证据基线

- Windows 设置与颜色注册表字段：[Windows common settings](https://learn.microsoft.com/en-us/windows/apps/develop/settings/settings-common)
- Windows Terminal 配置文件与成对配色方案：[Profile appearance](https://learn.microsoft.com/en-us/windows/terminal/customize-settings/profile-appearance)、[Color schemes](https://learn.microsoft.com/en-us/windows/terminal/customize-settings/color-schemes)
- VS Code 颜色字段与主题贡献点：[Theme Color Reference](https://code.visualstudio.com/api/references/theme-color)、[Contribution Points](https://code.visualstudio.com/api/references/contribution-points)
- Chrome 主题清单字段与色调：[Chrome themes](https://developer.chrome.com/docs/extensions/develop/ui/themes)
- TRAE 专属字段：不假定存在稳定的公开主题字段 Schema；仅依据已安装版本或公开主题发现结果。

## 影响

- 系统模式仍作为上下文可见，但不得覆盖产品的 Seed Color 语义。
- 即使主 Accent color 已成功应用并校验通过，部分 Windows 结果仍可能呈报为 `partial`。
- 编辑器激活变得确定，不再依赖扩展清单中不存在的基础标签。
- Chrome 输出清晰易懂：用户只需在两个目录间二选一，打包与回滚元数据保留为实现细节。
- Field inventory 的维护成为一项基于证据的文档工作；新增未公开字段必须先完成发现与验证，而非猜测映射。

## 否决方案

- 强制将 Windows 切换为深色或自定义模式以启用 Taskbar accent display：否决，因为这会改动用户的无障碍或个性化偏好。
- 将扩展安装等同于主题激活：否决，因为 Theme registration 与 Theme activation 是独立的 Target 能力。
- 将每个 ZIP、别名和事务副本都作为 Chrome 主题展示：否决，因为这会制造重复的用户选项而无新增视觉行为。
- 依据 VS Code 或实现相似性推断 TRAE 私有字段：否决，因为无法对照公开 Schema 进行验证。
