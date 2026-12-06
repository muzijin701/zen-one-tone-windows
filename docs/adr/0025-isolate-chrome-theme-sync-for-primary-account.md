# ADR 0025 · 按 Chrome 主账号隔离主题同步

[English](0025-isolate-chrome-theme-sync-for-primary-account.en.md)

## 状态

2026-12-04 确认设计。代码和配置回归验证已完成。Chrome 158 的未登录隔离资料已通过重启验证，已登录账号的重启验收待完成。本决策修订 [ADR 0024](0024-bind-theme-compatibility-to-plan.md) 中 Chrome 的同步判定，保留 [ADR 0020](0020-chrome-theme-sync-isolation.md) 对旧版全量同步的规则。

## 背景

Chrome 158 启动后把 One-Tone 写入的豆沙绿恢复成账号中的旧色。本机的账号设置页面显示「主题」开启，账号条目没有显式关闭值。旧字段 `sync.data_type_status_for_sync_to_signin.themes = false` 记录的是迁移前全量同步功能及其数据类型的状态。v0.1.3 用它判断新版账号的主题同步状态，导致写入后校验通过，但重启后颜色被覆盖。 [Chromium 迁移记录](https://github.com/chromium/chromium/blob/158.0.8127.108/components/sync/service/sync_feature_status_for_migrations_recorder.cc#L103-L112) · [账号同步设置的读取逻辑](https://github.com/chromium/chromium/blob/158.0.8127.108/components/sync/service/sync_prefs.cc#L272-L303)

## 决策

- Preview 在当前 Chrome 个人资料里识别 Chrome 浏览器的主登录账号。用受保护的主账号首选项与账号记录唯一匹配。Plan 绑定个人资料、同步模式和满足校验所需的账号关联。结果和日志避免显示原始账号标识。
- 未登录时直接应用本地主题，无需创建同步配置。新版账号同步只处理主账号的「主题」开关，在 `Preferences["sync"]["selected_types_per_account"][account_key]` 中将字面键 `"sync.themes"` 设为 `false`。缺少显式值时仍写入 `false`，避免依赖 Chrome 默认值。保留其他数据类型和其他账号的设置。仅在实际使用旧版全量同步时沿用其隔离规则。 [账号字典读写](https://github.com/chromium/chromium/blob/158.0.8127.108/components/sync/base/account_pref_utils.cc#L38-L59) · [主题首选项](https://github.com/chromium/chromium/blob/158.0.8127.108/components/sync/base/pref_names.h#L45-L91)
- 账号已登录但身份记录缺失或冲突时，Chrome 报 `skipped`。Preview 后主账号变化时，Apply 保留当前设置并要求重新 Preview。Verify 只读，核对同一账号、受管主题字段及对应的主题开关。受保护配置只作为身份识别依据，主题写入使用普通 `Preferences`。
- Snapshot 记录原账号和「主题」开关的原始状态。Rollback 在主账号仍匹配时恢复原值。原先没有显式值时，删除本事务补写的键。主账号已切换时，停止 Chrome 的 Rollback 并报告账号不匹配。

## 验收

以 Chrome 158 的实际配置为基线，确认关闭「主题」后原有书签、密码和扩展程序同步状态保持一致，并在重新打开 Chrome 后确认豆沙绿仍生效。覆盖未登录、旧版同步、已显式关闭、主账号无法确认、账号切换及 Rollback 恢复缺失值。日常 `sync` 维持由用户重新打开 Chrome。
