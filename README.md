# zen-one-tone-windows

[English](README.en.md)

用一个主色（Seed Color）统一你的 Windows 桌面、壁纸和常用软件外观。

- **支持系统**：Windows 10 22H2+（build `>= 19045`）和 Windows 11 22H2+（build `>= 22621`）；Cursor 暂不在主题支持列表中。

## 安装与更新

同一宿主只选一种安装方式。

### 方式一：用 `skills` CLI 独立安装（推荐）

有 Node.js 和 npm 后，运行以下命令并按提示选择你的 Agent：

```powershell
npm install -g skills
skills add https://github.com/muzijin701/zen-one-tone-windows.git -g
```

更新运行 `skills update zen-one-tone-windows -g`。使用 cc-switch 时，在 Skills 页面添加同一仓库地址即可。

### 方式二：安装原生插件

先添加[公共插件市场](https://github.com/muzijin701/agent-plugin-marketplace)，再用当前宿主的命令安装：

| 客户端 | 添加市场 | 安装插件 |
| --- | --- | --- |
| Codex CLI | `codex plugin marketplace add muzijin701/agent-plugin-marketplace` | `codex plugin add zen-one-tone-windows@agent-plugin-marketplace` |
| Claude Code | `claude plugin marketplace add muzijin701/agent-plugin-marketplace` | `claude plugin install zen-one-tone-windows@agent-plugin-marketplace` |
| GitHub Copilot CLI | `copilot plugin marketplace add muzijin701/agent-plugin-marketplace` | `copilot plugin install zen-one-tone-windows@agent-plugin-marketplace` |
| Grok Build | `grok plugin marketplace add muzijin701/agent-plugin-marketplace` | `grok plugin install zen-one-tone-windows` |

Codex 桌面端也可从插件目录添加市场。Antigravity 可运行 `agy plugin install https://github.com/muzijin701/zen-one-tone-windows` 直接安装。

安装或更新后请开启新会话。从旧市场 `zen-computer-marketplace` 迁移时，先确认新安装可用，再停用旧安装。

## 使用方法

为避免误改系统外观，该 Skill 设为**仅显式调用**。使用前请在客户端中主动选中它：

- **Codex**：输入 `$` 并选择 `zen-one-tone-windows`
- **Claude Code**：输入 `/zen-one-tone-windows`（独立安装）或 `/zen-one-tone-windows:zen-one-tone-windows`（插件安装）
- **Antigravity / Grok Build / Copilot CLI**：输入 `/zen-one-tone-windows` 或从斜杠菜单中选择

直接告诉 Agent 你想要的主色（或需要调整的应用范围）：

```text
使用 $zen-one-tone-windows，把我的电脑主题统一为绿色 #22C55E。
```

### 工作流与安全回滚

- **一键同步（`sync '#22C55E'`）**：依次完成 `Preview`（生成 `Plan` 预览，不修改电脑）、自动备份并应用（`Apply`）、只读检查（`Verify`）。
- **分步操作**：也可以让 Agent 分步运行 `preview`、`apply plan-... --confirm` 和 `verify plan-...`。
- 如果更新后提示预览已过期，重新预览主色，再应用新的方案。
- **随时回滚**：每次应用前都会自动保存快照，单个目标失败时自动回滚，不影响其他已完成目标；之后可随时运行 `rollback --latest` 恢复最近一次改动，或按明确的 `Transaction ID` 回滚历史操作。
- **状态说明**：结果会清晰标明 `ok`（完成）、`partial`（部分字段受版本限制保留原样）、`failed`（失败并已回滚）或 `skipped`（跳过）。

## 使用须知

- 先保存工作。应用或回滚主题时，可能关闭 Chrome、MATLAB、GitHub Copilot 桌面端和 DeepSeek Harness 等应用，工具不会替你重开。
- Windows 可能关闭透明效果以应用主题。字体和无关个人设置会保留，不支持的设置不会修改。
- [目标矩阵](plugin/skills/zen-one-tone-windows/references/targets.md)列出了支持的应用和限制，包括哪些只能部分应用。

[开发与测试](docs/README.md)
