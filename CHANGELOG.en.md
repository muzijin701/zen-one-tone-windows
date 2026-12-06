# Changelog

[简体中文](CHANGELOG.md)

## v0.2.1 (2026-12-06)

### Documentation

- Added the MIT License and bilingual changelogs, paired core and historical documentation in both languages, and consolidated domain terms in `GLOSSARY.en.md`.
- Updated navigation for supported apps and the warning about closing apps (including DeepSeek Harness) before writes. Streamlined the agent collaboration guide.

### Development and distribution

- Completed the bilingual plugin metadata and array-style prompt suggestions, removed personal email metadata, and corrected the root development project name.
- Added documentation link and version checks, Windows CI, and a tag-triggered workflow that builds release notes from both changelogs.

## v0.2.0 (2026-12-05)

### Breaking changes

- The new palette policy retires older Plans and transaction snapshots. Use the previous version to restore an earlier theme before upgrading. After upgrading, run Preview again and apply the new Plan.

### Improvements

- Palette generation is continuous across all sRGB seeds, improving near-neutral stability, body and semantic text contrast, and inline diff readability in editors.
- GitHub Copilot desktop matches presets against both palettes. It keeps the current theme if the closest preset exceeds the tolerance until the user accepts the approximation.
- Added a supported-apps guide covering each Target's capabilities and limits.

## v0.1.3 (2026-12-04)

- Isolated theme sync for Chrome's primary account, preserving other sync settings and restoring the original theme switch on rollback.
- Antigravity Verify accepts the active light or dark Hub background after startup.

## v0.1.2 (2026-11-30)

- Added public Marketplace distribution alongside the Skills CLI and direct Antigravity installation.

## v0.1.1 (2026-11-30)

- First tagged release. Default sync covers Windows, Terminal, editors, ChatGPT, Antigravity, MATLAB, Chrome, GitHub Copilot desktop, and DeepSeek Harness.
- Added managed shutdown before writes and transactional rollback for Chrome, MATLAB, GitHub Copilot desktop, and DeepSeek Harness.

## v0.1.0 (2026-11-18)

- First version recorded in the `zen-one-tone-windows` plugin manifest, without a tag. The Plugin and standalone Skill share a runtime with Preview, Apply, Verify, and Rollback.
