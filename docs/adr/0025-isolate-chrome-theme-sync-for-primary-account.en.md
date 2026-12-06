# ADR 0025: Isolate Chrome theme sync for the primary account

[简体中文](0025-isolate-chrome-theme-sync-for-primary-account.md)

## Status

Design confirmed on 2026-12-04. Code and configuration regression checks are complete. An isolated signed-out Chrome 158 profile passed restart verification; restart acceptance on a signed-in account remains pending. This decision revises the Chrome sync detection rule in [ADR 0024](0024-bind-theme-compatibility-to-plan.en.md) while retaining the legacy full-sync rules from [ADR 0020](0020-chrome-theme-sync-isolation.en.md).

## Context

On startup, Chrome 158 reverted the sage green written by One-Tone back to the account's older color. The local account settings page showed "Themes" enabled, with no explicit false value in the account entry. The legacy field `sync.data_type_status_for_sync_to_signin.themes = false` records the pre-migration status of full sync and its data types. v0.1.3 used it to infer the new account-based theme sync state, so Verify passed after writing while restart overwrote the color. [Chromium migration recorder](https://github.com/chromium/chromium/blob/158.0.8127.108/components/sync/service/sync_feature_status_for_migrations_recorder.cc#L103-L112) · [Account sync preference lookup](https://github.com/chromium/chromium/blob/158.0.8127.108/components/sync/service/sync_prefs.cc#L272-L303)

## Decision

- During Preview, identify the primary signed-in Chrome account in the active profile by uniquely matching protected primary-account preferences with the account record. The Plan binds the profile, sync mode, and account association required for verification. Results and logs avoid displaying raw account identifiers.
- When signed out, apply the local theme directly without creating sync preferences. For account-based sync, manage only the primary account's "Themes" toggle by setting the literal key `"sync.themes"` to `false` inside `Preferences["sync"]["selected_types_per_account"][account_key]`. Write `false` even when no explicit value exists rather than relying on Chrome defaults. Preserve other data types and other accounts' settings. Apply the legacy full-sync isolation rules only when legacy full sync is actually in use. [Account dictionary access](https://github.com/chromium/chromium/blob/158.0.8127.108/components/sync/base/account_pref_utils.cc#L38-L59) · [Theme preference names](https://github.com/chromium/chromium/blob/158.0.8127.108/components/sync/base/pref_names.h#L45-L91)
- If an account is signed in but identity records are missing or conflicting, Chrome reports `skipped`. If the primary account changes after Preview, Apply preserves current settings and requires a fresh Preview. Verify stays read-only and checks the same account, managed theme fields, and corresponding theme toggle. Protected preferences are read only for identity resolution; theme writes go only to normal `Preferences`.
- Snapshot records the original account and the prior state of the "Themes" toggle. Rollback restores the prior value while the primary account still matches, removing the key written by the transaction if no explicit value existed beforehand. If the primary account has changed, stop Chrome Rollback and report the account mismatch.

## Acceptance

Using live Chrome 158 configuration as the baseline, verify that disabling "Themes" preserves existing sync status for bookmarks, passwords, and extensions, and confirm that sage green persists after reopening Chrome. Cover signed-out profiles, legacy sync, already-disabled toggles, unresolvable primary accounts, account switches, and Rollback restoring an absent key. Everyday `sync` keeps leaving Chrome relaunch to the user.
