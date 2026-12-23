# ADR 0029：纯 OKLCH 现代微染色调阶梯双模式配色引擎

[English](0029-oklch-tonal-ramp-dual-mode-palette.en.md)

## Status

已接受（2026-12-23）。取代 [ADR 0004](0004-appearance-safe-palette.md)、[ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.md) 与 [ADR 0027](0027-continuous-seed-color-palette.md) 中关于重色护眼浅底、固定冷蓝正文（HLS `hue=0.58`）、硬封顶 `0.17` 强调彩度与写死语义色相的旧色板参数约定；保留全 sRGB 连续无断点映射、模式共享主色身份、硬对比度门槛（正文 `7:1`、语义/功能文字 `4.5:1`、交互边界 `3:1`）与独立历史回滚承诺。

## Context

旧版 `continuous-srgb-v2` 配色器在实际桌面使用和全色域审查中暴露出五类根本设计短板：

1. **正文与按钮字违背中性承诺**：`_readable_foreground()` 仍沿用旧 HLS 且写死冷蓝青色相（`hue = 0.58`），导致纯灰、纯黑、纯白、正红与正绿主题的正文与按钮文字永远带冷蓝偏色（`#1F2428` / `#DEE0E3`）。
2. **浅色底色过浓且外框过暗**：浅色模式 `surface` 明度仅 `0.915`、彩度上限 `0.056`，外框 `background` 低至 `0.840`，整体偏向重彩护眼纸，与 Chrome 原生 Material You 浅色界面存在明显浓淡割裂。
3. **强调色明度与彩度失衡**：`accent` 彩度死封顶 `0.17` 导致纯红发三文鱼粉、纯绿发灰；偏暗主色（如 CSS 标准绿 `#008000`）在深色模式下不做提亮，观感暗沉。
4. **同色系语义文字撞色**：6 个固定语义色相在主色为绿色时与 `accent_text` 距离过近（`deltaE ≈ 0.06`），难以肉眼区分强调字与成功字。
5. **网格穷举效率低下且混用 HLS**：双层网格枚举导致单次双模式色板生成耗时约 `103 ms`。

## Decision

回归“选定一个主色，生成该颜色的 2 套高颜值深浅主题”的第一性原理，重写 `one_tone.palette` 为统一的 **OKLCH Tonal Ramp v3**（`oklch-tonal-ramp-v3`）：

1. **现代微染一体色调阶梯（对齐 Material 3 / Fluent 2 / Chrome）**：
   - 浅色模式采用清爽柔亮微染底色与自然纵深：`background`（`L=0.908`）→ `surface_subtle`（`L=0.938`）→ `surface`（`L=0.966`, `C ≤ 0.014`）→ `surface_raised`（`L=0.992`），去掉厚重暗色外框，与 Chrome 原生 Material You 浅色观感统一。
   - 深色模式采用深邃克制微染炭底：`background`（`L=0.180`）→ `surface_subtle`（`L=0.210`）→ `surface`（`L=0.242`, `C ≤ 0.020`）→ `surface_raised`（`L=0.280`）。
2. **浅深自适应主强调色 + 自然彩度保留**：
   - 释放 `0.17` 死封顶至 `min(0.23, tint * 1.05)`（由 OKLCH→sRGB 色域二分自然收口），保留正红、正绿、正蓝本味，同时通过连续曲线让黑/白/灰彻底纯中性。
   - 浅色主强调色平滑映射至稳重饱满区间（起始 `L ∈ [0.44, 0.55]`）并优先搭配清晰浅色文字（`>= 4.5:1`）；深色主强调色平滑抬亮至通透醒目区间（起始 `L ∈ [0.67, 0.78]`）并配深色文字，彻底解决 `#008000` 等标准深主色在深色模式下发闷的问题。
3. **全链路纯 OKLCH 正文与二分求解**：彻底移除 `colorsys` / HLS 路径；正文与按钮字全部在 OKLCH 中用明度二分求解，黑/白/灰彻底纯中性（`C = 0`），有彩色正文带极微弱同色温（`C ≤ 0.008`），单次双模式生成耗时降至约 `1–2 ms`。
4. **语义色统一谐调与同色系安全微避让**：保持红/黄/绿/青/蓝/紫语义直觉不变；当语义色与主色色相距离小于 `0.07`（约 `25°`）时，用平滑连续函数在同语义家族内微调色相（上限 `≤ 15°`）并微调明度，确保绿主色下 `accent_text` 与 `success_text` 清晰可辨且相邻主色无跳变。
5. **策略版本与默认示例色**：将 `APPEARANCE_POLICY["revision"]` 升至 `2026-12-23.v22`（`palette_algorithm = "oklch-tonal-ramp-v3"`），旧 Plan 需重新 `Preview`；面向用户的文档与 Skill 示例默认绿色统一采用 CSS 标准绿 `#008000`。

## Consequences

- 全部 1,331 个 RGB 采样网格点与 27 个 RGB 顶点均通过双模式一致性、对比度硬门槛与 VS Code Diff/焦点边框回归；相邻色连续性最大跳变降至 `~0.011`。
- 全桌面现代浅/深表面与 Chrome 原生 Material You 及 GitHub Copilot 内置现代预设的感知距离整体显著缩小。
- 历史 `2026-12-23.v21` 及更早 Plan 无法直接 `apply`，需重新执行 `preview`；已有事务的 `rollback` 仍独立可用。
