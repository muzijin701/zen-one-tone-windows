# ADR 0022 · DeepSeek Harness 桌面主题使用独立主题组件

[English](0022-deepseek-harness-theme-bundle.en.md)

## Status

Accepted · 2026-11-29。用户确认官方 Windows Desktop `0.2.2-rc.5` 通过真实桌面验收，现已纳入默认同步。

## Context

首版拟为官方 Windows 版 DeepSeek Harness 的会话、侧栏、输入区和常用控件提供同一 Seed Color 派生的浅深配色，并按实心外观验收。基线 `0.2.2-rc.5` 的内建外观配置仅接受浅色、深色、跟随系统和字体设置。用户可以通过 `dsh-any-background` 的配置改变插件自己的 HSL 主题色，但实际字段色值由该插件生成。One-Tone 需要能交付每个受管字段的两套色值，并读取和还原自己写入的状态。 [Harness 内建主题配置](https://github.com/deepseek-ai/deepseek-harness/blob/9c2670d3bce5275e0d1610272958121af87787bb/packages/client/ui-theme/src/index.ts#L19-L46) · [参考插件色板生成](https://github.com/Tkingxiao/dsh-any-background/blob/b25114a4239a65fea580cadae85ebe1d97a41ef5/src/client/index.tsx#L56-L100)

## Decision

采用 One-Tone 的 Harness theme bundle，通过 `ctx.theme.overrideTokens` 向宿主提供已验证字段的浅深两套色值。首次安装和启用列入 Preview。用户确认 Plan 后，Apply 通过 Harness 官方插件管理入口安装并启用该组件。后续启动由桌面 profile 自动挂载。Apply 和 Rollback 需要写入时使用与 MATLAB 和 GitHub Copilot 一致的受管关闭流程，先尝试正常关闭，3 秒仍在运行则强制结束。写入前复核进程已退出，由用户重新打开应用。 [ADR 0019](0019-managed-process-shutdown-and-reliability.md) · [官方主题覆盖接口](https://github.com/deepseek-ai/deepseek-harness/blob/9c2670d3bce5275e0d1610272958121af87787bb/packages/client/ui-theme/src/client/index.ts#L371-L432) · [桌面 profile 的插件管理和启动](https://github.com/deepseek-ai/deepseek-harness/blob/9c2670d3bce5275e0d1610272958121af87787bb/apps/desktop/README.md#L142-L176)

Adapter 管理组件读取的主题数据，并在桌面 profile 内将外观设为 `system`。桌面 profile 的设置受更高优先级的配置覆盖时保留上层配置并报告实际限制。Snapshot 记录主题数据、桌面外观偏好与本事务将改变的组件状态。Rollback 只恢复该事务的变更，保留原有组件及其状态和无关配置。Verify 保持只读。 [官方设置服务](https://github.com/deepseek-ai/deepseek-harness/blob/9c2670d3bce5275e0d1610272958121af87787bb/packages/settings/settings/README.md#L10-L12) · [配置层优先级](https://github.com/deepseek-ai/deepseek-harness/blob/9c2670d3bce5275e0d1610272958121af87787bb/.agents/notes/implemented/architecture/2026-09-19-profile-owned-live-configuration.md#L13-L17) · [ADR 0010](0010-evidence-backed-appearance-policy.md)

## Consequences

安装路径依赖官方插件管理器及其对包依赖和启用记录的管理。涉及首次安装的回滚必须验证恢复结果。发现已启用且已知会覆盖受管字段的主题插件时，跳过该 Target 并说明冲突，保留第三方插件状态。 [官方插件管理](https://github.com/deepseek-ai/deepseek-harness/blob/9c2670d3bce5275e0d1610272958121af87787bb/packages/boot/plugin-manager/README.md#L31-L44) · [首版开发说明](../specs/2026-11-29-deepseek-harness-desktop-theme-target.md)
