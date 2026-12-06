# Complete public theme field coverage, solid appearance, and slimming across six Targets

[简体中文](2026-10-05-official-theme-coverage-and-slimming.md)

## Problem Statement

One-Tone users want to unify Windows, Windows Terminal, VS Code, TRAE, ChatGPT App, and Chrome from one explicit seed color, yet gaps remain between the plugin's support claims, generated fields, and official capabilities:

- The CLI has no default Seed Color; the existing green is only an example, which can easily be mistaken for a runtime default.
- Some public color fields are missing, while some generated fields are unsupported by target parsers yet may still be reported as `supported` by the Field inventory.
- Generating Light/Dark artifacts does not guarantee that window themes actually follow the system; fixed Profile overrides and a third fixed theme can block switching.
- Fonts, window translucency, and theme colors are mixed together in scope; users want solid windows without modifying fonts.
- Verify sometimes checks only `frame` or only pre-existing semantic keys, failing to prove that the complete theme matches the Plan.
- Duplicate field inventories and duplicate expected-value tables raise maintenance cost and invite drift when fields are updated.

Users need complete generation and verification of public stable colors, accurate field-level capability boundaries, preservation of existing fonts, and previewable, verifiable, rollback-safe solid appearance and system-mode following.

## Solution

Unify documentation examples on the user-chosen green `#22C55E`; Seed Color remains a required explicit input with no default. Derive an Appearance-safe Palette and Light/Dark Modes from that single Seed while preserving existing readability and adjacent-region separation.

Audit all public, stable, writable, and applicable theme colors across the six Targets and complete both generation and Verify. Record fonts and other appearance fields in the inventory with explicit policies (`managed`, `preserved`, or `unsupported`). Keep font values untouched and add no font-editing entry point.

Apply for newly confirmed Plans enforces a Solid appearance policy: disable Windows transparency effects, disable Terminal Acrylic/Mica, set managed opacity to solid and clear managed background image overrides, and set ChatGPT App appearance to `system`. Never switch Windows system mode, automatic colorization, high contrast, or unrelated settings. Chrome continues to let the user manually choose and load Light/Dark themes.

Completeness and capabilities are grounded in pinned official evidence and actual installed target versions. ChatGPT App's verified runtime schema, TRAE-specific fields, and public stable schemas are reported separately without guessing private settings. Slimming removes only duplicated, invalid, and unused code/data while preserving transaction safety.

## User Stories

1. As a One-Tone user, I want documentation examples to use `#22C55E`, so that the example green matches my chosen seed color.
2. As a One-Tone user, I want Seed Color to remain a required explicit input, so that the tool never picks a color silently.
3. As a One-Tone user, I want custom Seed Colors to remain supported, so that the example color does not become a forced theme.
4. As a One-Tone user, I want all six existing Targets to remain available, so that field completion and slimming do not shrink the support scope.
5. As a One-Tone user, I want every applicable public stable color field generated and verified, so that full support is not merely a subset of common fields.
6. As a One-Tone user, I want field evidence to record its source and version baseline, so that support claims can be audited.
7. As a One-Tone user, I want unsupported, experimental, and not-applicable fields to report clear reasons, so that uncontrollable capabilities never pose as success.
8. As a One-Tone user, I want color, font, and appearance behavior policies explained separately, so that listed fields are not mistaken as all being modified.
9. As a One-Tone user, I want Light and Dark to share one Seed's theme identity, so that switching appearance still feels like one theme.
10. As a One-Tone user, I want primary and semantic text to stay readable against their actual backgrounds, so that unified colors never hurt legibility.
11. As a One-Tone user, I want adjacent UI regions to remain distinct, so that editors, sidebars, toolbars, and controls do not blend together.
12. As a One-Tone user, I want font family, size, weight, and font features preserved, so that the theming tool does not change my reading habits.
13. As a One-Tone user, I want no new font flags or configuration entry points added, so that this work introduces no unnecessary options.
14. As a Windows user, I want App mode and Shell mode detected separately, so that capability checks are accurate under Custom mixed mode.
15. As a Windows user, I want High Contrast detected via the valid system API, so that wrong registry keys never produce false evidence.
16. As a Windows user, I want system transparency disabled on confirmed Apply, so that system appearance follows the solid policy.
17. As a Windows user, I want system mode, automatic colorization, and high contrast preserved, so that theming never overrides system or accessibility preferences.
18. As a Windows user, I want Taskbar accent display reported according to actual Shell capability, so that a registry write is not treated as visual success.
19. As a Terminal user, I want Schemes to contain only parser-supported fields, so that an invalid `selectionForeground` is not reported as applied.
20. As a Terminal user, I want paired window themes to natively follow the system, so that window chrome and terminal body never mismatch.
21. As a Terminal user, I want fixed `tabColor` overrides removed from blocking mode switches, so that tab colors come from the active theme.
22. As a Terminal user, I want `defaults`, every Profile, and existing `unfocusedAppearance` blocks to enforce the solid policy, so that non-default or unfocused panes do not keep stale translucency.
23. As a Terminal user, I want fonts, padding, glyph rendering, cursor shape, and other preferences preserved, so that appearance fixes touch only the confirmed policy.
24. As a Terminal user, I want Mica, frame borders, and native correction gated by actual version, so that older or unknown versions are never falsely marked supported.
25. As a VS Code user, I want full public colors across menus, notifications, Quick Input, widgets, diffs, Chat, etc. covered, so that both common and less-used regions follow the theme.
26. As a VS Code user, I want ANSI `black`, `white`, and `brightBlack` to keep their distinct purposes, so that terminal slots do not all collapse to body text.
27. As an editor user, I want selections and decorative overlays that require transparency to retain appropriate alpha, so that the solid-window policy does not obscure underlying content.
28. As a TRAE user, I want standard fields audited against TRAE's own Workbench version, so that newer Microsoft fields are not falsely reported as supported by TRAE.
29. As a TRAE user, I want TRAE-specific AI fields handled only when discoverable and verifiable, so that the tool never guesses private settings.
30. As a ChatGPT App user, I want both mode themes aligned with `system` appearance, so that the App natively follows system mode.
31. As a ChatGPT App user, I want a missing `fonts` table repaired only with an empty structure while preserving existing fonts, so that theme structure stays valid without altering typography.
32. As a ChatGPT App user, I want missing verifiable `semanticColors` tables and keys populated, so that checking only pre-existing keys does not pose as complete support.
33. As a ChatGPT App user, I want unverified public UI settings and embedded terminal limits documented, so that desktop theming is not mistaken for full terminal rendering control.
34. As a Chrome user, I want valid `colors`, `tints`, and `properties` in the theme, so that generated directories parse as expected.
35. As a Chrome user, I want NTP image properties marked not-applicable when no NTP image exists, so that completeness does not create unwanted image artifacts.
36. As a Chrome user, I want both canonical mode directories and internal ZIPs fully verified, so that tampering or missing files outside `frame` are caught.
37. As a Chrome user, I want theme loading to remain user-confirmed and content fonts untouched, so that existing activation and theming boundaries hold.
38. As a One-Tone user, I want Preview to show all newly managed settings and include them in the Plan Hash, so that Apply executes only what I confirmed.
39. As a One-Tone user, I want older Plans never to silently expand write scope after an upgrade, so that new policies require a fresh Preview.
40. As a One-Tone user, I want newly added settings restored to prior values or absent state, so that explicit Transaction Rollback cleanly reverts everything.
41. As a One-Tone user, I want failure to compensate only the failed Target and report restoration errors clearly, so that successful Targets stay intact and errors are never hidden.
42. As a maintainer, I want shared mappings to drive both generation and field reports, so that each field has one runtime definition.
43. As a maintainer, I want invalid keys, duplicate inventories, the third fixed theme, and duplicate expectation tables removed, so that expanding coverage does not add maintenance debt.
44. As a maintainer, I want to use existing fixture, artifact, and Transaction test seams, so that regressions run without a new framework.
45. As a One-Tone user, I want Configuration match reported separately from Rendering acceptance, so that passing tests never impersonate visual desktop sign-off.

## Implementation Decisions

- Reuse existing Palette, Field inventory, Target Adapter, instance-discovery, and Transaction boundaries; add no new dependency, service, database, generic settings framework, or second runtime field mapping.
- Keep Seed Color mandatory; update only the public example green. Retain other regression Seeds so the example choice never becomes a constant in the color algorithm.
- Pin official documentation or source evidence per Target and cross-check against actual versions, public schemas, or registered fields. Completeness checks must be independent of the generation mapping itself; fields without evidence are never marked `supported`.
- Field inventory distinguishes Color fields, fonts, appearance behaviors, evidence types, and handling policies, reporting version gates, applicability conditions, generated values, and actual capabilities. Preserved fields must never pose as newly applied values.
- Evaluate Microsoft's full public field set and TRAE's available field set separately. Report platform-inapplicable, unregistered, experimental, or unverified fields explicitly rather than inferring support from product similarity.
- Continue Appearance-safe Palette, Mode coherence, and actual-background pairing. Ordinary text, semantic text, and selection states use appropriate roles; target 1.2:1 for ordinary adjacent regions, 3:1 for interactive boundaries, 7:1 baseline for body text, and 4.5:1 for other applicable functional text.
- The Solid appearance policy applies to window translucency compositing and managed background overrides. Selections, diffs, search matches, and decorative overlays still honor alpha required by official fields, while ordinary text stays opaque; do not mechanically force every `background` field to opaque.
- Windows reads App mode and Shell mode separately. High contrast uses the official `SystemParametersInfo`/`HIGHCONTRAST` API; if the call fails, report undetermined rather than fabricating success.
- Windows adds the transparency-off policy while noting runtime and version evidence for the registry mechanism used. Mechanisms like `AccentPalette` and `Afterglow` must not be labeled stable official schemas. Report Light taskbar capability per actual Shell mode while keeping contrast-safe Shell Accent.
- Preserve Windows Light/Dark mode, automatic colorization, and high contrast; high-contrast state must explicitly affect capability reporting and must not be overridden by custom themes. Per-window DWM attributes are not expanded into global theming across external windows.
- Terminal removes unsupported Scheme `selectionForeground`; the Palette selection-foreground role remains available to genuinely supported consumers such as PSReadLine, while host selection foreground rendering is accepted independently.
- Terminal uses paired Light/Dark mappings for both window themes and Schemes. Remove managed fixed `tabColor` overrides so the active dual-mode theme drives tab backgrounds; keep only the two active themes and Schemes and delete the third fixed copy.
- Terminal solid policy covers `defaults`, every Profile, and existing `unfocusedAppearance`: disable Acrylic, disable Mica where platform-supported, set managed opacity to solid, and clear managed background image overrides. Report capability explicitly on unsupported or unknown versions rather than keeping old values while claiming complete solidity.
- Preserve unmanaged Terminal preferences including font `face`, `size`, `weight`, `features`, `axes`, `cellWidth`, `cellHeight`, `padding`, `antialiasingMode`, `intenseTextStyle`, `cursorShape`/`cursorHeight`, and `tab.showCloseButton`/`iconStyle`, recording each field's version gate. Native foreground correction and PSReadLine continue under existing capability discovery and PowerShell 7 scope.
- VS Code expands its shared mapping against the full public color reference—covering menus, notifications, Quick Input, widgets, diff, Chat, merge, notebook, debug, testing, terminal selection, etc.—removes `panel.foreground` (lacking public field evidence), and fixes ANSI black/white slot collapse.
- VS Code/TRAE retain native `autoDetect` and exact contributed Light/Dark theme labels. Preserve fonts, cursor shapes, terminal rendering preferences, high-contrast detection, and theme preferences; add no generic UI font keys, CSS injection, or translucent-window extensions.
- TRAE generates and verifies only standard Workbench and TRAE-specific fields verifiable on its current version; remaining publicly documented fields still appear in coverage audits and limitation notes rather than being silently omitted.
- ChatGPT App stays within its verified v1 runtime schema boundary, continuing dual-mode solid windows and high contrast while setting `appearanceTheme` to `system`. Public UI docs do not constitute a complete TOML configuration contract.
- ChatGPT App preserves fonts and unknown keys; repair a missing required `fonts` table only with an empty table. Populate and verify missing supported `semanticColors` tables or keys; share the same expected data between generation and Verify to avoid false completeness from checking only pre-existing keys.
- Chrome covers 24 `colors` and 6 `tints` per the pinned public parser baseline—adding the missing four `background_tab`, two `frame_incognito`, and two `tab_background_text_incognito` variants. Remove invalid keys `omnibox_background_tint`, `omnibox_background_tab_switcher`, `incognito_tab`, `incognito_background`, `button_background_hover`, and `separator`; complete `tints` with `frame_inactive`, `frame_incognito`, and `frame_incognito_inactive`.
- Chrome uses `theme.properties` rather than the invalid `display_properties`; public properties are `ntp_background_alignment`, `ntp_background_repeat`, and `ntp_logo_alternate`. Mark the first two `not-applicable` when no NTP background image exists without fabricating images; set the logo property per mode.
- Chrome offers no theme-manifest font, font-size, or full-window opacity capabilities; never edit browser content fonts or Preferences to fake support. The two canonical unpacked directories remain manually loaded by the user, with ZIPs strictly internal artifacts.
- Delete duplicate static inventories in Terminal, VS Code, and TRAE superseded by shared mappings; Windows field grouping uses complete actual values; Chrome Verify validates full managed manifests across both canonical directories and internal ZIPs.
- New color fields, appearance policy, and version capabilities are visible in Preview and included in the Plan Hash. Older Plans lacking upgraded field/policy evidence require a fresh Preview rather than silently expanding historical authorization; explicit Rollback of existing Transactions remains functional.
- Preserve per-Target Snapshot-before-write, atomic writes, per-operation persistence, local failure compensation, and status aggregation. Successful Targets remain intact; failed compensation or zero successful Targets yields `failed`; mixed success and limitations yields `partial`.
- Verify remains read-only—no Snapshot, Apply, Restart, or Rollback. Newly managed settings restore both prior values and original absence; unknown keys and unrelated user content stay intact.
- When runtime behavior lands, synchronize Chinese/English READMEs, Skill docs, Target matrix, architecture, and testing contracts; claims must reflect delivered capabilities only. Partial implementation must not declare the full task complete based on common fields alone.

## Testing Decisions

- Reuse the highest acceptance seam: `Plan → target config/theme artifacts → Transaction`. Feed Seeds, Targets, and capability evidence and inspect artifacts, structured results, and restored state; test external behavior without locking private helpers, internal data structures, or color-search internals.
- Continue using existing Palette/Plan, real Adapter artifact, temp-file, fake registry/desktop backend, and Transaction regressions without adding a new test framework or test runtime.
- Compare generated output against an independent pinned official field-evidence fixture to catch omissions, illegal keys, duplicates, false version claims, and misuse of inapplicable fields. Check TRAE's capability intersection independently rather than merely asserting generated keys equal its own mapping.
- Cover all applicable managed Light/Dark colors, alpha constraints, actual-background pairs, semantic text distinction, and key adjacent regions. Keep existing numerical regressions for representative Seeds; setting `#22C55E` as the example does not replace all historical inputs.
- Tamper with a non-`frame` field on each Target and assert Verify reports a mismatch. Cover missing artifacts, missing semantic keys, dual-mode mismatch, solid-policy drift, and unknown-key preservation; Chrome checks both canonical manifests and internal ZIPs.
- Windows tests cover mixed App/Shell mode, High Contrast API failure, real taskbar capability limits, and transparency restoration; registry write success never automatically counts as visual pass.
- Terminal tests cover old/new/unknown versions, border/Mica gates, all Profiles and unfocused overrides, font/unmanaged-preference preservation, removal of fixed Tab overrides, and native dual-mode following. `selectionForeground` is no longer asserted as a supported Scheme field.
- VS Code/TRAE tests cover complete available field sets, alpha requirements, platform-inapplicable items, ANSI black/white slots, and exact theme labels; existing font and high-contrast preferences remain untouched.
- ChatGPT App tests cover `system`, dual-mode solid policy, empty required `fonts` structure repair, preservation of existing fonts, completion of missing `semanticColors`, unknown-key preservation, and fail-safe handling of mismatched schemas.
- Transaction tests cover read-only Preview, Plan Hash, requiring fresh Preview for older Plans, Snapshot-before-write, per-operation persistence, failure compensation, restoration-failure reporting, and complete Rollback—including restoring originally absent fields—without blocking historical Rollback under the new Apply contract.
- CLI without a Seed still fails; add no font flags or appearance-file entry points. Sync doc examples and claims with delivered behavior.
- Verify implementation with full pytest, Skill CLI help, and `git diff --check`, staging only changes from this task while preserving any pre-existing user changes and staged state.
- Publishing this spec performs no desktop Apply, mode switch, restart, or real SSH. Fixture and configuration matches remain separate from Rendering acceptance; unverified real UI/SSH items stay explicitly recorded and are never claimed visually complete.

## Out of Scope

- Changing font family, size, weight, or features, or adding font configuration entry points (aside from repairing a missing required empty `fonts` table).
- Adding a runtime default Seed Color, forcing `#22C55E` on users, or rewriting working Palette algorithms.
- Modifying Windows Light/Dark mode, automatic colorization, high contrast, unrelated accessibility, shortcuts, startup settings, or browser content preferences.
- Guessing TRAE private AI fields, unverified ChatGPT App TOML fields, or embedded terminal ANSI entries; modifying App bundles, renderers, or injecting CSS.
- Auto-loading Chrome themes, auto-restarting apps, background mode watchers, remote configuration edits, or creating NTP images when unrequested.
- Adding new dependencies, databases, background services, complex state machines, generic settings frameworks, or merging Target Adapters with distinct recovery semantics.
- Guaranteeing arbitrary program-specified ANSI/RGB/reverse/dim combinations pass contrast via a fixed palette alone.
- Performing plugin runtime edits, real desktop Apply, Git commit, push, or merge during this spec publication.

## Further Notes

Published as [GitHub Issue #22](https://github.com/MuZiJin701/zen-computer-marketplace/issues/22) with labels `ready-for-agent` and `enhancement`.

The user clarified these requirements via grill-with-docs on 2026-10-05 and explicitly requested spec preparation and publication. This publication delivers the development specification; runtime implementation remains pending, and `ready-for-agent` does not imply code or desktop acceptance is complete.

The CLI currently requires Seed Color and has no runtime default green. `#22C55E` corresponds to Tailwind CSS v3 `green-500`; the former example `#10B981` corresponds to `emerald-500`. "Standard green" here refers to the user-selected example color for this project, not a claim of a single industry-wide standard. [Official palette](https://v3.tailwindcss.com/docs/customizing-colors)

On 2026-10-05, 971 IDs were extracted from public VS Code documentation; existing mappings covered 122 items (121 matching docs, initial gap 850 items), with 32 documented fields carrying explicit alpha constraints. This reflects the public documentation coverage gap rather than guaranteed availability on every installed version. Read-only local product metadata showed VS Code stable `1.140.0` and TRAE product `3.5.104` / Workbench baseline `1.107.1`; these are investigative records only and are never hard-coded as cross-machine runtime constants. [Theme Color Reference](https://code.visualstudio.com/api/references/theme-color) · [Pinned doc baseline](https://github.com/microsoft/vscode-docs/blob/8889b0542cb2144fb53f5f53bd19c1395e2d9fa1/api/references/theme-color.md)

Modern Windows theme settings provide no single font field covering all apps; per-window DWM attributes and legacy theme Metrics cannot serve as global theme overrides. High Contrast API, Shell mode, and personalization capabilities must be checked separately. [Windows colors](https://support.microsoft.com/en-us/windows/experience/personalization/personalize-your-colors-in-windows) · [SystemParametersInfoW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-systemparametersinfow) · [HIGHCONTRASTW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-highcontrastw) · [Theme file format overview](https://learn.microsoft.com/en-us/windows/win32/controls/themesfileformat-overview)

Terminal's pinned stable source baseline does not support Scheme `selectionForeground`; native theme settings support paired Light/Dark selection. Fonts, opacity, backgrounds, and window capabilities are gated individually. [Profile appearance](https://learn.microsoft.com/en-us/windows/terminal/customize-settings/profile-appearance) · [Themes](https://learn.microsoft.com/en-us/windows/terminal/customize-settings/themes) · [v1.25.2733.0 schema](https://github.com/microsoft/terminal/blob/v1.25.2733.0/doc/cascadia/profiles.schema.json) · [Scheme parser](https://github.com/microsoft/terminal/blob/v1.25.2733.0/src/cascadia/TerminalSettingsModel/ColorScheme.cpp)

Editor fonts, integrated terminal fonts, and native contrast correction belong to the appearance inventory and keep their existing values under this requirement. Native correction does not guarantee every rendered case passes. [Terminal Appearance](https://code.visualstudio.com/docs/terminal/appearance) · [Auto-detect color scheme](https://code.visualstudio.com/docs/configure/themes) · [Pinned editor options](https://github.com/microsoft/vscode/blob/1.140.0/src/vs/editor/common/config/editorOptions.ts) · [Pinned terminal options](https://github.com/microsoft/vscode/blob/1.140.0/src/vs/workbench/contrib/terminal/common/terminalConfiguration.ts) · [Pinned theme options](https://github.com/microsoft/vscode/blob/1.140.0/src/vs/workbench/services/themes/common/themeConfiguration.ts)

TRAE publicly documents theme selection and editor settings but exposes no complete private AI color schema. OpenAI's official Settings docs describe UI settings such as colors, UI/code fonts, font size, translucent sidebar, contrast, and pointer cursor without establishing a complete desktop TOML contract. [TRAE Settings](https://docs.trae.cn/ide_ide-settings) · [OpenAI Settings](https://learn.chatgpt.com/docs/reference/settings)

Chrome's pinned public parser baseline supports 24 `colors`, 6 `tints`, and 3 `properties`; the prior implementation missed eight public colors and included six invalid color keys. It has no theme-manifest font or full-window translucency fields; the pinned source baseline still requires cross-checking against installed versions. [Chrome themes](https://developer.chrome.com/docs/extensions/develop/ui/themes) · [Pinned Chromium parser](https://github.com/chromium/chromium/blob/77270bd36581caca2ab02fe4526cc921560ad089/chrome/browser/themes/browser_theme_pack.cc)

Existing ADRs for shared Palette, single-source Field inventory, Mode coherence, system-mode preservation, and transaction safety remain in force. This spec expands the appearance field audit and supersedes the earlier ChatGPT App `appearanceTheme`-preservation target policy in favor of explicitly chosen `system`, without rewriting historical ADR prose or describing target behavior as already shipped. The example color is reversible and needs no separate ADR.

The pre-implementation full pytest baseline is **168 passed**, with spec navigation, sensitive-path checks, and `git diff --check` passing. Baseline passes do not prove the features above are implemented or that real desktop/SSH rendering passes.

## Implementation status (2026-10-05)

The publication record above is pre-implementation history. This runtime implementation expanded explicit public field mappings, version capabilities, the solid policy, font and unknown-preference preservation, and full read-only Verify per spec; Appearance policy and actual capabilities enter the Plan Hash, requiring fresh Preview for older Plans while keeping historical transaction rollback independent. Inventory coverage covers 971 public editor IDs, intersecting verified `1.107.1`/`1.140.0` registration sets to generate 896/957 items respectively; alpha constraints were audited to 35 items (32 required, 3 recommended), without treating investigative gaps or dev-machine versions as universal machine capabilities.

Pinned sources, applicability, regressions, and unverified real UI/SSH items are documented in [Implementation evidence](../theme-field-coverage-evidence.en.md), [Architecture](../architecture.en.md), [Testing](../testing.en.md), and [ADR 0010](../adr/0010-evidence-backed-appearance-policy.en.md). The external issue was not updated; no desktop Apply, restart, install, or push occurred. Passing implementation/fixtures does not constitute final visual acceptance.
