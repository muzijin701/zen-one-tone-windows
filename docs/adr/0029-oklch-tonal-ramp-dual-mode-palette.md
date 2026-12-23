# ADR 0029：纯 OKLCH 显色色调阶梯双模式配色引擎

[English](0029-oklch-tonal-ramp-dual-mode-palette.en.md)

## Status

已接受（2026-12-23）。取代 [ADR 0004](0004-appearance-safe-palette.md)、[ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.md) 与 [ADR 0027](0027-continuous-seed-color-palette.md) 中关于固定冷蓝正文（HLS `hue=0.58`）、硬封顶 `0.17` 强调彩度与低效双层网格穷举的旧实现；保留 `continuous-srgb-v2` 经实机验证的清晰显色底色辨识度、全 sRGB 连续无断点映射、模式共享主色身份、硬对比度门槛（正文 `7:1`、语义/功能文字 `4.5:1`、交互边界 `3:1`）与独立历史回滚承诺。

## Context

`continuous-srgb-v2`（`v20`）的双模式大面积表面具备清晰可辨的主题色感（如标准绿 `#008000` 浅色护眼绿底与深色森林绿底），但存在四类实现短板：

1. **正文与按钮字违背中性承诺**：`_readable_foreground()` 沿用旧 HLS 并写死冷蓝青色相（`hue = 0.58`），导致纯灰、纯黑、纯白、正红与正绿主题的正文与按钮文字永远带冷蓝偏色（`#1F2428` / `#DEE0E3`）。
2. **强调色彩度与深色可读性受限**：`accent` 彩度硬封顶 `0.17` 导致纯红发三文鱼粉；深色模式下 `#008000` 等较深主色未做适度提亮，交互存在感偏沉。
3. **网格穷举效率低下且混用 HLS**：双层网格枚举导致单次双模式色板生成耗时约 `103 ms`。
4. **过度压低表面彩度的早期尝试（`v22` / `v23`）实机观感不佳**：若把浅色表面彩度砍到 `C ≤ 0.014` 且把深色压到 `L = 0.145–0.210, C ≤ 0.018`，绿色主题实机浅色会发冷灰/薄荷青、深色会近乎纯黑（甚至连带令 GitHub Copilot 匹配器误判成纯黑主题 `Noir Essence`）；若把绿色 `success` 避让推过 `150°`（如 `157.4°`），还会进一步引入青蓝偏色。

## Decision

在保留 `v20` 清晰显色色调阶梯体感的基础上，使用统一的纯 OKLCH 算法（**OKLCH Tonal Ramp v4**，`oklch-tonal-ramp-v4-tinted`）重构 `one_tone.palette`：

1. **清晰显色的双模式色调阶梯（彻底避免浅色发冷灰与深色发黑）**：
   - 浅色模式：`background`（`L=0.860, C ≤ 0.048`）→ `surface_subtle`（`L=0.895, C ≤ 0.045`）→ `surface`（`L=0.930, C ≤ 0.040`）→ `surface_raised`（`L=0.965, C ≤ 0.032`），较 `v20` 略提清半档同时保留一眼可辨的主题色感；`border`（`>= 1.55:1`）与 `selection_background`（`>= 1.75:1`）层次清晰。
   - 深色模式：`background`（`L=0.200, C ≤ 0.044`）→ `surface_subtle`（`L=0.230, C ≤ 0.045`）→ `surface`（`L=0.265, C ≤ 0.044`）→ `surface_raised`（`L=0.310, C ≤ 0.044`），恢复 `MODE_DARK_SURFACE_MIN_LUMINANCE = 0.005`，彻底远离纯黑并保持纯正深色调。
2. **自然彩度与温和提亮的深色主强调色**：
   - 强调色彩度上限提升至 `min(0.22, tint * 1.05)`（由 OKLCH→sRGB 色域二分自然收口），保留正红、正绿、正蓝本味，黑/白/灰彻底纯中性。
   - 浅色主强调色映射至稳重饱满区间（`start_l ∈ [0.44, 0.54]`）并优先搭配浅色按钮字；深色主强调色从 `v20` 温和提亮至自然区间（`start_l ∈ [0.58, 0.66]`，如 `#008000 → #389F33`），清晰满足 `>= 3.5:1` 对比度而不发荧光。
3. **全链路纯 OKLCH 正文与二分求解**：彻底移除 `colorsys` / HLS 路径；所有文字角色在 OKLCH 中二分求解，黑/白/灰彻底纯中性（`C = 0`），有彩色正文带极微弱同色温（`C ≤ 0.006`），单次双模式生成耗时降至约 `1–2 ms`。
4. **语义色谐调且禁止绿色漂移至青蓝**：保持红/黄/绿/青/蓝/紫语义直觉不变；同色系微避让中强制将 `success` / `success_text` 锁定在纯正绿区间（`H ≤ 149.4°`，禁止推入 `> 150°` 青绿），并结合明度差与 `accent_text` 区分，消除绿主题浅色发青偏蓝问题。
5. **策略版本与默认示例色**：将 `APPEARANCE_POLICY["revision"]` 升至 `2026-12-23.v24`（`palette_algorithm = "oklch-tonal-ramp-v4-tinted"`），旧 Plan 需重新 `Preview`；面向用户的文档与 Skill 示例默认绿色统一采用 CSS 标准绿 `#008000`。

## Consequences

- 全部 1,331 个 RGB 采样网格点与 27 个 RGB 顶点均通过双模式一致性、对比度硬门槛与 VS Code Diff/焦点边框回归；`#008000` 浅色呈纯正清透绿底（`#D9EFD7`）、深色呈清晰森林绿底（`#182B16`）、`success` 保持纯绿（`H ≈ 149°`），GitHub Copilot 亦准确匹配回绿系预设（`Gruvbox Material`）而非纯黑预设。
- 在极低彩度（`C < 0.008`）的 8-bit 量化噪声区，跳过无物理意义的色相角度断言以避免单通道 1-bit 舍入误报。
- 历史 `2026-12-23.v23` 及更早 Plan 无法直接 `apply`，需重新执行 `preview`；已有事务的 `rollback` 仍独立可用。
