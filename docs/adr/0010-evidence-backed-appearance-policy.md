# ADR 0010：基于证据的外观策略

[English](0010-evidence-backed-appearance-policy.en.md)

## 状态

已接受 — 2026-10-05，用于落实用户的[官方主题覆盖与精简规格](../specs/2026-10-05-official-theme-coverage-and-slimming.md)。扩展 ADR 0001/0002/0006/0008；历史记录保持原状。

## 背景

此前的 Field inventory 仅覆盖常见颜色，可能暗示超出已安装版本的支持范围。新增的实心窗口行为不得静默扩大旧 Plan 的授权范围。字体、无障碍与其他无关偏好必须保持独立保留。ADR 0006 已选择原生系统跟随；新规格现明确以 `system` 替代早期保留应用 `appearanceTheme` 的行为。

## 决策

保留既有的 Palette → Plan → Adapter 产物 → Transaction 接缝。采用固定的可分发字段表，取固定版本公开文档与源自源码的已注册 Workbench 基线的交集；由独立夹具验证覆盖率。遇到未知版本时安全跳过或报告不支持。窗口实心化与装饰透明度采用独立策略；文字对比度按实际合成后的背景检验。

将当前的 Appearance policy 以及发现的字段/实例证据纳入 Plan Hash。在创建 Transaction/Snapshot 之前拒绝过时策略或已变更的字段契约，并要求重新执行 Preview。显式的历史 Transaction Rollback 继续独立运行。经确认的 Apply 会关闭受支持的 Windows/Terminal 透明项并将应用外观设为系统跟随，同时保留字体、系统模式、自动强调色选择、高对比度与未知键。

## 影响

当前已知的 Workbench 基线为 1.107.1 与 1.140.0；新增基线需要固定源码证据与独立覆盖夹具。旧 Plan 需要重新生成。全量受管产物的 Verify 保持只读；Configuration match 不等同于 Rendering acceptance。Chrome 激活保持手动；不引入新依赖、后台服务、监听器、通用序列化器或插件框架。详见[字段证据](../theme-field-coverage-evidence.md)。
