# zen-one-tone-windows

[简体中文](README.md)

Pick one accent color to unify your Windows desktop, wallpaper, and everyday app themes.

- **Supported OS**: Windows 10 22H2+ (build `>= 19045`) and Windows 11 22H2+ (build `>= 22621`). Cursor is not supported as a theme target.

## Install and update

Pick one installation method per host.

### Option 1: Standalone Skill via `skills` CLI (recommended)

With Node.js and npm available, run the following and select your Agent:

```powershell
npm install -g skills
skills add https://github.com/muzijin701/zen-one-tone-windows.git -g
```

To update, run `skills update zen-one-tone-windows -g`. If you use cc-switch, add the same URL on its Skills page.

### Option 2: Install as a native plugin

First add the [public marketplace](https://github.com/muzijin701/agent-plugin-marketplace), then install the plugin using your host's commands:

| Client | Add the marketplace | Install a plugin |
| --- | --- | --- |
| Codex CLI | `codex plugin marketplace add muzijin701/agent-plugin-marketplace` | `codex plugin add zen-one-tone-windows@agent-plugin-marketplace` |
| Claude Code | `claude plugin marketplace add muzijin701/agent-plugin-marketplace` | `claude plugin install zen-one-tone-windows@agent-plugin-marketplace` |
| GitHub Copilot CLI | `copilot plugin marketplace add muzijin701/agent-plugin-marketplace` | `copilot plugin install zen-one-tone-windows@agent-plugin-marketplace` |
| Grok Build | `grok plugin marketplace add muzijin701/agent-plugin-marketplace` | `grok plugin install zen-one-tone-windows` |

In Codex desktop, you can also add the marketplace from the Plugins Directory. In Antigravity, install directly with `agy plugin install https://github.com/muzijin701/zen-one-tone-windows`.

After installing or updating, open a new session. When migrating from the old market `zen-computer-marketplace`, verify the new installation before disabling the old one.

## How to use

This Skill requires **explicit invocation**. Select it before sending your request:

- **Codex**: Type `$` and select `zen-one-tone-windows`
- **Claude Code**: Use `/zen-one-tone-windows` (standalone Skill) or `/zen-one-tone-windows:zen-one-tone-windows` (plugin)
- **Antigravity / Grok Build / Copilot CLI**: Invoke `/zen-one-tone-windows` or select it from the slash menu

Tell the agent your chosen Seed Color (and any specific target scope if you do not want all targets):

```text
Use $zen-one-tone-windows to unify my computer theme with green #22C55E.
```

### Safe workflow and rollback

- **One-step sync**: Generates a preview, backs up existing settings, applies the theme, and verifies the result.
- **Step-by-step**: You can also ask the agent to preview the palette first and apply it only after you confirm.
- **Easy rollback**: Every target is backed up automatically before changes, and any failed target is restored on its own. You can ask the agent to roll back to your previous look anytime.

## What to know

- Save your work first. Changing or restoring themes can close apps such as Chrome, MATLAB, GitHub Copilot desktop, and DeepSeek Harness. The tool does not reopen them for you.
- Windows may disable transparency effects to apply the theme. Fonts and unrelated settings are preserved; unsupported settings stay unchanged.
- Check [supported apps and limits](docs/supported-apps.en.md) for the full target list, partial-support notes, and apps that close before writing.
- Before uninstalling, run `rollback --latest` via your agent if you want to restore your previous desktop appearance.

[Development and tests](docs/README.en.md) · [Changelog](CHANGELOG.en.md) · [MIT License](LICENSE)
