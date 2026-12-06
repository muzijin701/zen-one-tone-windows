# Plan 使用唯一规范的 Mode Palette 集合

[English](0002-plan-palette-single-source.en.md)

Plan 只持久化一个包含 `light` 与 `dark` 两套 Palette 的 `palettes` 映射；顶层 `mode` 仅作为选定或默认查询的 Mode。移除直接访问 `Plan.palette` 以及旧版持久化的 `palette` 字段，并拒绝旧版单 Palette Plan，以免 Apply 在缺少另一模式时进行猜测。各 Adapter 通过 `palette_for(mode)` 读取色板：单 Mode 输出使用选定 Mode，成对产物则显式选取两种 Mode。这使 Plan Hash 与 Apply 契约绑定到单一 Palette 来源，而无需引入新的 Palette 值对象或改动 Adapter 接缝。
