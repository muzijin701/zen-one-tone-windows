# ADR 0019：受管进程关闭、Chrome 新标签页清理与跨目标可靠性

[English](0019-managed-process-shutdown-and-reliability.en.md)

## 状态

已接受 — 2026-11-25；取代 [ADR 0016](0016-matlab-desktop-mlsettings-target.md) 与 [ADR 0018](0018-chrome-native-preferences-dynamic-theme.md) 中关于不终止进程的条款。

## 背景

1. **运行中的 `chrome.exe` 与 `MATLAB.exe` 阻塞工作流连续性**：在 [ADR 0016](0016-matlab-desktop-mlsettings-target.md) 与 [ADR 0018](0018-chrome-native-preferences-dynamic-theme.md) 下，One-Tone 拒绝终止正在运行的 Chrome 或 MATLAB 进程，在 Apply 时返回 `skipped`、在 Rollback 时返回 `failed`。在交互式 Skill 使用（`sync`、`apply`、`rollback`）中，Chrome 后台进程（托盘/扩展宿主）与打开的 MATLAB 会话反复打断单步统一换色与回滚流程。
2. **Chrome 新标签页自定义背景遮挡统一主题色**：Chromium 的 `ThemeService` 虽然应用了 `user_color2`，但用户配置的 `Preferences` 中的 `ntp.custom_background_dict` 与 `ntp.custom_background_local_to_device` 仍会继续在新标签页上绘制自定义背景图片。
3. **跨目标可靠性与性能缺口**：
   - `_sync()` 无条件对全部 `plan.targets` 重新执行 `verify_plan()`，将 `skipped`（未修改）的 Target 误报为 `failed` 而未保留 `skipped`。
   - `WindowsAdapter.rollback()` 无条件将备份壁纸复制覆盖到 `old_path` / `dest_path`，当用户原壁纸位于只读 Windows 系统目录（`C:\Windows\Web\Wallpaper\...`）时抛出 `PermissionError`；同时 `generate_wallpaper()` 以非原子方式写出过大的 `1920x1080` PNG。
   - `CodexAdapter` 未将 `config_path` 冻结进 `Plan.target_instances`，且 `CodexAdapter`、`AntigravityAdapter` 与 `VSCodeFamilyAdapter` 采用整文件 `shutil.copy2` 回滚，而非原子/字段级恢复。
   - `VSCodeFamilyAdapter` 与 `TerminalAdapter` 用 `json.dumps()` 重写 `settings.json`，抹除了用户的 JSONC 注释。
   - `create_plan()` 分别为浅色与深色调用 `generate_palette()`，将两种模式重复计算了两次。

## 决策

1. **在写入阶段为 `chrome` 与 `matlab` 采用默认 `Managed process shutdown`**：
   - 仅在 `Apply`、`sync` 与 `Rollback` 期间（绝不在 `Preview`、`Detect` 或 `Verify` 期间），当检测到 `chrome.exe` 或 `MATLAB.exe` 正在运行时，One-Tone 先发送优雅终止信号（`taskkill /IM <exe> /T`）并轮询最多 3 秒；若进程仍存活，则强制终止进程树（`taskkill /F /IM <exe> /T`），并在触碰目标文件前再次确认进程已退出。
   - 完成后**不**自动重新启动应用程序。
   - `Live-process write guard` 仍严格保持**失效封闭**：若初始或关闭后的 Win32 进程枚举失败（`unknown`），则在不调用终止命令的情况下阻止写入；若进程在关闭后仍存活也阻止写入，且 `os.replace` 前的检查继续防护写入中途的进程重启或并发文件替换。
2. **将 Chrome 受管清理扩展至新标签页背景键（共 `10` 个受管键）**：
   - 保持单一活动 Profile 发现优先级（`ONE_TONE_CHROME_PREFERENCES` > `Local State` `profile.last_used` > `Default`），并继续不触碰 `Secure Preferences`、`Sync Data/LevelDB` 与 `account_values`。
   - 将 `ntp.custom_background_dict` 与 `ntp.custom_background_local_to_device` 纳入 Chrome `Apply` 时的受管清除键，并在 `Rollback` 时按字段级恢复（含清理空 `ntp` 容器）。
3. **修复 `sync` 状态保真度、Windows 壁纸回滚、冻结 `chatgpt-app` 实例，并升级各 Adapter 回滚机制**：
   - `_sync()` 复用内部 `apply_plan` 的校验结果，为未执行写入的 Target 保留 `skipped`/`failed` 状态，而不再把跳过的 Target 标记为 `failed`。
   - `WindowsAdapter.rollback()` 仅在目标路径缺失时才从快照恢复原壁纸文件，避免在只读系统壁纸上触发 `PermissionError`；`generate_wallpaper()` 默认改为 `64x64` 并使用 `atomic_write_bytes`。
   - `CodexAdapter` 暴露并在 Preview/Plan 中冻结 `target_instance()`（`config_path`，当 `target_instances` 中存在时），并以原子方式执行回滚。
   - `AntigravityAdapter` 与 `VSCodeFamilyAdapter` 执行原子性的字段级 / `extensions.json` 条目级 Rollback（同时保留对旧快照的回退兼容），完整保留 Apply 后的用户偏好与新安装的扩展。
4. **在 `vscode`、`trae`、`antigravity-ide` 与 `terminal` 上保留 JSONC 注释并提供安全回退**：
   - 实现零依赖的 JSONC 键修补辅助函数（`patch_jsonc_object`），原地更新、插入或移除指定顶层键，同时保留 `//` 与 `/* */` 注释及缩进；通过 `loads_jsonc` 验证语义等价，验证失败时安全回退到 `json.dumps()`。
5. **优化色板生成并升级元数据版本**：
   - 新增 `generate_mode_palettes(seed_color)`，使 `create_plan()` 在单次共享计算中构建浅色与深色色板，并将 `_channel_luminance` 对齐到 `0.04045` 的 sRGB 线性化阈值。
   - 将 `APPEARANCE_POLICY` 升至 `2026-11-25.v11`（`chrome = "native_preferences_system_following_tonal_spot_clean_ntp"`、`live_process_shutdown = "graceful_3s_then_force_no_relaunch"`），并将 `_INVENTORY_VERSION` 升至 `2026-11-25.v5`。

## 影响

- `sync`、`apply` 与 `rollback` 不再因后台 `chrome.exe` 或打开的 `MATLAB.exe` 会话而卡住，同时保持只读命令与失效封闭安全边界不变。
- 运行 MATLAB 会话的用户须在执行 `sync`/`apply`/`rollback` 前保存未保存的工作区状态，因为超过 3 秒优雅退出窗口仍无响应的进程会被强制终止。
- Chrome 新标签页始终呈现基于主色派生的纯色表面而不残留自定义背景图片，且回滚干净。
- 全部桌面目标的回滚均为原子操作、不破坏只读系统壁纸，并保留 Apply 后的编辑与扩展。
- `v10` 及更早的旧 Plan 须在 `2026-11-25.v11` 下重新 Preview，历史 Transaction Rollback 仍保持独立。

## 否决方案

- **坚持要求用户手动关闭 Chrome/MATLAB**：否决，因为 Chrome 后台托盘进程与活动会话频繁打断单步 `sync` 与 `rollback` 的连续性。
- **不给优雅退出窗口直接执行 `taskkill /F`**：否决，因为 Chrome 会弹出“恢复页面”提示条，而 MATLAB 会失去刷盘干净退出的机会。
- **写入完成后自动重启 Chrome**：否决，以避免未经请求弹出浏览器窗口或干扰无界面/脚本化执行。
- **同步 `Local State` 中的全部 Chrome Profile**：暂缓；单一活动 Profile 依然更清晰、风险更低。
- **JSONC 注释补丁遇到非常规语法时直接让 `Apply` 失败**：否决，改用语义校验加安全回退到标准 JSON 格式化的方案。
