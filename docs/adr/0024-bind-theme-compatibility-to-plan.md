# ADR 0024：将 Chrome 同步隔离与 Copilot 主题 Schema 绑定到 Plan

[English](0024-bind-theme-compatibility-to-plan.en.md)

## 状态

2026-12-04 接受为设计决策。Windows Copilot 桌面端 v1.6.0 及其 v7 主题状态已通过隔离运行时验收。本 ADR 修订 [ADR 0020](0020-chrome-theme-sync-isolation.md) 中的校验规则，并扩展 [ADR 0021](0021-github-copilot-desktop-preset-matched-target.md) 中的兼容性边界。

## 背景

Chrome 158 可能仅持久化 `sync.data_type_status_for_sync_to_signin.themes = false`，而不包含那两个旧版同步首选项。重放该状态时，Apply 并未执行主题同步隔离，而随后 Verify 却因该首选项存在而推断需要隔离，导致校验失败。若一概将旧版字段视为可选，又会在 Apply 写入它们之后放过它们的消失。在 GitHub Copilot 桌面端 1.6.0 上，已有主题行报告 Schema 为 v7，而 One-Tone 此前实现的是 v6。仅凭存储形态不足以提供关于迁移、渲染或预设可用性的充分证据。

## 决策

### Chrome

[ADR 0025](0025-isolate-chrome-theme-sync-for-primary-account.md) 针对使用按账号同步的已登录 Profile 修订了本项决策。

- 在 Preview 阶段依据 ADR 0020 中的活动/已配置同步指示器，将是否需要 Chrome 主题同步隔离冻结进 Plan。Apply 在写入前进行检查：若此时同步状态需要隔离而 Plan 未要求隔离，则拒绝 Apply 并要求重新执行 Preview。
- 当 Plan 要求隔离时，沿用既有 Apply 行为，并使即时 Verify 与独立 Verify 均强制检查预期的已隔离状态。当 Plan 不要求隔离时，接受旧版首选项缺失且仅有已登录主题标志为 `false` 的情况；若之后出现活动同步指示器，Verify 仍会失败。
- 独立于隔离决策清除 `browser.theme.saved_local_theme`。不需要隔离时保留其他同步首选项。仅在检测到具体冲突时才报告非受管的 `account_values` 覆盖。

### GitHub Copilot 桌面端

- 对新的同步操作使用 v7。将 59 个内置预设与 v1.6.0 运行时目录比对，并使用隔离数据验证受管字段、首屏状态以及跨重启与回滚的持久化。既有的 v6 快照仅可回滚到仍报告 v6 的数据库。其他 Schema 版本对新 Plan 报告 `skipped`。
- 将已验证的主题 Schema 版本与预设目录绑定到 Plan，并在回滚快照中记录该 Schema 版本。Apply、Verify 与 Rollback 均检查适用版本。若应用在创建 Plan 或快照之后迁移了数据库，则保留当前数据库并报告版本不匹配。保留无关主题键与业务数据。
- 若主题行不存在，仅在已安装应用版本与待写入 Schema 存在已验证映射时才初始化该行；否则报告 `skipped`。当版本仍匹配时，Rollback 会移除本事务插入的主题行。

## 影响

即使两个 Chrome Profile 当前的同步首选项相同、但所属 Plan 要求不同，Chrome Verify 也能保持稳定的预期。Copilot 对已验证 Schema 维持预设匹配的 `partial` 结果。跨版本回滚需要独立证据，不在本决策范围内。
