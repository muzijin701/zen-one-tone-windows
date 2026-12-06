# DeepSeek Harness Windows desktop theme v1

[简体中文](2026-11-29-deepseek-harness-desktop-theme-target.md)

`deepseek-harness` is included in default sync. On 2026-11-29, the user confirmed real-desktop acceptance on official Windows Desktop `0.2.2-rc.5`. V1 covers Light/Dark palettes and solid appearance for conversations, the sidebar, the composer, and common controls. Browser builds, TUI, third-party desktop shells, wallpapers, videos, and opacity sliders remain out of scope for v1. [ADR 0022](../adr/0022-deepseek-harness-theme-bundle.en.md)

## User workflow

1. Preview detects the official desktop installation and desktop profile, lists the managed scope, first-time install actions, and system-following settings, and freezes the instance and expected changes in the Plan. Missing installations, unknown versions, or known theme conflicts report a clear skip reason.
2. After confirmation, when writes are required, Apply attempts to close a running Harness instance, waits up to 3 seconds before forceful termination, and re-verifies exit. It uses Harness's plugin management entry point to install and enable One-Tone's Harness theme bundle automatically, or reuses an already-enabled compatible version. Apply saves the Light/Dark palettes generated from the same Seed Color and configures the desktop profile appearance to follow the system. Changes take effect automatically on the next app launch.
3. Verify performs a read-only check of installation, enabled state, dual-mode palettes, and effective mode configuration, distinguishing Configuration match from live loading. Rollback restores prior appearance preferences and managed palettes, undoing only bundle state changes introduced by that transaction.
4. Default `sync` includes DeepSeek Harness. Each Target is handled according to its own transaction outcome.

## Acceptance

- Use an isolated profile to verify first-time installation, startup auto-loading, repeated sync, read-only Verify, install-failure compensation, and Rollback. Verify that pre-existing plugins and unrelated settings are preserved and known conflicts report clear skip reasons.
- On the official Windows desktop client, inspect Light → Dark → Light transitions, cold startup, and post-rollback rendering. On managed backgrounds verify 7:1 body text, 4.5:1 functional and status text, and 3:1 interactive focus boundaries. Record native title-bar startup colors separately from post-bundle loaded colors. [Testing conventions](../testing.en.md)
