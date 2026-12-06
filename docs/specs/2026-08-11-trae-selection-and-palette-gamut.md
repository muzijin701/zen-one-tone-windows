# TRAE 选区可读性与 Palette 色域保持开发说明

[English](2026-08-11-trae-selection-and-palette-gamut.en.md)

状态：ready-for-agent

## 问题陈述

当 TRAE 中的 Markdown Preview 获得键盘焦点时，资源管理器会变为非活动树视图。生成的浅色主题提供了 `list.inactiveSelectionForeground`，却未提供配对背景色，导致 TRAE 回退到其自带的淡色非活动选区背景，同时仍保留 One-Tone 的浅色选区文字。反馈案例中选中文件名的对比度只有约 `1.06:1`，几乎不可辨认。列表焦点态也存在同样的配对缺失。

关于绿色主题偏蓝的反馈部分来自视觉感知，部分来自未处理的色板边界情况。对 Seed Color `#10B981`，生成的 Tonal surface 保持了 Seed 色相（约 162 度），但有意降低彩度形成柔和的青灰绿；源色本身即偏祖母绿/青绿而非黄绿。近中性正文角色也有意略偏冷，以保证 Dense primary text 清晰可读。这些取舍符合既有 Appearance-safe Palette 决策。

不过，部分明亮黄/橙色 Seed 确实存在共享 Palette 缺陷：直接按通道截断 sRGB 可能让浅色 Accent 偏离 Seed 色相过远，导致 Plan 校验拒绝该 Palette。这意味着工具虽未静默应用错误色板，但合法的用户颜色仍无法使用。

## 解决方案

补齐 TRAE 与 VS Code 使用的公开 VS Code 列表/树状态配对。非活动选中项与焦点项必须同时使用现有的 `selection_background` 与 `selection_foreground`，并按配对本身而非宿主回退背景评估对比度。将这些字段加入 Field inventory，使生成产物与 Verify 采用同一套受支持覆盖范围。

保留当前 Palette 语义：Tonal surface 与 Accent 保持在 Seed Color 的色相家族内；Dense primary text 保持中性与可读性优先。不因 `#10B981` 降彩度后观感偏冷而单独重调绿色表面。

将 Palette 转换中的超色域 sRGB 通道截断替换为确定性的色域映射：仅在必要时降低彩度，同时在目标色域允许范围内尽可能保持请求的 OKLCH 色相与明度。合法的高彩度 Seed 必须能生成一致的 Plan，而不因浅色 Accent 被截断进其他色相家族而失败。

## 用户故事

1. 作为 TRAE 用户，我希望 Markdown Preview 获得焦点后资源管理器中的选中项依然清晰可读，以便辨认当前选中的文件。
2. 作为 VS Code 用户，我希望非活动选中的列表/树项具有显式的前景/背景配对，避免宿主回退颜色破坏主题。
3. 作为编辑器用户，我希望获得焦点的列表项具有显式背景配对，保持键盘导航可读。
4. 作为用户，我希望普通、活动、非活动与焦点选区状态在视觉上保持连贯，避免焦点切换让文件名从清晰变为发白。
5. 作为用户，我希望 Seed Color 的 Tonal surface 保留其色相家族，使统一主题依然能认出源自所选主色。
6. 作为选择 `#10B981` 的用户，我希望得到柔和的祖母绿表面而非莫名其妙的蓝偏，使低彩度表面保持可预期。
7. 作为用户，我希望即使 Seed Color 饱和度很高，中性阅读正文也保持高对比度，便于长时间阅读 Markdown 与代码。
8. 作为选择明亮黄或橙色 Seed 的用户，我希望生成可用的 Palette 与 Plan，不因色域限制导致部分色相范围不可用。
9. 作为用户，我希望 Accent、边框与选区色转换到可显示 RGB 后仍留在 Seed 色相家族内，不会漂移成另一种颜色。
10. 作为维护者，我希望 Field inventory 收录每个受支持的列表/树字段，使生成主题与验证报告在覆盖范围上保持一致。
11. 作为维护者，我希望选区状态测试直接检验生成的主题产物，使字段缺失无需真实 TRAE 安装即可报错。
12. 作为维护者，我希望色板测试覆盖全色相扫描与已知暖色回归，避免只修绿色而遗留黄/橙 Seed 不可用的问题。
13. 作为维护者，我希望既有 Preview、Apply、Verify 与 Rollback 契约不变，确保可读性与色彩修复不削弱主题安全。
14. 作为用户，我希望除非能够发现并验证，否则 TRAE 专属私有界面继续保持 `unsupported`，避免 One-Tone 猜测未文档化字段。

## 实现决策

- 本次修复仅使用公开的 VS Code 列表/树颜色字段。将非活动选区与焦点背景映射到现有的 `selection_background`，前景继续配对 `selection_foreground`。
- 在现有 Field inventory 中补充相同的公开状态背景字段；不建立第二套字段注册表，也不加 TRAE 专属例外。
- 保留现有 `selection_background`/`selection_foreground` Palette 角色。缺陷在于 Adapter 映射与清单漏项，无需增加更多色板角色。
- 保持低彩度 Tonal surface 与中性 Dense primary text。Seed 身份体现在 Tonal surface、Accent、边框、选区与语义强调中，而普通阅读文本坚持可读性优先。
- 将每个请求的 OKLCH 颜色色域映射到 sRGB：在请求的色相与明度下寻找可落入 sRGB 色域的最高彩度；不独立截断 R/G/B 通道，也不引入第三方色彩库依赖。
- 在共享 Palette 转换 Seam 统一执行色域映射，使全部生成颜色角色行为一致；Adapter 不得逐个修补暖色。
- 保留既有的对比度、区域分离、Mode coherence 与安全 Plan 校验规则。暖色修复是让合规颜色满足这些规则，而非放宽阈值。
- 除非已安装版本证据证实其支持与行为，所有未文档化的 TRAE AI 面板字段与列表图标变体继续保持范围之外。
- 这些决策细化了既有 Appearance-safe Palette 与浅色文字可读性 ADR，无需新增 Palette 角色或新 ADR。

## 测试决策

- 在最高可用 Seam 测试：生成的 Palette/Plan 数据与 VS Code 家族主题产物；不对私有色域搜索循环或内部通道算术做单元测试。
- 添加产物回归，断言活动、非活动与焦点列表/树的前景/背景配对全部存在，且每组配对满足既有选区文字对比度目标。
- 验证 Field inventory 为 TRAE 所用的 VS Code 家族覆盖集报告了新增的两个公开字段。
- 保留既有普通侧边栏正文对比度检查，证明本次变更没有替代侧边栏的 Dense primary text 映射。
- 添加覆盖双模式、均匀分布高饱和色相 Seed 的 Palette 回归，确保大面积 Tonal 角色与 Accent 转换后均保持在既有色相家族容差内。
- 添加此前因 sRGB 截断而失败的明亮黄/橙色回归，验证其如今可生成有效且一致的 Plan，并继续通过对比度与区域分离检查。
- 复用仓库既有的 Palette、Plan 与 VS Code 家族产物测试模式，不新增浏览器自动化、图像对比框架、依赖或服务。
- fixture 通过后，在 TRAE 浅色模式下以 Markdown Preview 获得焦点进行人工验证：普通资源管理器标签、非活动选中项与焦点项都须清晰可读。将其记录为真机目标验收检查，而非确定性测试的替代品。
- 实现验证运行仓库标准测试套件、Skill CLI help 检查与 `git diff --check`。

## 范围之外

- 重调总体表面饱和度，或将 `#10B981` 重新定义为更偏暖的绿色。
- 强迫中性主正文、链接或语义 token 文字带上 Seed 色相。
- TRAE 私有 AI 面板颜色、未经验证的图标变体以及 Markdown Preview webview 样式。
- 更改 Windows 模式、自动取色、目标发现、Plan Hash、事务、Snapshot 行为、Apply、Verify 或 Rollback 语义。
- 从内置或第三方主题直接复制具体色值。
- 新增色彩管理依赖、后台进程、新的 Palette 角色或独立的字段证据注册表。

## 补充说明

- 非活动选区反馈属于配对缺失：生成的选区文字渲染在了 TRAE 回退背景上，与 Palette 的绿色色相行为无关。
- `#10B981` 生成的浅色表面在 OKLCH 中约 162 度，与 Seed 约 162.5 度一致；偏冷观感来自刻意的彩度收敛，并非实测色相漂移至蓝色。
- 明亮暖色暴露了真实的共享转换局限；在 Palette Seam 统一修复能让全部 Target 受益，避免在各 Adapter 中各自补偿。
- 真机目标验收门禁延续确定性 fixture 验证与视觉渲染证据相分离的既有原则。
