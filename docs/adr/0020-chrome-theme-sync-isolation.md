# ADR 0020：Chrome 主题同步隔离

[English](0020-chrome-theme-sync-isolation.en.md)

## 状态

已接受 — 2026-11-25；取代 [ADR 0018](0018-chrome-native-preferences-dynamic-theme.md) 中关于 Chrome Sync 提示及手动重置默认主题的条款；扩展 [ADR 0019](0019-managed-process-shutdown-and-reliability.md) 中的 Chrome `Preferences` 边界。

关于兼容性修订与当前实现状态，参见 [ADR 0024](0024-bind-theme-compatibility-to-plan.md)。

## 背景

在 [ADR 0018](0018-chrome-native-preferences-dynamic-theme.md) 与 [ADR 0019](0019-managed-process-shutdown-and-reliability.md) 落地后，对已登录的 Google Chrome 桌面 Profile 进行真实环境验证时发现：当 Chrome Sync 持有活动主题（`sync.themes = true` 且存在 `browser.theme.saved_local_theme`）时，即便已向 `Preferences` 写入新的 Seed Color（绿色 `#22C55E`，`user_color2 = -14498466`），Chrome 启动后仍会还原回用户云端的旧紫色主题（`-8635667`）。

在本地 Windows Google Chrome `158`（`Default` Profile，带完整备份/恢复）上进行的受控实机实验确立了确切的经验事实：

1. **`sync.*` 首选项不在 `Secure Preferences` 的 HMAC 保护范围内**：
   - 检查 `Secure Preferences` 显示 `"sync": {}` 且 `protection.macs.sync` 为 `None`。修改 `Preferences` 中的 `sync.*` 时，`Secure Preferences` 的 `protection.macs` 100% 保持完整。
   - 相比之下，`account_values.browser` **受** `protection.macs.account_values` 保护，因此 `account_values` 必须保持不触碰。（本地 `account_values.browser.theme` 仅包含 `{"color_scheme": 0}`。）
2. **保持 `sync.themes = true` 而仅离线重置为默认 Chrome 主题会失败（实验 2）**：
   - 在保留 `sync.themes = true` 的情况下离线移除 `user_color2` / `browser.theme.saved_local_theme` 并将 `extensions.theme.id` 设为 `""`，Chrome Sync 在启动几秒内就会把 `Preferences` 覆写回云端颜色，并恢复 `browser.theme.saved_local_theme = "CAAQAEgB"`。
3. **关闭 `sync.themes` 但不移除 `browser.theme.saved_local_theme` 同样会失败（实验 1a / 1b1）**：
   - 设置 `sync.keep_everything_synced = false`、`sync.themes = false` 与 `sync.data_type_status_for_sync_to_signin.themes = false` 但保留 `browser.theme.saved_local_theme = "CAAQAEgB"` 时，Chromium 的 `ThemeSyncableService::StopSyncing()` 会在启动时恢复保存的本地默认主题，清除 `user_color2` 并将 `extensions.theme.id` 设为 `""`。
4. **同时关闭 `sync.themes` 并移除 `browser.theme.saved_local_theme` 在跨重启与连续换色中均成功（实验 1b2 / 1c）**：
   - 设置 `sync.keep_everything_synced = false`、`sync.themes = false`、`sync.data_type_status_for_sync_to_signin.themes = false` 并删除 `browser.theme.saved_local_theme`，同时写入 `user_color2 = -14498466`，绿色在完整的 Chrome 启动/关闭后稳定持久，保留了 `bookmarks`/`passwords`/`extensions` 等均为 `true`，`Secure Preferences` MAC 完好无损，并且后续离线改色为天蓝（`#0EA5E9`，`-15817239`）同样稳定生效而不被云端覆盖。

## 决策

1. **在 `Apply`（`chrome` Target）中执行条件式自动 `Chrome theme sync isolation`**：
   - 作为 Chrome 受管覆盖清理的一部分，无条件删除 `browser.theme.saved_local_theme`。
   - 仅当活动 Profile 的 `Preferences` 表明存在活动/已配置的同步（`sync.has_setup_completed == true`、`sync.keep_everything_synced == true`、`sync.themes == true` 或 `sync.data_type_status_for_sync_to_signin.themes == true`）时：
     - 若 `sync.keep_everything_synced` 尚不为 `false`，将其设为 `false` 并将 Chrome 标准可同步数据类型（`apps`、`autofill`、`bookmarks`、`extensions`、`passwords`、`payments`、`preferences`、`reading_list`、`saved_tab_groups`、`tabs`、`typed_urls`）中缺失的每个键展开设为 `true`，同时保留用户此前已设为 `false` 的任何标准类型。（注：Chrome 158 实机测试覆盖了 `keep_everything_synced = false`；`keep_everything_synced = true` 的展开分支依据 Chromium `SyncPrefs` 源码行为推导，尚未在 `keep_everything_synced = true` 的 Chrome 账号上实测。）
     - 将 `sync.themes` 设为 `false`，且若存在 `sync.data_type_status_for_sync_to_signin.themes` 也将其设为 `false`。
   - 对不存在任何活动同步指示器的纯本地非同步 Profile，**不**创建 `sync` 节。
   - 继续将 `Secure Preferences`、`Sync Data/LevelDB` 与 `account_values` 严格列为禁区。
2. **严格执行 `Verify` 与如实报告 `sync_caveat`**：
   - `Verify` 要求 `browser.theme.saved_local_theme` 不存在，并对具有同步状态的 Profile（`_is_sync_tracked_for_verify`）严格要求 `sync.keep_everything_synced == false`、`sync.themes == false` 以及（存在时）`sync.data_type_status_for_sync_to_signin.themes == false`。在 Chrome 中重新开启主题同步会导致 `Verify` 报告 `failed`。
   - 一旦主题同步已隔离且 `account_values.browser.theme` / `account_values.extensions.theme` 不含显式主题/颜色覆盖（忽略无害的 `{"color_scheme": 0}`），即清除 `sync_caveat = false`；仅当存在配置漂移或残留非受管 `account_values` 主题覆盖时才上报 `sync_caveat = true`。
3. **字段级 Snapshot / Rollback 与旧快照兼容**：
   - `Snapshot` 记录 `browser.theme.saved_local_theme`、`sync.keep_everything_synced`、`sync.themes`、`sync.data_type_status_for_sync_to_signin.themes` 及全部 11 个标准可同步数据类型键的精确存在性与值（以及 `sync` 和 `sync.data_type_status_for_sync_to_signin` 容器的存在标记）。
   - `Rollback` 按字段级恢复每个已快照的键（包括恢复 `keep_everything_synced = true`、移除新展开的同步类型键，同时保留 Apply 后的其他改动）；回滚仅记录 8 个核心键的旧版 `v10`/`v11` 快照时则跳过新增的同步/覆盖键。
4. **升级 Field inventory 与 `APPEARANCE_POLICY` 版本（`2026-11-25.v12` / `2026-11-25.v6`）**：
   - 在 `FIELD_INVENTORY["chrome"]` 中新增 `browser.theme.saved_local_theme`（`remove-override`、`display_property`）以及三个同步隔离字段（`sync.keep_everything_synced`、`sync.themes`、`sync.data_type_status_for_sync_to_signin.themes`，`display_property`），并将 `_INVENTORY_VERSION` 升至 `2026-11-25.v6`。
   - 将 `APPEARANCE_POLICY["revision"]` 升至 `2026-11-25.v12`，对应 `chrome = "native_preferences_system_following_tonal_spot_clean_ntp_sync_isolated"`。

## 影响

- 已登录的 Chrome 用户运行 `sync` 时会自动隔离主题同步，无需到“自定义 Chrome”手动干预，同时保持书签、密码、扩展、标签页及其他同步数据正常开启。
- 重新打开 Chrome 的“主题”同步开关会被确定性地识别为校验漂移，而非在下次启动时静默失效。
- 在 One-Tone 应用期间，Chrome 主题不再同步到用户的其他设备；执行 `Rollback` 可干净恢复原有同步配置。
- `v11` 及更早的旧 Plan 会在 `load_plan()` 时被拒绝，需经 Preview 刷新；既有事务回滚继续独立运行。

## 否决方案

- **保持 `sync.themes = true` 仅离线重置为默认 Chrome 主题**：已被实验 2 实证推翻；Chrome Sync 会立即还原云端主题。
- **仅设 `sync.themes = false` 而不删除 `browser.theme.saved_local_theme`**：已被实验 1a/1b1 实证推翻；`StopSyncing()` 会还原保存的本地默认主题。
- **设置企业注册表策略 `SyncTypesListDisabled` 或 `BrowserThemeColor`**：否决，因为企业策略会触发 Chrome 的“由贵组织管理”横幅并锁定用户控件。
- **修改 `Secure Preferences`、`account_values` 或 `Sync Data/LevelDB`**：否决，因为 `account_values` 与 `Secure Preferences` 受 HMAC 保护，且直接篡改二进制 LevelDB 过于脆弱。
