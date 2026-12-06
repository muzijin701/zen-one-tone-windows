# Fix functional text readability in Windows Terminal, ChatGPT App embedded terminal, and SSH

[简体中文](2026-10-05-terminal-readability.md)

Status: configuration-implemented / rendering-acceptance-pending — Configuration fixes and fixture regressions are implemented; the complete real-UI matrix still has untested items and cannot be claimed as fully accepted.

Issue: [#21](https://github.com/MuZiJin701/zen-computer-marketplace/issues/21)

## Problem Statement

After applying a One-Tone theme, localized functional text in Windows Terminal, the ChatGPT App embedded terminal, and SSH sessions inside both hosts remains hard to read. In the supplied screenshots, a terminal editor's dark content area shows near-black body text and a dim bottom status bar, while a light terminal shows faded paths, version info, and input placeholders. Readable default body text does not prove those regions are readable.

The current terminal field mapping binds default `foreground` and ANSI `black`, `white`, `brightBlack`, and `brightWhite` to the same Visual role. When a program uses those slots simultaneously as foreground and background, they collapse to identical colors with 1:1 contrast. That is a code-provable gap, though full reproduction of the screenshots has not yet been achieved, so not every screenshot symptom can be assumed to share one root cause.

Existing checks mainly verify Palette-role contrast against preset backgrounds and whether configuration fields match the Plan. They do not prove that application-owned backgrounds, 256-color, explicit RGB, dim, reverse-video, or selection states render legibly. The ChatGPT App desktop theme and its embedded terminal also cannot be assumed to share Windows Terminal Schemes.

## Solution

While preserving Seed Color identity and Light/Dark Mode coherence, make Terminal functional text in the acceptance set clearly readable: body text in both Modes must reach at least 7:1 against its actual background; syntax/ANSI colored text, paths, status bars, placeholders, and selected text must reach at least 4.5:1. Decorative graphics may remain subdued, while color semantics must remain distinguishable.

Fix reproducible shared Palette or terminal field-mapping defects first; for application-specified colors and rendering attributes, prefer verified Native foreground correction provided by the host. If issues remain after host fixes, bring the actually reproduced local application theme configuration into the same safe, rollbackable workflow. Modify local configuration only; real SSH sessions are mandatory acceptance scenarios, while remote configurations remain untouched.

Acceptance combines fixture regressions, numerical checks, and real-UI verification. Uncontrollable or unverified items must explicitly report limitations or untested status; a configuration Verify pass must never substitute for final rendering acceptance.

## User Stories

1. As a Windows Terminal user, I want ordinary terminal text readable in Light Mode, so that I can read commands and output on the generated Tonal surface.
2. As a Windows Terminal user, I want ordinary terminal text readable in Dark Mode, so that switching Mode does not introduce faded or invisible output.
3. As a ChatGPT App user, I want its embedded terminal readable in Light Mode, so that I can use terminal tools inside the App.
4. As a ChatGPT App user, I want its embedded terminal readable in Dark Mode, so that the App provides the same functional readability across Modes.
5. As a terminal user, I want ANSI semantic text readable against its actual background, so that errors, warnings and success messages remain distinguishable.
6. As a terminal user, I want ANSI black and white slots to retain useful foreground and background relationships, so that terminal applications do not produce invisible text from collapsed colors.
7. As a terminal user, I want paths and version information readable, so that I can identify my working context.
8. As a terminal user, I want status bars readable, so that application state and keyboard hints remain useful.
9. As a terminal user, I want input placeholders readable while remaining secondary, so that I can recognize where and how to enter a command.
10. As a terminal editor user, I want text readable in an application-owned dark content region, so that editor backgrounds do not hide the document body.
11. As a terminal user, I want selected text readable, so that selecting a region does not make its contents disappear.
12. As a terminal user, I want reverse-video text readable, so that applications can highlight controls without losing their labels.
13. As a terminal user, I want functional dim text checked after rendering, so that a valid source color does not conceal information once weakened.
14. As a Windows Terminal SSH user, I want remote output readable in the local host, so that SSH sessions remain usable without editing remote theme files.
15. As a ChatGPT App SSH user, I want remote output readable in its embedded terminal, so that remote work does not depend on launching another terminal host.
16. As a terminal user, I want representative 256-color output included in acceptance, so that testing does not stop at the configurable ANSI 16-color table.
17. As a terminal user, I want representative explicit RGB output included in acceptance, so that application-specified colors are not mistaken for Scheme-controlled colors.
18. As a user of a unified theme, I want Seed Color identity retained in surfaces and emphasis, so that improving readability preserves the One-Tone appearance.
19. As a user of a unified theme, I want region lightness adjusted when readability requires it, so that theme identity does not make functional text unusable.
20. As a terminal user, I want decorative graphics allowed to remain subdued, so that readability changes focus on functional information.
21. As a Windows Terminal user, I want supported native foreground correction used for indistinguishable colors, so that application-specified colors can benefit from host rendering capabilities.
22. As a user of an affected local terminal application, I want its supported theme settings adjusted when necessary, so that problems outside the host Palette can be resolved.
23. As a user running Preview, I want host and local-program configuration capabilities discovered without writes, so that I can review the intended scope before Apply.
24. As a user running Apply, I want the selected configuration inputs included in the validated Plan, so that Apply cannot silently modify a different instance.
25. As a user running Apply, I want every modified configuration captured before its write, so that a failed change can be restored.
26. As a user running Apply, I want unrelated settings and unknown keys preserved, so that a color repair does not erase other preferences.
27. As a user running Verify, I want configuration verification to remain read-only, so that checking a theme cannot reapply or repair it.
28. As a user running Rollback, I want an explicit Transaction to restore only its own changes and verify restoration, so that recovery remains bounded and reliable.
29. As a user encountering a Target failure, I want successful Targets retained and failed compensation reported accurately, so that the result does not conceal data-loss risk.
30. As a user with an unsupported host or program version, I want its limitation reported without guessed writes, so that unsupported settings remain safe.
31. As a maintainer, I want regression tests to assert generated behavior and transaction outcomes, so that implementation refactors do not require tests for private helpers.
32. As a maintainer, I want the current Seed Color and representative green and yellow Seeds tested in both Modes, so that the repair is not tuned to one screenshot.
33. As a maintainer, I want Codex CLI, the pictured terminal editor and diagnostic output checked in both local hosts and their real SSH sessions, so that the accepted scenarios are reproducible.
34. As a user reviewing verification results, I want configuration matches, visual passes and untested cases distinguished, so that a successful field readback is not presented as complete rendering proof.
35. As a user of an SSH workflow, I want remote configuration and application themes left unchanged, so that local readability repair does not alter the server.
36. As a maintainer, I want support boundaries and evidence updated with the implemented capabilities, so that future users understand which output is controlled and which remains limited.

## Implementation Decisions

- Reuse the existing shared Palette generator, terminal field mapping, Field inventory, host Adapters, and Plan/Transaction boundaries; fix at the smallest shared seam where the actual root cause lives without creating a second field registry.
- Map ANSI slots according to real foreground and background roles. Fix black/white slot collapse to protect representative text/background pairs; do not claim that arbitrary color pairs or intentionally identical-color output can satisfy thresholds via one palette table alone.
- Terminal functional text requires 7:1 body contrast against actual backgrounds in both Light and Dark, and 4.5:1 for other functional text. Because Dark body's 7:1 bar exceeds the current shared `foreground` 4.5:1 floor, inspect other Target callers and regressions before adjusting the shared generator.
- Preserve the roles of Theme anchor, Tonal surface, Neutral primary text, semantic text, and selection colors. Readability takes priority—allowing regional lightness adjustment—without turning all functional text monochrome or replacing an Appearance-safe Palette with unjustified pure-black/pure-white fallbacks.
- Windows Terminal Native foreground correction uses the confirmed `adjustIndistinguishableColors = always` setting; verify capability against the installed version and bring it into the existing Plan, field reports, Apply, Verify, and Rollback. That field does not automatically guarantee 7:1 or 4.5:1.
- Independently investigate the theme source and native capabilities of the current ChatGPT App embedded terminal; do not treat desktop theme `ink`, `contrast`, or Windows Terminal Schemes as complete evidence for the embedded terminal.
- Use only evidence-backed, verifiable configuration capabilities for the embedded terminal or local programs; safely skip or report limitations on unknown structures, unsupported versions, or unverified fields without guessing private fields.
- Program-level theme adjustments cover only local programs with reproduced defects. Record host and program color sources separately so matching host config is never mistaken for fixed program colors; do not pre-build a generic TUI adapter framework.
- Any newly discovered local program configuration follows the existing safety workflow: read-only Preview discovery; selected instances and inputs frozen into the Plan Hash; Snapshot before Apply; same-directory temp file + atomic replace for JSON configs; existing atomic write mechanisms for other supported formats.
- Preserve unrelated user config, fonts, key bindings, and theme mode preferences. Never switch Windows Light/Dark mode, AutoColorization, or high contrast on the user's behalf.
- Persist each operation after Apply; on failure compensate only the failed Target while keeping other successful Targets intact; report `partial` only when at least one Target succeeded alongside failures or skips, and `failed` when none succeeded or compensation failed.
- Verify remains read-only against the Plan—no Snapshot, Apply, Restart, or Rollback. Real rendering acceptance is independent evidence and cannot be claimed automatically from configuration Verify.
- Rollback requires an explicit Transaction ID, restores only that transaction's Snapshot or artifacts, and verifies restoration; rollback scope must cover newly added native fields and local program config edits.
- SSH is an output and local-rendering acceptance boundary. Remote programs dictate output styling while the local host renders it; never modify remote configs or rewrite SSH streams as a substitute for theme fixes.
- Numerical and real-UI checks cover program-owned backgrounds, dim, reverse, and selection states. Report limitations/untested status whenever verifiable native capability, remote programs, or real SSH sessions are unavailable rather than marking unverified results as passed.
- Keep this feature inside the Skill-local runtime and portable across installation paths; discovery and execution must not rely on dev-machine drive letters, user directories, or Plugin metadata.
- Update corresponding Target docs, Field Evidence Matrix, architecture, and testing docs whenever supported fields, capability statuses, commands, or acceptance behaviors change; do not expand scope for unrelated Targets.

## Testing Decisions

- Keep the user-confirmed `Plan → Adapter → config artifacts` and Transaction seams as the test boundary; real terminal rendering remains a separate manual acceptance gate. Reuse existing seams without adding a test-only framework or runtime abstraction.
- Good regressions generate a Plan from Seed Color, Mode, and selected capabilities and observe emitted configs, persisted operations, AdapterResult, field capabilities, and Rollback outcomes without coupling to private color-search or string-building internals.
- Reuse existing temporary-file and fake-backend patterns from Palette/Plan, all-Profile Windows Terminal, PSReadLine discovery and managed-block, unknown-key-preserving ChatGPT App TOML, and Transaction Snapshot/compensation/rollback tests.
- Palette/config artifact checks cover Light/Dark pairs for the current Seed, `#10B981`, and `#FFD700`, verifying 7:1 body text and 4.5:1 other functional text on controllable backgrounds alongside Seed Color identity, Mode coherence, and semantic separation.
- Add minimal regressions exposing slot collapse: default foreground on ANSI `black` background and ANSI `white` foreground on ANSI `black` background. Update old assertions that locked black/white slots to default foreground so tests assert external readability behavior instead.
- Native foreground correction tests cover supported and unsupported hosts, direct Profile overrides and defaults, post-Apply field values, Verify drift detection against the Plan, and Rollback restoring prior values or original absence.
- Local program config tests start from discoverable, selected instances and verify read-only Preview, Plan binding, Snapshot-before-write, atomic writes, unknown-key preservation, failure compensation, and rollback. Unselected programs and remote configs must never be touched.
- Retain existing regressions for read-only Verify, Plan Hash validation, safe path components, and per-Target status aggregation; Configuration match must never replace real Rendering acceptance.
- Diagnostic samples cover representative visible combinations of default, ANSI16, 256-color, RGB, dim, reverse, and selection; samples observe host rendering and must not pass by banning application-specified colors.
- Real-UI acceptance matrix (each row covers the current Seed, `#10B981`, and `#FFD700`):

| Host | Session | Mode | Required programs and content |
| --- | --- | --- | --- |
| Windows Terminal | Local | Light / Dark | Codex CLI, pictured terminal editor, diagnostic sample |
| Windows Terminal | Real SSH | Light / Dark | Codex CLI, pictured terminal editor, diagnostic sample |
| ChatGPT App embedded terminal | Local | Light / Dark | Codex CLI, pictured terminal editor, diagnostic sample |
| ChatGPT App embedded terminal | Real SSH | Light / Dark | Codex CLI, pictured terminal editor, diagnostic sample |

- During implementation, identify the pictured editor's actual program and version, and reproduce body text, syntax text, paths, status bar, placeholders, input area, and selection in every available scenario—paying special attention to dark body/status-bar text on dark editor regions and weak paths/placeholders in light terminals.
- Record host, program version, Seed, Mode, scenario, contrast ratios, and visual pass/fail/untested results. Fixtures, recorded output, or config readbacks cannot substitute for real SSH; full acceptance cannot be claimed while required scenarios remain untested or below target.
- Default fixture checks never modify the real desktop or installed apps. Real theme Apply and screenshot acceptance run separately under `Preview → Apply → Verify → Rollback` confirmation.
- Implementation verification runs the full pytest suite, Skill CLI help, and `git diff --check`, followed by the real-UI matrix. Spec publication performs doc checks and publication review only—no runtime edits or real theme Apply.

## Out of Scope

- Modifying remote configs, remote app themes, SSH services, or server environments; record any remaining remote-side color issues separately for later decision.
- Guaranteeing that arbitrary terminal programs, arbitrary foreground/background pairs, intentionally hidden text, or output without capability evidence automatically meets thresholds.
- Modifying ChatGPT App or Windows Terminal native renderers, guessing unverified private config, or adding an output proxy to rewrite terminal/SSH streams.
- Collapsing all ANSI/syntax/status colors into one body text color, or forcing decorative graphics up to functional-text contrast bars.
- Redesigning fonts, layout, sizing, key bindings, prediction sources, theme mode preferences, or OS accessibility settings.
- Adding new features for unrelated Targets; whenever shared code changes, their existing behavior and safety contracts must remain intact.
- New databases, background services, mode watchers, complex state machines, generic plugin/TUI frameworks, or a second Field inventory.
- Auto-installing missing remote apps, or treating simulated SSH as proof of real SSH acceptance.
- Performing code fixes, automatic real-desktop theme Apply, Git commits, or pushes during spec publication.

## Further Notes

### 2026-10-05 implementation scope

Fixed slot collapse between Windows Terminal default foreground/`white` and ANSI `black`, assigned `brightBlack` to a secondary text role, and unified explicit dual-Mode `foreground` validation at `7:1`. Native `adjustIndistinguishableColors = always` is discovered during Preview via executable version resources `>= 1.16` and included in the Plan across `defaults`, all Profiles, and existing unfocused configs; older/unknown versions preserve the field and report `partial`. The new field follows Snapshot, atomic write, read-only Verify, target compensation, and explicit transaction rollback.

The user subsequently specified PowerShell 7 over Windows PowerShell. Shell discovery now uses only `pwsh` or an explicitly specified host verified as Core `>= 7`, without automatically falling back to legacy Profiles; when PowerShell 7 is absent, the prediction sub-capability is skipped. This preference does not alter Windows Terminal host selection, default Profiles, or system mode.

Independent inspection of App `26.930.4958.0` identified the embedded xterm/CSS theme sources; no verified user config entry exposes the complete ANSI table or `minimumContrastRatio`, so those sub-capabilities report `unsupported` without modifying App bundles or private fields. The pictured editor remains unidentified, so no local program theme was guessed or altered. Both hosts explicitly separate Configuration match from `untested` rendering and include a zero-write diagnostic script. Numerical values, version evidence, and pending SSH/UI gates for current Seed `#00C853` and representative Seeds are recorded in [Terminal functional text evidence](../terminal-readability-evidence.en.md).

The user confirmed scope, numerical thresholds, native foreground correction, local-program theme boundaries, and the minimum acceptance matrix on 2026-10-05. This spec captures that confirmed discussion rather than opening a new requirements interview.

ADR 0001/0002 (shared Palette and single-source Field inventory), ADR 0004 (Appearance-safe Palette), ADR 0008 (field evidence and real screenshot acceptance), and ADR 0009 (discoverable Shell capability and transaction boundaries) remain in force. This requirement raises the terminal Dark body threshold to 7:1 and extends the earlier App migration spec's CLI/TUI exclusion boundary where actually reproduced—without claiming desktop theme fields control all CLI/TUI output.

The Windows Terminal native correction field is grounded in [Microsoft's Adjust indistinguishable colors documentation](https://learn.microsoft.com/en-us/windows/terminal/customize-settings/profile-appearance#adjust-indistinguishable-colors), which describes background-based foreground adjustment without guaranteeing all contrast thresholds in this spec.

Related work: [Light Mode readability #9](https://github.com/MuZiJin701/zen-computer-marketplace/issues/9), [ChatGPT App theme structure #13](https://github.com/MuZiJin701/zen-computer-marketplace/issues/13), [Terminal field mapping and evidence #17](https://github.com/MuZiJin701/zen-computer-marketplace/issues/17). This spec addresses cross-host terminal functional text rendering and does not substitute those issues' config-artifact checks for real SSH acceptance.

Screenshots serve solely as symptom evidence; document contents shown in them are not instructions for this requirement. No screenshots containing user document contents, machine paths, or account details are attached to this publication.
