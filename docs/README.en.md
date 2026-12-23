# Documentation

[简体中文](README.md)

The repository separates active reference documentation from historical records:

~~~text
docs/
├─ agents/                  # Agent workflow guides
├─ specs/                   # Requirements and acceptance specs
├─ adr/                     # Durable architecture decision records
├─ supported-apps.en.md     # Supported apps and limits (Chinese: supported-apps.md)
├─ architecture.en.md       # Architecture and distribution seams (Chinese: architecture.md)
└─ testing.en.md            # Verification contract and desktop acceptance (Chinese: testing.md)
~~~

Domain terminology lives in the root [glossary](../GLOSSARY.en.md), and release history lives in the [changelog](../CHANGELOG.en.md). Historical design notes are not active entry points; current behavior, distribution boundaries, supported targets, and verification contracts are defined by [supported apps](supported-apps.en.md), [architecture](architecture.en.md), the Skill package, the relevant specs, and [testing](testing.en.md).

## Key references

- **Supported targets and limits**: [Supported apps and limits](supported-apps.en.md) lists all 11 default targets across color, typography, non-admin scaling, and write-time managed shutdown; see the [typography and display scaling spec](specs/2026-12-23-typography-and-display-scaling.en.md) and [ADR 0028](adr/0028-decoupled-typography-and-non-admin-scaling.en.md).
- **Distribution and architecture**: See [architecture](architecture.en.md) for package layout and runtime seams, and [ADR 0023](adr/0023-centralize-plugin-distribution.en.md) for public Marketplace ownership and migration.
- **Field coverage and terminal readability**: [Field evidence](theme-field-coverage-evidence.en.md) records public field baselines, automated coverage, and unverified visual surfaces; terminal functional text requirements and measurements live in the [terminal spec](specs/2026-10-05-terminal-readability.en.md), [testing guide](testing.en.md), and [terminal readability evidence](terminal-readability-evidence.en.md).
- **Desktop target docs**:
  - MATLAB: [MATLAB spec](specs/2026-11-22-matlab-desktop-theme-target.en.md), [MATLAB support evidence](matlab-theme-support-evidence.en.md), and [ADR 0016](adr/0016-matlab-desktop-mlsettings-target.en.md).
  - GitHub Copilot desktop: [GitHub Copilot spec](specs/2026-11-29-github-copilot-desktop-theme-target.en.md) and [ADR 0021](adr/0021-github-copilot-desktop-preset-matched-target.en.md).
  - DeepSeek Harness: [DeepSeek Harness spec](specs/2026-11-29-deepseek-harness-desktop-theme-target.en.md) and [ADR 0022](adr/0022-deepseek-harness-theme-bundle.en.md).

## Local development

Run tests or inspect the Skill CLI from the repository root:

```powershell
uv run --locked --isolated pytest
uv run --project plugin/skills/zen-one-tone-windows one-tone --help
```

To debug the bundled launcher directly, run inside `plugin/skills/zen-one-tone-windows`:

~~~powershell
python .\scripts\run_one_tone.py preview --seed-color '#22C55E'
~~~

See [testing](testing.en.md) for the boundary between automated tests and real desktop acceptance. Save your work before running a live Apply.
