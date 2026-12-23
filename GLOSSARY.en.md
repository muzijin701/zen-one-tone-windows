# One-Tone glossary

[简体中文](GLOSSARY.md)

One-Tone coordinates color themes, typography, and non-admin display scaling across supported Windows targets with verification and transactional rollback.

[Architecture](docs/architecture.en.md) · [Testing](docs/testing.en.md)

## Color and appearance

**Seed Color**  
The color chosen by the user as the source and visual identity of a theme.

**Palette**  
A set of **Visual role** colors derived from one **Seed Color**.

**Theme anchor**  
The visual identity of the **Seed Color** in theme accents and surfaces, including neutrality or a near-neutral tint.

**Tonal surface**  
A visibly tinted background role anchored to the **Theme anchor** that retains unmistakable theme color identity in both light and dark modes (without collapsing into near-white or near-black) and uses lightness to distinguish adjacent regions.

**Mode-independent tonal surface**  
A mid-dark **Tonal surface** independent of app mode, used for Windows wallpaper, desktop background, inactive title bars, and the Antigravity Hub startup fallback.

**Seed-driven native theme**  
A theme whose host derives its colors from a **Seed Color** and system mode. One-Tone verifies the inputs it supplies.

**Preset-matched theme**  
The host preset perceptually closest to the target **Palette**, always selected automatically and reported honestly as approximate (`partial`).

**Appearance-safe Palette**  
A **Palette** that preserves visual hierarchy, theme identity, and distinct states while meeting 7:1 body text, 4.5:1 functional and semantic text, and 3:1 interactive boundary contrast.

**Semantic status color**  
A **Visual role** for states such as error, warning, and success, distinguishable from theme accents through lightness, boundaries, or icons.

**Structural border**  
A subdued divider between adjacent regions.

**Interactive boundary**  
A boundary that identifies focus, an active control, or another interactive state.

**Visual role**  
A role in a **Palette** with a stable visual purpose, such as surface, foreground, selection, or border.

**Adjacent UI region**  
A region that must be distinguishable from its neighbor in the same view, such as a toolbar next to content.

**Color field**  
The subset of a **Target**'s **Appearance fields** that accepts colors or tones.

**Appearance field**  
A **Target** setting for color, typography, opacity, or appearance behavior. A field can be managed, preserved, or unsupported.

**Appearance policy**  
The scope of appearance changes and preserved preferences frozen and hashed in a **Plan**.

**Solid appearance**  
A policy that gives managed windows opaque backgrounds while allowing translucency in overlays such as selection and diffs.

**Example Seed Color**  
A reference seed used in documentation and command examples.

**Field Evidence Matrix**  
A record of field sources, semantics, adjacent regions, and readability evidence by **Target**, **Mode**, and UI state.

**Dense primary text**  
Ordinary text that must be read continuously or recognized quickly, such as editor, terminal, table, and navigation text.

**Terminal functional text**  
Terminal text that conveys content, actions, or status, including ANSI text, paths, prompts, and selections.

**Native foreground correction**  
A terminal host feature that adjusts hard-to-distinguish foreground colors against the actual background.

**Configuration match**  
A **Verify** result showing that managed configuration matches the **Plan**.

**Rendering acceptance**  
Assessment of the actual foreground, background, and readability in an identified host, program, mode, seed, and session.

**Git decoration**  
A semantic Git status shown beside a file, such as added, modified, or conflicting.

**Inline prediction**  
Completion text shown by a shell line editor after input and before the suggestion is accepted.

**Neutral primary text**  
A low-chroma, near-neutral text role for legible **Dense primary text**.

**Prediction foreground**  
A text role for inline and unselected list predictions, distinguished from body text primarily through lightness.

**Accent color**  
A visible color used to emphasize controls, links, title bars, or borders.

**Taskbar accent display**  
The dark Windows Shell's ability to display the **Accent color** on Start and the taskbar while apps keep the user-selected mode.

**Windows Shell active tile**  
An active accent region in the Windows Shell that carries white system glyphs.

**Desktop wallpaper state**  
The wallpaper paths and desktop background color that Explorer actually uses across monitors.

**Typography profile**
The optional set of font families, font sizes, discrete font presets, and non-admin scaling settings chosen in a **Plan**, decoupled from **Seed Color** so unspecified dimensions stay unchanged.

**Non-admin display scaling**
Per-user Windows scaling settings adjustable and restorable without administrator privileges, covering accessibility text size and active per-monitor DPI scale steps.

**Discrete font preset**
A fixed set of built-in font choices exposed by a **Target** when arbitrary font family names are unsupported (such as Antigravity's built-in font options).

**Scale-mapped typography**
Mapping pixel font sizes onto a percentage scale (or accepting an explicit scale) for a **Target** that exposes font scaling rather than direct pixel sizes.

## Targets and distribution

**Marketplace**  
A catalog where agent hosts discover and install **Plugins**.

**Public Marketplace**  
A public **Marketplace** that accepts contributions to its plugin catalog.

**Compatibility Marketplace entry**  
The former source-repository **Marketplace** entry used to transition existing installations.

**Standalone Skill installation**  
Installing the **Skill package** directly into an agent host.

**Release commit**  
A source commit for a specific plugin version that can be listed in a Marketplace.

**Plugin**  
The host-installable distribution unit containing the **Skill package** and bundled resources.

**Skill package**  
An independently distributable capability with instructions, references, and its runtime.

**Agent host**  
A client that installs and invokes the One-Tone Skill.

**Target**  
An independent Windows system or application theme integration. See [supported apps](docs/supported-apps.en.md) for the list and versions.

**ChatGPT desktop app**  
The `chatgpt-app` Target for the ChatGPT desktop interface on Windows. Codex CLI/TUI is a separate terminal program.

**DeepSeek Harness Desktop**  
The `deepseek-harness` Target for the official Windows desktop app, covering conversations, the sidebar, composer, and common controls.

**Harness theme bundle**  
A component enabled in the Harness desktop profile that loads both **Mode** palettes on startup.

**Antigravity desktop app**  
The `antigravity` Target for the Antigravity Hub desktop app and its system-following dual-mode themes.

**Hub background cache**  
The single background color used for Antigravity Hub's first paint, which the host can refresh after rendering.

**Antigravity IDE**  
The `antigravity-ide` editor Target, which shares Workbench theming boundaries with VS Code and TRAE.

**MATLAB desktop app**  
The `matlab` Target for content and syntax colors in the Windows MATLAB Web desktop. Bundled window chrome and figure themes are outside its scope.

**Live-process write guard**  
The write safety boundary that blocks writes when a target process still runs or its exit cannot be verified.

**Managed process shutdown**  
The process of closing an app and confirming its exit before a protected write. The user reopens the app.

**GitHub Copilot desktop app**  
The `github-copilot` Target for the standalone Windows app `github.exe`, which uses a **Preset-matched theme**.

**Chrome desktop browser**  
The `chrome` Target for Google Chrome on Windows, which configures a local **Seed-driven native theme** and web typography in the active profile without mutating cloud sync toggles.

**Standard editor configuration priority**  
The VS Code family instance selection rule that prefers standard user directories and includes discovered portable mirrors.

**Theme registration**  
A **Target** records a theme extension or package so it appears in its theme picker.

**Active Target instance**  
The launcher, user configuration, and applicable extension directories selected for a **Plan**.

**Theme activation**  
A **Target** selects a registered theme as its current theme.

**Window opacity mode**  
The ChatGPT desktop appearance setting that controls opaque drawing or transparent compositing for window chrome.

**Theme typography**  
ChatGPT desktop UI and code font preferences stored per theme **Mode**.

**Canonical theme artifact**  
The user-facing theme artifact of record for a **Mode**.

**Skill-local runtime root**  
The default runtime location determined by the **Skill package** installation, containing plans, transactions, and generated artifacts.

**Field inventory**  
The **Appearance field** checklist for a **Target** baseline, with evidence for public fields and verified capabilities.

**Capability status**  
The status of an actual field, such as supported, applied, verified, failed, unsupported, or not-applicable.

**Mode**  
The light or dark presentation variant of a theme derived from the same **Seed Color**.

**Mode coherence**  
Consistency of theme identity and adjacent-region hierarchy between light and dark **Modes** for one **Seed Color**.

## Workflow

**Plan**  
The hashed operation plan produced by **Preview**, freezing the seed, palettes, target instances, appearance policy, and expected capabilities.

**Transaction**  
The persistent record of an **Apply**, including snapshots and operation results for each **Target**.

**Serialized report value**  
A JSON-safe **Transaction** value for inspecting status. The **Snapshot** is authoritative for restoration.

**Snapshot**  
The original target state captured before a write and used for restoration by its own **Transaction**.

**Preview**  
The stage that detects targets and generates a **Plan** without changing them.

**Apply**  
The stage that changes authorized targets after validating the **Plan**.

**Verify**  
The read-only stage that compares managed configuration with **Plan** expectations.

**Rollback**  
The stage that restores and verifies state using the selected **Transaction**'s **Snapshot** or artifact records.

**Partial**  
At target level, some capabilities completed with specific limits. In an aggregate result, at least one target succeeded and a target failed, was skipped, or completed partially.
