# zen-one-tone-windows

[简体中文](README.md)

Unify your Windows desktop, wallpaper, and everyday app themes around a single Seed Color.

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

To avoid unintended changes to your desktop, this Skill is **explicit-invocation only**. Select it explicitly before sending your request:

- **Codex**: Type `$` and select `zen-one-tone-windows`
- **Claude Code**: Use `/zen-one-tone-windows` (standalone Skill) or `/zen-one-tone-windows:zen-one-tone-windows` (plugin)
- **Antigravity / Grok Build / Copilot CLI**: Invoke `/zen-one-tone-windows` or select it from the slash menu

Tell the agent your chosen Seed Color (and any specific target scope if you do not want all targets):

```text
Use $zen-one-tone-windows to unify my computer theme with green #22C55E.
```

### Safe workflow and rollback

- **One-step sync (`sync '#22C55E'`)**: Runs `Preview` (creates a read-only `Plan` without touching your PC), backs up and applies changes (`Apply`), and checks the result (`Verify`).
- **Step-by-step mode**: You can also run `preview`, `apply plan-... --confirm`, and `verify plan-...` separately.
- If an update makes your preview expire, preview your seed color again and apply the new plan.
- **Easy rollback**: Snapshots are saved automatically before each target is modified, and failed targets roll back on their own. You can undo anytime with `rollback --latest` or by specifying a `Transaction ID`.
- **Result statuses**: Each target reports `ok`, `partial` (some fields kept unchanged due to app version limits), `failed`, or `skipped`.

## What to know

- Save your work first. Changing or restoring themes can close apps such as Chrome, MATLAB, GitHub Copilot desktop, and DeepSeek Harness. The tool does not reopen them for you.
- Windows may disable transparency effects to apply the theme. Fonts and unrelated settings are preserved; unsupported settings stay unchanged.
- Check the [supported apps and their limits](plugin/skills/zen-one-tone-windows/references/targets.md), including where results are partial.

[Development and tests](docs/README.md)
