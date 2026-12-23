# ADR 0030 · Bind writes and recovery to the selected scope

[简体中文](0030-transaction-scope-and-display-binding.md)

## Status

Accepted for Appearance policy `2026-12-23.v25`.

## Context

Between Preview and Apply, a monitor can be replaced. After Apply, users can edit fields in the same file or database row. A missing scope manifest could make a font-only Transaction restore an unrelated theme.

## Decision

- Resolve display selectors against the frozen Preview inventory and require the live selection to have the same IDs and valid scales. Reject ambiguous names. Keep scaling-only requests available under high contrast.
- Mark new Snapshots that require a field manifest in the Transaction. Persist the manifest and its SHA-256 checksum before writing. Fail Rollback on missing or inconsistent records. Retain historical Snapshot readers.
- Restore only the requested Terminal font keys for font-only Plans. Preserve subsequent Copilot state and distinguish missing Chrome containers from explicit `null`.
- Upgrade a Harness bundle through the host plugin manager only when the pinned archive and installed files match a known `0.1.0` build. Freeze its digest and retain the archive for compensation and Rollback.

## Consequences

Recreate Plans through Preview after updating. Historical Transactions remain independent of Plan loading. Keep all files in the Transaction directory together.
