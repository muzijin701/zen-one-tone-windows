# ADR 0029: Pure OKLCH Visibly Tinted Tonal Ramp Dual-Mode Palette Engine

[简体中文](0029-oklch-tonal-ramp-dual-mode-palette.md)

## Status

Accepted (2026-12-23). Supersedes the legacy implementation details in [ADR 0004](0004-appearance-safe-palette.en.md), [ADR 0015](0015-windows-custom-mode-taskbar-zen-palette-and-adaptive-terminal.en.md), and [ADR 0027](0027-continuous-seed-color-palette.en.md) regarding fixed cool-blue HLS foreground ink (`hue=0.58`), hard `0.17` accent chroma capping, and slow nested grid enumeration. Preserves `continuous-srgb-v2`'s unmistakable themed surface identity, full-sRGB continuity, shared Light/Dark seed identity, strict contrast floors (`7:1` body, `4.5:1` semantic/functional text, `3:1` interactive boundaries), and independent historical Rollback.

## Context

`continuous-srgb-v2` (`v20`) delivered clear, recognizable Light and Dark themed surfaces (such as visibly green Light and deep forest-green Dark surfaces for `#008000`), but left four structural issues:

1. **Fixed cool-blue ink contradicted neutrality**: `_readable_foreground()` still used legacy HLS with hardcoded `hue = 0.58`, tinting primary text and button labels cool slate-blue (`#1F2428` / `#DEE0E3`) even on pure grays, reds, and greens.
2. **Over-capped accent chroma and dim dark accents**: Hard-capping accent chroma at `0.17` turned pure red salmon-pink, while darker seeds such as CSS standard green (`#008000`) stayed somewhat dim in Dark Mode without a gentle lightness lift.
3. **Slow grid search and mixed HLS/OKLCH paths**: Nested `85 × 6` enumeration took ~`103 ms` per dual-mode seed and mixed HLS helpers into an OKLCH generator.
4. **Over-desaturated early trials (`v22`/`v23`) regressed desktop appearance**: Cutting Light surface chroma to `C <= 0.014` and pushing Dark surfaces down to `L = 0.145–0.210, C <= 0.018` made `#008000` read as cool mint/cyan-gray in Light Mode and nearly pitch-black in Dark Mode (even causing GitHub Copilot's OKLab matcher to pick the neutral black preset `Noir Essence`); pushing green `success` disambiguation past `150°` (`157.4°`) compounded the cyan/teal cast.

## Decision

Rebuild `one_tone.palette` as a unified pure-OKLCH engine (**OKLCH Tonal Ramp v4**, `oklch-tonal-ramp-v4-tinted`) that preserves `v20`'s unmistakable themed surfaces while fixing its ink, accent, and performance flaws:

1. **Visibly tinted Light and Dark tonal surface ramps (avoiding cool washed-out light and near-black dark)**:
   - Light mode: `background` (`L=0.860, C <= 0.048`) → `surface_subtle` (`L=0.895, C <= 0.045`) → `surface` (`L=0.930, C <= 0.040`) → `surface_raised` (`L=0.965, C <= 0.032`), slightly cleaner than `v20` while keeping unmistakable theme color identity, paired with crisp `border` (`>= 1.55:1`) and `selection_background` (`>= 1.75:1`).
   - Dark mode: `background` (`L=0.200, C <= 0.044`) → `surface_subtle` (`L=0.230, C <= 0.045`) → `surface` (`L=0.265, C <= 0.044`) → `surface_raised` (`L=0.310, C <= 0.044`), restoring `MODE_DARK_SURFACE_MIN_LUMINANCE = 0.005` so dark surfaces stay rich and clearly tinted rather than near-black.
2. **Natural chroma with moderately lifted, non-neon dark accents**:
   - Raise the accent chroma ceiling to `min(0.22, tint * 1.05)` (smoothly gamut-mapped into sRGB) so saturated primaries retain their true identity while neutral seeds taper smoothly to `C = 0`.
   - Light-mode accents map into a rich range (`start_l ∈ [0.44, 0.54]`) favoring crisp light button labels (`>= 4.5:1`); dark-mode accents gently lift to a natural range (`start_l ∈ [0.58, 0.66]`, e.g. `#389F33` for `#008000`) achieving `>= 3.5:1` without turning neon.
3. **Pure OKLCH inks and binary-search solving**: Remove `colorsys` / HLS completely. All foreground, button, selection, border, and semantic inks solve in OKLCH via binary search—strictly neutral (`C = 0`) for black/gray/white seeds, subtly harmonized (`C <= 0.006`) for chromatic seeds—reducing dual-mode generation time to ~`1–2 ms`.
4. **Harmonized semantic hues without green-to-cyan drift**: Keep red/amber/green/cyan/blue/purple semantic conventions intact; clamp `success` / `success_text` strictly within pure green (`H <= 149.4°`, never drifting into `> 150°` teal/cyan) and separate it from `accent_text` via lightness and chroma.
5. **Policy revision and standard green example**: Bump `APPEARANCE_POLICY["revision"]` to `2026-12-23.v24` (`palette_algorithm = "oklch-tonal-ramp-v4-tinted"`), requiring a fresh `Preview` for older Plans; switch the default green example color in user-facing docs and Skill examples to CSS standard green `#008000`.

## Consequences

- All 1,331 RGB grid samples and 27 RGB cube corners pass contrast, mode coherence, and VS Code diff/focus-border checks; `#008000` yields a clean true-green Light surface (`#D9EFD7`), a deep forest-green Dark surface (`#182B16`), pure-green `success` (`H ≈ 149°`), and matches GitHub Copilot's green-leaning `Gruvbox Material` preset rather than `Noir Essence`.
- Hue-angle coherence assertions ignore sub-`0.008` chroma tonal surfaces where 8-bit RGB rounding introduces meaningless hue quantization noise.
- Older `2026-12-23.v23` and earlier Plans are rejected on `apply` and must be recreated via `preview`; existing Transaction Rollbacks remain independent.
