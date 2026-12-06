# zen-one-tone-windows

[English](README.en.md)

选一个主色，自动统一 Windows 桌面、壁纸和常用软件的配色主题。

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

本 Skill 需**显式调用**，使用前请在客户端中主动选中：

- **Codex**：输入 `$` 并选择 `zen-one-tone-windows`
- **Claude Code**：输入 `/zen-one-tone-windows`（独立安装）或 `/zen-one-tone-windows:zen-one-tone-windows`（插件安装）
- **Antigravity / Grok Build / Copilot CLI**：输入 `/zen-one-tone-windows` 或从斜杠菜单中选择

直接告诉 Agent 你想要的主色（或需要调整的应用范围）：

```text
使用 $zen-one-tone-windows，把我的电脑主题统一为绿色 #22C55E。
```

### 工作流与安全回滚

- **一键同步**：自动生成配色预览、备份原设置并应用主题，完成后校验结果。
- **分步操作**：也可以先让 Agent 预览配色效果，确认后再应用。
- **随时回滚**：每次修改前都会自动备份，单个软件失败会自动恢复；随时可让 Agent 回滚到上一次或指定的历史外观。

## 使用须知

- 先保存工作。应用或回滚主题时，可能关闭 Chrome、MATLAB、GitHub Copilot 桌面端和 DeepSeek Harness 等应用，工具不会替你重开。
- Windows 可能关闭透明效果以应用主题。字体和无关个人设置会保留，不支持的设置不会修改。
- [支持的应用与限制](docs/supported-apps.md)列出了全部支持目标、部分支持项和会关闭窗口的应用。
- 卸载插件前，如希望恢复原有桌面外观，请先让 Agent 运行 `rollback --latest`。

[开发与测试](docs/README.md) · [更新日志](CHANGELOG.md) · [MIT 许可证](LICENSE)
