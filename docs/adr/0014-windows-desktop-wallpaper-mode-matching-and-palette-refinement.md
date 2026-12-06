# ADR 0014：`IDesktopWallpaper` 多显示器同步、有效 Windows 模式匹配与 OKLCH 色板细化

[English](0014-windows-desktop-wallpaper-mode-matching-and-palette-refinement.en.md)

## 状态

已接受 — 2026-11-19；扩展 [ADR 0004](0004-appearance-safe-palette.md)、[ADR 0006](0006-mode-coherence-and-system-following.md)、[ADR 0010](0010-evidence-backed-appearance-policy.md) 与 [ADR 0011](0011-single-plugin-antigravity-and-standard-editor-paths.md)；其中单值表面的模式匹配由 [ADR 0017](0017-mode-independent-single-value-surfaces.md) 修订。

## 背景

在真实 Windows 11 双显示器环境上的验证暴露出四个缺陷：

1. `WindowsDesktopBackend.set_wallpaper()` 仅调用了旧版 `SystemParametersInfoW(SPI_SETDESKWALLPAPER, ...)`，且 `verify()` 仅读取 `HKCU\Control Panel\Desktop\WallPaper`。当 Windows 资源管理器在多显示器上处于无壁纸纯黑状态（`Custom.theme` 中 `Wallpaper=` 且 `Background=0 0 0`）时，即使注册表 `verify` 通过，`IDesktopWallpaper` 实际仍为空（`""`）且底色为 `#000000`。
2. `WindowsAdapter` 与 `AntigravityAdapter`（`hubSurfaceBackgroundColor`）始终读取 `plan.palette_for(plan.mode)`（默认 `"dark"`），导致即便用户的 Windows Shell 或应用模式处于浅色，也会应用深色壁纸、背景与强调色。
3. 在 `palette.py` 中，`muted_foreground` 在视觉上塌缩到 `foreground`（`ΔE_OK < 0.012`）；浅色调表面略显发灰发闷，而浅色强调色先牺牲彩度再调明度（`#22C55E` 退化为偏灰的 `#648068`）；Terminal 与 VS Code 的 ANSI `blue`/`purple`/`cyan` 全部塌缩到 `accent_text`。
4. `TerminalAdapter` 在注册的 `One Tone Light` 窗口主题中硬编码了 `"applicationTheme": "dark"`。

## 决策

1. **现代 `IDesktopWallpaper` COM 集成**：通过标准库 `ctypes`（零外部依赖）调用 Windows `IDesktopWallpaper` COM 接口，为所有显示器设置生成的纯色 PNG 壁纸（`SetWallpaper`）、同步桌面兜底底色（`SetBackgroundColor`），并在 `verify()` 中逐显示器校验壁纸状态与底色。继续同步更新 `SystemParametersInfoW` 以照顾旧版注册表读取方并在 COM 不可用时兜底。Snapshot 与 Rollback 保留原有壁纸路径与底色。
2. **不改动系统模式的有效 Windows 模式匹配**：
   - Windows 壁纸、桌面底色与 Shell 强调色根据当前 `SystemUsesLightTheme` 选择有效 Mode（缺失时依次回退至 `AppsUseLightTheme`、`plan.mode`），既不修改 Windows 浅深开关，也不引入后台常驻进程。
   - Antigravity 的 `hubSurfaceBackgroundColor` 根据当前 `AppsUseLightTheme` 选择有效 Mode（在 Preview 阶段记录于带 Hash 的 `antigravity` 目标实例中，缺失时回退至 `plan.mode`）。
3. **OKLCH 色板与语法/ANSI 区分细化**：
   - 生成具备清晰视觉层级的 `muted_foreground`（与 `foreground` 保持 `ΔE_OK >= 0.08`，同时维持 `>= 4.5:1` 对比度）。
   - 将浅色色调表面调得更加清爽明亮（`L ≈ 0.825..0.976` 且彩度受控），并在 `_contrast_safe_accent()` 中优先保留 Seed 彩度，使浅色与深色强调色都保持鲜明而不丢失 Seed 色相。
   - 新增独立的语义文字角色（`info_text`、`purple_text`、`cyan_text`，在 `surface` 上均满足 `>= 4.5:1`），并将 Terminal 与 VS Code 的 ANSI 蓝/紫/青色以及编辑器语法记号（`function`、`type`、`keyword`、`string`、`constant`）映射到视觉可分辨的角色。
4. **修复 Windows Terminal 浅色主题**：在 `_theme_colors()` 中使 `window.applicationTheme` 与各自注册主题的模式一致（`One Tone Light` 用 `"light"`，`One Tone Dark` 用 `"dark"`），同时按 ADR 0011 继续保持 `One Tone Dark` 为默认活动 Terminal 主题。
5. **保留 ChatGPT App 代码主题枚举**：保持 `desktop.appearanceLightCodeThemeId` 不变，因为该字段仅接受内置语法主题标识符而非自定义 Palette 颜色。

## 影响

- 多显示器 Windows 11 桌面可从纯黑或原有图片壁纸可靠切换，且 `verify` 能检出真实的资源管理器壁纸不一致，不再因陈旧注册表值误报通过。
- 浅色 Windows 用户将获得浅色壁纸、浅色强调色与浅色 Antigravity Hub 表面；后续若切换 Windows 系统浅/深色，需要重新执行 `sync`（无后台监听进程）。
- `APPEARANCE_POLICY` 版本号升至 `2026-11-19.v5`，因此旧 Plan 须经 Preview 重新生成，历史 Transaction Rollback 仍保持独立。

## 备选方案

- **不生成 PNG 而直接将 Windows 切换为原生纯色模式**：否决，因为在 Rollback 恢复用户原有图片壁纸时，相比通过 `IDesktopWallpaper` 管理逐显示器 PNG 加 `SetBackgroundColor` 更加脆弱。
- **添加后台任务或服务在 Windows 模式切换时自动更换壁纸**：否决，以保持零后台守护进程与可预测的事务架构（ADR 0006/0009/0010）。
- **直接修改 `AppsUseLightTheme`/`SystemUsesLightTheme`**：否决，以维护用户对 Windows 浅深开关的自主控制权（ADR 0006）。
