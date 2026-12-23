# ADR 0029: Pure OKLCH Modern Tinted Tonal Ramp Dual-Mode Palette Engine

[简体中文](0029-oklch-tonal-ramp-dual-mode-palette.md)

## Status

Accepted (2026-12-23). Supersedes the legacy palette parameter choices in [ADR 0004](0004-appearance-safe-palette.en.md), [ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.en.md), and [ADR 0027](0027-continuous-seed-color-palette.en.md) regarding heavy tinted-paper light surfaces, fixed cool-blue HLS foreground ink (`hue=0.58`), hard `0.17` accent chroma capping, and static colliding semantic hues. Preserves full-sRGB continuity, shared Light/Dark seed identity, strict contrast floors (`7:1` body, `4.5:1` semantic/functional text, `3:1` interactive boundaries), and independent historical Rollback.

## Context

Reviewing `continuous-srgb-v2` against the core goal ("pick one seed color, generate two high-quality Light and Dark themes for it") exposed five structural issues:

1. **Fixed cool-blue ink contradicted neutrality**: `_readable_foreground()` still used legacy HLS with hardcoded `hue = 0.58`, tinting primary text and button labels cool slate-blue (`#1F2428` / `#DEE0E3`) even on pure grays, reds, and greens.
2. **Heavy light surfaces and murky outer frames**: Light-mode `surface` (`L=0.915`, `C <= 0.056`) and `background` (`L=0.840`) produced heavy tinted paper that clashed with Chrome's crisp native Material You light surfaces.
3. **Imbalanced accent lightness and over-capped chroma**: Hard-capping accent chroma at `0.17` turned pure red salmon-pink and dulled saturated greens, while darker seeds such as CSS standard green (`#008000`) stayed dim in Dark Mode.
4. **Same-hue semantic collisions**: Static semantic text hues collided with `accent_text` on green/red/blue seeds (`deltaE ≈ 0.06` between `accent_text` and `success_text` on green).
5. **Slow grid search and mixed HLS/OKLCH paths**: Nested `85 × 6` enumeration took ~`103 ms` per dual-mode seed and mixed HLS helpers into an OKLCH generator.

## Decision

Rebuild `one_tone.palette` from first principles as a unified pure-OKLCH engine (**OKLCH Tonal Ramp v3**, `oklch-tonal-ramp-v3`):

1. **Modern tinted tonal surface ramp with crisp elevation contrast (aligned with Material 3 / Fluent 2 / Chrome)**:
   - Light mode pairs an airy tinted surface with strong structural definition: `background` (`L=0.885`) → `surface_subtle` (`L=0.922`) → `surface` (`L=0.956`, `C <= 0.014`) → `surface_raised` (`L=0.990`), avoiding both murky borders and washed-out panels while lifting `border` (`>= 1.75:1`) and `selection_background` (`>= 1.85:1`).
   - Dark mode uses deep, crisp tinted charcoal surfaces: `background` (`L=0.145`) → `surface_subtle` (`L=0.178`) → `surface` (`L=0.210`, `C <= 0.018`) → `surface_raised` (`L=0.255`), paired with sharper primary ink (`start_l=0.97` dark / `0.14` light), `muted_foreground` (`>= 6.0:1`), and semantic/accent text (`>= 5.2:1`).
2. **Mode-adaptive accent with natural chroma preservation**:
   - Raise the accent chroma ceiling to `min(0.23, tint * 1.05)` (smoothly gamut-mapped into sRGB) so saturated primaries retain their true identity while low-chroma and neutral seeds smoothly taper to pure neutral gray (`C = 0`).
   - Light-mode accents map smoothly into a rich range (`start_l ∈ [0.44, 0.55]`) favoring crisp light button labels (`>= 4.5:1`); dark-mode accents smoothly lift into a luminous range (`start_l ∈ [0.67, 0.78]`) paired with dark ink, eliminating dim accents on dark seeds like `#008000`.
3. **Pure OKLCH inks and binary-search solving**: Remove `colorsys` / HLS completely. All foreground, button, selection, border, and semantic inks solve in OKLCH via binary search—strictly neutral (`C = 0`) for black/gray/white seeds, subtly harmonized (`C <= 0.008`) for chromatic seeds—reducing dual-mode generation time to ~`1–2 ms`.
4. **Harmonized semantic hues with smooth same-family disambiguation**: Keep red/amber/green/cyan/blue/purple semantic conventions intact; when a semantic hue falls within `0.07` (~`25°`) of the seed hue, apply a continuous micro-nudge (`<= 15°`, staying inside the same semantic family) plus slight lightness separation so `accent_text` and colliding semantic text remain clearly distinguishable without discontinuities.
5. **Policy revision and standard green example**: Bump `APPEARANCE_POLICY["revision"]` to `2026-12-23.v23` (`palette_algorithm = "oklch-tonal-ramp-v3-crisp"`), requiring a fresh `Preview` for older Plans; switch the default green example color in user-facing docs and Skill examples to CSS standard green `#008000`.

## Consequences

- All 1,331 RGB grid samples and 27 RGB cube corners pass contrast, mode coherence, and VS Code diff/focus-border checks, with adjacent-seed continuity max jump dropping to ~`0.011`.
- Modern surface tones align far more closely with Chrome Material You and modern GitHub Copilot presets across the color wheel.
- Older `2026-12-23.v21` and earlier Plans are rejected on `apply` and must be recreated via `preview`; existing Transaction Rollbacks remain independent.
