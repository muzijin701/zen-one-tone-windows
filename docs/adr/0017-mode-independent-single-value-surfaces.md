# ADR 0017：Windows 与 Antigravity Hub 的模式无关单值表面

[English](0017-mode-independent-single-value-surfaces.en.md)

## 状态

已接受 — 2026-11-24；修订 [ADR 0014](0014-windows-desktop-wallpaper-mode-matching-and-palette-refinement.md) 与 [ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.md)。

[ADR 0026](0026-verify-antigravity-hub-background-cache.md) 修订了 Antigravity Hub 的校验规则。

## 背景

在 [ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.md) 下，One-Tone 将 Windows 切换为原生自定义模式（`SystemUsesLightTheme = 0`，保留用户 `AppsUseLightTheme`），使任务栏与开始菜单强调色在无需后台守护进程的情况下原生持久生效。全部双模式 Target（`terminal`、`vscode`、`trae`、`antigravity-ide`、`chatgpt-app`、`matlab` 以及 Antigravity `config.json`）均会在运行时自动跟随 `AppsUseLightTheme` 切换。

然而，四个不具备成对浅/深存储槽位的单值设置仍与执行时刻观察到的 `AppsUseLightTheme`（`Effective Windows mode`）耦合，同时 Shell 强调色也存在间接耦合：

1. **桌面壁纸与兜底底色（`wallpaper`、`IDesktopWallpaper::SetBackgroundColor`、`Control Panel\Colors\Background`）**：根据 `AppsUseLightTheme` 生成浅色或深色 `surface` PNG/颜色。
2. **非活动标题栏（`AccentColorInactive`）**：从 `effective_mode` Palette 中读取 `surface_subtle`。
3. **Antigravity Hub 表面（`%APPDATA%\Antigravity\app_storage.json` 中的 `hubSurfaceBackgroundColor`）**：根据 `AppsUseLightTheme` 写入浅色或深色 `surface`。
4. **Windows Shell 强调色（`shell_accent`、`AccentPalette`、`AccentColor`、`AccentColorMenu`、`StartColorMenu`、`ColorizationColor`、`ColorizationAfterglow`）**：尽管 `SystemUsesLightTheme` 固定为深色（`0`）且 Shell 图标固定为白色，仍从 `plan.palette_for(effective_mode)["accent"]` 读取而非直接从 `plan.seed_color` 派生。

由于 Windows 与 Antigravity `app_storage.json` 对这些字段均只暴露单个值，后续在 Windows“设置”中切换 `AppsUseLightTheme` 会造成视觉漂移，并导致只读 `verify` 失败，直到用户重新运行 `sync`。

## 决策

1. **直接从 `Seed Color` 派生单值表面（模式无关）**：
   - 在 OKLCH 中引入 `mode_independent_surface(seed_color)`：一种低彩度、中深调的色调表面，保留 Seed 色相（灰阶种子保持中性），对 `#FFFFFF` 保证 WCAG `>= 4.5:1` 对比度以保障桌面图标标签可读，同时比原始高饱和主色更克制，兼顾浅色与深色前景窗口。
   - 将 `mode_independent_surface(plan.seed_color)` 统一应用于 Windows 生成的壁纸 PNG、`IDesktopWallpaper::SetBackgroundColor`、`Control Panel\Colors\Background` 以及 Antigravity `hubSurfaceBackgroundColor`。
2. **阶梯区分的模式无关 `AccentColorInactive`**：
   - 在 OKLCH 中引入 `mode_independent_inactive_titlebar(seed_color, shell_accent=...)`：同色相、低彩度的表面，在明度上与 `mode_independent_surface` 拉开步距（`|ΔL| >= 0.06`）并与 `shell_accent` 保持区分，同时对 `#FFFFFF` 维持 `>= 4.5:1`，使非活动原生窗口既能与背后桌面壁纸分开，也能与活动标题栏区分。
3. **将 Windows Shell 强调色与 `AppsUseLightTheme` 解耦**：
   - 直接从 `plan.seed_color` 计算 `shell_accent` 与 8 槽位 `AccentPalette`（保障固定白色 Shell 图标达到 `>= 3.0:1`），不再索引 `plan.palette_for(effective_mode)`。
4. **退役 `Effective Windows mode` 并将 `APPEARANCE_POLICY` 升至 `2026-11-24.v9`**：
   - 移除 `effective_windows_mode` 与 `antigravity.app_mode` 追踪；Preview、Apply 与 Verify 不再随 `AppsUseLightTheme` 改变单值输出的预期。
   - 将 `APPEARANCE_POLICY` 版本号升至 `2026-11-24.v9`（以 `windows.single_value_surfaces` / `antigravity.hub_surface` 取代 `windows.wallpaper_mode_matching` / `antigravity.hub_mode_matching`），使旧 Plan 须经 Preview 重新生成，历史 Transaction Rollback 仍保持独立。

## 影响

- 单次 `sync` 之后，在 Windows 应用模式（`AppsUseLightTheme`）的浅色与深色之间任意切换，所有双模式应用自动切换，而单值桌面表面、Shell 强调色、非活动标题栏与 Antigravity Hub 保持一致，且无需重新运行 `sync` 或引入后台守护进程即可通过 `verify`。
- `WindowsAdapter` 与 `AntigravityAdapter` 的输出完全由 `plan.seed_color` 确定，与 `plan.mode` 或运行时 `AppsUseLightTheme` 无关。
- `v8` 及更早的旧 Plan 会在 `load_plan` 时以 `PlanIntegrityError` 被拒绝，需重新 Preview；既有 Transaction Snapshot 仍可干净回滚。

## 备选方案

- **直接将原始 `Seed Color` 写入壁纸、`AccentColorInactive` 与 `hubSurfaceBackgroundColor`**：否决，因为鲜艳或明亮的 Seed Color（如 `#39FF14`、`#FACC15`）会让全屏壁纸刺眼、淹没白色桌面图标标签，并使 `AccentColorInactive` 与活动标题栏撞色。
- **删除 `AccentColorInactive` 让 Windows 自动切换非活动原生标题栏，或不再托管 `hubSurfaceBackgroundColor`**：否决，因为用户更希望拥有显式、与 Seed 协调且边界清晰的非活动标题栏和统一的 Antigravity Hub 表面，而非放任为未受管的系统默认灰。
- **添加后台守护进程或计划任务监听 `AppsUseLightTheme` 变化并重写壁纸与注册表**：否决，以维护零后台守护进程、确定性的事务架构（ADR 0006/0014/0015）。
