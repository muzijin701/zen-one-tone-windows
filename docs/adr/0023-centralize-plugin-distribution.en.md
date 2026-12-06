# ADR 0023: Distribute One-Tone through a Public Marketplace

[简体中文](0023-centralize-plugin-distribution.md)

## Status

Accepted — 2026-11-30. The [Public Marketplace](https://github.com/muzijin701/agent-plugin-marketplace) is live. The maintainer confirmed Grok Build installation from the Public Marketplace and Codex desktop display acceptance.

## Context

[ADR 0012](0012-single-plugin-package-layout.en.md) defines the installable package boundary at `plugin/`. [ADR 0013](0013-cross-agent-plugin-distribution.en.md) used the source repository's Marketplace entry as the installation channel for multiple hosts. Now One-Tone and the WeChat Channels Notes plugin each maintain a single-entry catalog, forcing users to add sources separately. Trial installation with the repository root as the package also confirmed that Codex CLI copies development docs and tests into its cache.

## Decision

Register One-Tone in the separate `agent-plugin-marketplace` Public Marketplace. The Marketplace accepts external PRs subject to maintainer review. The One-Tone entry uses `git-subdir` pointing to `plugin/` in this repository and pins to a verified public Release commit, keeping the ADR 0012 package boundary. This ADR updates ADR 0013's decision to treat the source-repository Marketplace as the primary entry point; Standalone Skill installation and direct Antigravity installation continue using the same package.

Bundle Light and Dark PNGs of the personal Dragon Li cat brand mark inside the package and reference them via host-supported manifest fields. The plugin README may also display the logo inside the package.

## Consequences

The Marketplace name becomes part of the installation ID. The Compatibility Marketplace entry is retired as part of this migration. Existing users install `zen-one-tone-windows@agent-plugin-marketplace` and verify the Skill before disabling the old installation. Cross-repository sources and pinned commits are checked in the Marketplace repository, while the source repository checks the package, standalone Skill, and runtime.

[Codex packaging guide](https://developers.openai.com/plugins/build/plugins#marketplace-metadata) · [Claude Code marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference#git-subdir-plugin-source)

## Distribution notes — 2026-12-03

The Public Marketplace is the unified alternative entry point for host-native plugins; the project still recommends Standalone Skill installation first so hosts that do not use a Marketplace are covered. Tests and development docs stay outside `plugin/`. Bump versions only when the delivered plugin package changes: synchronize both plugin manifests and the Skill runtime version, run checks, tag the release, and then update the Marketplace pinned commit. Changes strictly to docs or tests outside the plugin package do not require a new release; GitHub Releases can be created as needed.

Users typically open the project README first, so both the Chinese and English READMEs provide the native plugin installation commands directly without requiring a jump to the Marketplace repository. The Marketplace README continues to provide generic commands, and both places must stay aligned. The [pinned-release decision](https://github.com/muzijin701/agent-plugin-marketplace/blob/main/docs/adr/0001-pin-tagged-plugin-releases.md) is maintained in the Marketplace repository.
