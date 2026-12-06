# Tests

[简体中文](README.md)

Distribution checks, documentation consistency checks, and runtime tests all run from the root project.

~~~text
tests/
├─ test_docs_layout.py                   # Bilingual cross-links, relative links, versions, and release notes extraction
├─ test_plugin.py                        # Shared Plugin package and host manifests
├─ test_skill.py                         # Standalone Skill package and launcher entry point
└─ runtime/                              # Runtime behavior and fixtures
~~~

Default tests use temporary directories and fake backends without touching the real desktop or installed apps. Live desktop tests must be marked separately with their risks documented.

`runtime/fixtures` stores pinned independent source inventories: public editor IDs, documentation hash, alpha constraints, and two Workbench registration sets. Full field diffs, composited background/status text, solid policies, font and unknown preference preservation, version discovery, API failures, read-only drift, and stale Plan rejection are verified across the Plan → Adapter artifact → Transaction seam. They do not replace visual acceptance; see [field evidence](../docs/theme-field-coverage-evidence.en.md) for sources and unverified items.

Terminal regressions verify generated schemes from Plan through Adapter, native correction version gating, defaults/Profile/unfocused overrides, read-only Verify, PSReadLine write-failure compensation, and explicit transaction rollback. The diagnostic script tests representative ANSI output without writing files. Fixtures, config readbacks, and captured SSH output do not substitute for final rendering acceptance; see [testing](../docs/testing.en.md) and the [evidence record](../docs/terminal-readability-evidence.en.md).
