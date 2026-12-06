# ADR 0026: Verify Antigravity Hub background cache

[简体中文](0026-verify-antigravity-hub-background-cache.md)

## Context

Antigravity desktop app 2.38.0 reads `hubSurfaceBackgroundColor` from `app_storage.json` at startup. After the page loads, it writes the actual CSS `--background` back to that field. In Light mode, the app was observed updating the startup fallback `#4C554E` to the Plan's Light surface `#D7E8DB`, tripping the fixed-value verification from [ADR 0017](0017-mode-independent-single-value-surfaces.en.md). Reproduction with a temporary configuration showed that if the write-back happens before Apply's verification step, it also triggers compensating rollback.

## Decision

Apply continues writing the Seed Color–derived startup fallback color. Verify requires the system-following setting and both Mode theme seeds to match the Plan, while the Hub background cache accepts the startup fallback color, the Plan's Light surface, or the Plan's Dark surface. Because the cache may briefly retain the previous Mode after a switch, all three values are valid; any other color is treated as configuration drift.

## Consequences

Existing Plans can be re-verified directly with the updated runtime. Snapshot and Rollback continue restoring the original cache value at field level. Live Dark-mode write-back and rendering acceptance are tracked separately.

## Status

Accepted — 2026-12-04.
