import colorsys

import pytest

from one_tone.adapters.windows import _shell_accent
from one_tone.palette import (
    MODE_ACCENT_HUE_TOLERANCE,
    _oklab_delta_e,
    _oklch_components,
    contrast_ratio,
    generate_mode_palettes,
    generate_palette,
    mode_independent_inactive_titlebar,
    mode_independent_surface,
    parse_hex_color,
    relative_luminance,
    validate_mode_coherence,
    validate_palette,
)
from one_tone.plan import create_plan


def _hue(color: str) -> float:
    red, green, blue = parse_hex_color(color)
    return colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)[0]


def _circular_hue_distance(first: str, second: str) -> float:
    distance = abs(_hue(first) - _hue(second))
    return min(distance, 1 - distance)


def _oklch_hue_distance(first: str, second: str) -> float:
    distance = abs(_oklch_components(first)[2] - _oklch_components(second)[2])
    return min(distance, 1 - distance)


def test_parse_hex_color_normalizes_three_and_six_digit_values():
    assert parse_hex_color("#abc") == (170, 187, 204)
    assert parse_hex_color("7C3AED") == (124, 58, 237)


def test_parse_hex_color_rejects_invalid_value():
    with pytest.raises(ValueError, match="HEX"):
        parse_hex_color("purple")


def test_generate_palette_contains_required_semantic_colors_and_passes_contrast():
    palette = generate_palette("#7C3AED")

    assert {"accent_text", "error_text", "warning_text", "success_text", "surface_subtle",
            "surface_raised", "info_text", "purple_text", "cyan_text"} <= set(palette)
    assert validate_palette(palette) == []
    assert palette["surface"] != "#7C3AED"
    assert contrast_ratio(palette["background_foreground"], palette["background"]) >= 7
    assert contrast_ratio(palette["foreground"], palette["surface"]) >= 4.5
    assert contrast_ratio(palette["muted_foreground"], palette["surface"]) >= 4.5
    assert contrast_ratio(palette["accent_foreground"], palette["accent"]) >= 4.5
    assert contrast_ratio(palette["accent_text"], palette["surface"]) >= 4.5
    assert contrast_ratio(palette["error_text"], palette["surface"]) >= 4.5
    assert contrast_ratio(palette["warning_text"], palette["surface"]) >= 4.5
    assert contrast_ratio(palette["success_text"], palette["surface"]) >= 4.5
    assert contrast_ratio(palette["selection_foreground"], palette["selection_background"]) >= 4.5


def test_palette_validation_reports_contrast_failure():
    palette = generate_palette("#7C3AED")
    palette["foreground"] = palette["background"]

    palette["background_foreground"] = palette["background"]

    assert "background_foreground/background" in validate_palette(palette)[0]


def test_green_seed_tints_background_and_surface():
    palette = generate_palette("#00A86B")

    assert palette["background"] != "#111318"
    assert palette["surface"] != "#00A86B"
    assert contrast_ratio(palette["foreground"], palette["surface"]) >= 4.5
    assert palette["foreground"] not in {"#000000", "#FFFFFF"}
    assert contrast_ratio(palette["accent_text"], palette["surface"]) >= 4.5
    assert int(palette["background"][3:5], 16) > int(palette["background"][5:7], 16)


def test_default_palette_uses_the_canonical_dark_variant_and_keeps_accent_hue():
    palette = generate_palette("#7C3AED")

    assert palette == generate_mode_palettes("#7C3AED")["dark"]
    assert _oklch_hue_distance("#7C3AED", palette["accent"]) <= 0.04


def test_default_palette_enforces_dense_primary_text_contrast():
    palette = generate_palette("#10B981")

    ratio = contrast_ratio(palette["foreground"], palette["surface"])
    assert ratio >= 7


def test_light_dense_primary_text_is_opaque_neutral_and_7_to_1():
    for seed in ("#10B981", "#FFD700"):
        palette = generate_palette(seed, "light")
        red, green, blue = parse_hex_color(palette["foreground"])

        assert max(red, green, blue) - min(red, green, blue) <= 16
        assert contrast_ratio(palette["foreground"], palette["surface"]) >= 7
        assert validate_palette(palette, mode="light") == []


def test_prediction_foreground_is_readable_and_perceptually_distinct():
    for seed in ("#10B981", "#FFD700", "#FF0000", "#FAFAFA"):
        for mode in ("light", "dark"):
            palette = generate_palette(seed, mode)
            assert validate_palette(palette, mode=mode) == []
            invalid = dict(palette)
            invalid["prediction_foreground"] = palette["foreground"]
            assert any("distance" in error for error in validate_palette(invalid, mode=mode))
            invalid["prediction_foreground"] = "not-a-color"
            assert any("prediction_foreground" in error for error in validate_palette(invalid, mode=mode))


def test_prediction_foreground_is_seed_derived_and_visibly_distinct_across_modes():
    predictions = []
    for seed in ("#10B981", "#FFD700", "#3B82F6", "#EF4444", "#8B5CF6", "#F97316"):
        light = generate_palette(seed, "light")
        dark = generate_palette(seed, "dark")
        predictions.extend((light["prediction_foreground"], dark["prediction_foreground"]))

        assert validate_palette(light, mode="light") == []
        assert validate_palette(dark, mode="dark") == []
        assert _circular_hue_distance(light["prediction_foreground"], dark["prediction_foreground"]) <= 0.08

    assert len(set(predictions)) >= 4


def test_prediction_foreground_avoids_semantic_text_colors():
    for seed in ("#10B981", "#FFD700", "#3B82F6", "#EF4444", "#8B5CF6", "#F97316"):
        for mode in ("light", "dark"):
            palette = generate_palette(seed, mode)
            assert validate_palette(palette, mode=mode) == []
            invalid = dict(palette)
            invalid["prediction_foreground"] = palette["accent_text"]
            assert any("semantic text color" in error for error in validate_palette(invalid, mode=mode))


def test_prediction_foreground_is_deterministic_and_stable_for_nearby_seeds():
    first = generate_palette("#10B981", "light")["prediction_foreground"]
    repeated = generate_palette("#10B981", "light")["prediction_foreground"]
    nearby = generate_palette("#10B982", "light")["prediction_foreground"]

    assert first == repeated
    assert _circular_hue_distance(first, nearby) <= 0.04


@pytest.mark.parametrize("seed", ("#608000", "#608003", "#6768DD"))
def test_mid_luminance_button_colors_allow_preview(seed):
    plan = create_plan(seed, ["windows", "terminal", "chrome"])

    for palette in plan.palettes.values():
        assert contrast_ratio(palette["accent_foreground"], palette["accent"]) >= 4.5
        assert contrast_ratio(palette["accent"], palette["surface"]) >= 3


def test_neutral_seed_perturbations_keep_prediction_colors_stable():
    reference = generate_mode_palettes("#808080")
    assert all(len(set(parse_hex_color(palette["prediction_foreground"]))) == 1 for palette in reference.values())
    for seed in ("#808081", "#808180", "#818080"):
        for mode, palette in generate_mode_palettes(seed).items():
            prediction = palette["prediction_foreground"]
            assert _oklab_delta_e(reference[mode]["prediction_foreground"], prediction) <= 0.015
            assert contrast_ratio(prediction, palette["surface"]) >= 4.5
            assert _oklab_delta_e(prediction, palette["foreground"]) >= 0.20


def test_explicit_modes_keep_seed_anchor_and_separate_tonal_surface_roles():
    for mode in ("light", "dark"):
        palette = generate_palette("#7C3AED", mode)
        assert palette["surface"] != "#7C3AED"
        assert len({palette["surface"], palette["surface_subtle"], palette["surface_raised"]}) == 3
        assert abs(_oklch_components(palette["surface_subtle"])[0] - _oklch_components(palette["surface"])[0]) >= 0.025
        assert abs(_oklch_components(palette["surface_raised"])[0] - _oklch_components(palette["surface"])[0]) >= 0.025


def test_zen_palette_preserves_status_hue_families_and_gentle_structural_borders():
    for seed in ("#22C55E", "#3B82F6", "#F59E0B", "#EF4444"):
        for mode in ("light", "dark"):
            palette = generate_palette(seed, mode)
            assert contrast_ratio(palette["foreground"], palette["surface"]) >= 7
            assert contrast_ratio(palette["accent"], palette["surface"]) >= 3
            assert contrast_ratio(palette["border"], palette["surface"]) >= 1.25
            assert contrast_ratio(palette["selection_background"], palette["surface"]) >= 1.35
            assert contrast_ratio(palette["selection_foreground"], palette["selection_background"]) >= 4.5
            for role in ("error_text", "warning_text", "success_text", "info_text", "purple_text", "cyan_text"):
                assert contrast_ratio(palette[role], palette["surface"]) >= 4.5
            for role, hue in {"error_text": 0.07, "warning_text": 0.195, "success_text": 0.405}.items():
                actual_hue = _oklch_components(palette[role])[2]
                assert min(abs(actual_hue - hue), 1 - abs(actual_hue - hue)) <= 0.06
            assert 0.025 <= _oklch_components(palette["surface"])[1] <= 0.055


def test_explicit_modes_preserve_coherent_tones_and_accent_identity():
    light = generate_palette("#7C3AED", "light")
    dark = generate_palette("#7C3AED", "dark")

    assert relative_luminance(light["surface"]) < 0.96
    assert relative_luminance(light["surface_raised"]) < 0.995
    assert relative_luminance(light["surface"]) > 0.75
    assert relative_luminance(dark["surface_subtle"]) > 0.002
    assert _circular_hue_distance(light["accent"], dark["accent"]) <= 0.04
    assert _oklch_hue_distance("#7C3AED", light["accent_text"]) <= 0.05
    assert _oklch_hue_distance("#7C3AED", dark["accent_text"]) <= 0.05
    assert validate_mode_coherence("#7C3AED", {"light": light, "dark": dark}) == []


def test_explicit_modes_keep_large_area_roles_within_coherence_lightness_limit():
    for seed in ("#7C3AED", "#00A86B", "#FF0000", "#FAFAFA"):
        light = generate_palette(seed, "light")
        dark = generate_palette(seed, "dark")
        for role in ("background", "surface_subtle", "surface", "surface_raised"):
            lightness_delta = abs(_oklch_components(light[role])[0] - _oklch_components(dark[role])[0])
            assert lightness_delta <= 0.75


def test_validate_mode_coherence_rejects_large_cross_mode_tone_delta():
    light = generate_palette("#7C3AED", "light")
    dark = generate_palette("#7C3AED", "dark")
    light["background"] = "#FAFAFA"
    dark["background"] = "#050505"

    errors = validate_mode_coherence("#7C3AED", {"light": light, "dark": dark})

    assert any("lightness" in error for error in errors)


def test_explicit_modes_validate_coherence_for_representative_seed_colors():
    for seed in ("#FF0000", "#00A86B", "#00FFFF", "#010101", "#FAFAFA"):
        palettes = {mode: generate_palette(seed, mode) for mode in ("light", "dark")}
        assert validate_mode_coherence(seed, palettes) == []


def test_saturated_hue_sweep_creates_coherent_plans():
    for index, seed in enumerate((
        "#E63939", "#E67A17", "#E6A117", "#C9E617", "#52E617", "#17E68A",
        "#17C7E6", "#1768E6", "#6B17E6", "#C217E6", "#E61796",
    )):
        plan = create_plan(seed, ["trae"], plan_id=f"plan-hue-sweep-{index:03d}")

        assert validate_mode_coherence(seed, plan.palettes) == []
        for palette in plan.palettes.values():
            for role in ("accent", "border", "selection_background"):
                assert _oklch_hue_distance(seed, palette[role]) <= 0.04


def test_extreme_seed_colors_keep_tonal_surfaces_and_readable_interactions():
    for seed in ("#FF0000", "#FFFF00", "#00FFFF", "#800080", "#010101", "#FAFAFA"):
        for mode in ("light", "dark"):
            palette = generate_palette(seed, mode)
            assert palette["surface"] != seed
            assert all(palette[role] not in {"#000000", "#FFFFFF"} for role in (
                "background", "surface", "surface_subtle", "surface_raised", "accent", "border",
                "selection_background",
            ))
            assert contrast_ratio(palette["accent"], palette["surface"]) >= 3
            assert validate_palette(palette) == []


def test_muted_foreground_light_accent_and_ansi_roles_are_distinct():
    from one_tone.palette import _oklab_delta_e

    for mode in ("light", "dark"):
        palette = generate_palette("#22C55E", mode)
        assert _oklab_delta_e(palette["muted_foreground"], palette["foreground"]) >= 0.12
        assert contrast_ratio(palette["muted_foreground"], palette["surface"]) >= 4.5
        assert len({palette["error_text"], palette["warning_text"], palette["success_text"], palette["info_text"], palette["purple_text"], palette["cyan_text"]}) == 6
        for role in ("info_text", "purple_text", "cyan_text"):
            assert contrast_ratio(palette[role], palette["surface"]) >= 4.5
    light = generate_palette("#22C55E", "light")
    assert _oklch_components(light["accent"])[1] >= 0.10


def test_mode_independent_surfaces_preserve_hue_contrast_and_separation():
    seeds = (
        "#22C55E", "#39FF14", "#FACC15", "#EF4444", "#3B82F6",
        "#7C3AED", "#005436", "#000000", "#FFFFFF", "#808080",
    )
    for seed in seeds:
        backdrop = mode_independent_surface(seed)
        shell_accent = _shell_accent(seed)
        inactive = mode_independent_inactive_titlebar(seed, shell_accent=shell_accent)

        assert backdrop not in {"#000000", "#FFFFFF"}
        assert inactive not in {"#000000", "#FFFFFF"}
        assert inactive != backdrop
        assert contrast_ratio(backdrop, "#FFFFFF") >= 4.5
        assert contrast_ratio(inactive, "#FFFFFF") >= 4.5

        seed_chroma = _oklch_components(seed)[1]
        backdrop_l, backdrop_c, _ = _oklch_components(backdrop)
        inactive_l, inactive_c, _ = _oklch_components(inactive)
        assert backdrop_c <= 0.045
        assert inactive_c <= 0.045
        if seed_chroma < 0.035:
            assert backdrop_c <= 0.012
            assert inactive_c <= 0.012
        else:
            assert _oklch_hue_distance(seed, backdrop) <= MODE_ACCENT_HUE_TOLERANCE
            if inactive_c > 0.005:
                assert _oklch_hue_distance(seed, inactive) <= MODE_ACCENT_HUE_TOLERANCE

        assert abs(inactive_l - backdrop_l) >= 0.06
        assert _oklab_delta_e(inactive, shell_accent) >= 0.06


def test_inactive_titlebar_stays_darker_when_the_seed_changes_slightly():
    results = []
    for seed in ("#385050", "#395050"):
        wallpaper = mode_independent_surface(seed)
        accent = _shell_accent(seed)
        inactive = mode_independent_inactive_titlebar(seed, shell_accent=accent)
        assert _oklch_components(wallpaper)[0] - _oklch_components(inactive)[0] >= 0.06
        assert _oklab_delta_e(inactive, accent) >= 0.06
        assert contrast_ratio(inactive, "#FFFFFF") >= 4.5
        results.append(inactive)
    assert _oklab_delta_e(*results) <= 0.025


def test_theme_roles_do_not_amplify_neutral_seed_noise():
    from one_tone.palette import _oklab_delta_e

    roles = ("background", "surface", "surface_subtle", "surface_raised",
             "accent", "accent_text", "selection_background", "border")
    for anchor in ("#000000", "#808080", "#FFFFFF"):
        for palette in generate_mode_palettes(anchor).values():
            assert all(len(set(bytes.fromhex(palette[role][1:]))) == 1 for role in (
                *roles, "foreground", "background_foreground", "muted_foreground",
                "accent_foreground", "selection_foreground", "prediction_foreground",
            ))
    base = generate_mode_palettes("#808080")
    for seed in ("#818080", "#808180", "#808081", "#7F8080", "#807F80", "#80807F"):
        palettes = generate_mode_palettes(seed)
        for mode in base:
            for role in roles:
                assert _oklab_delta_e(base[mode][role], palettes[mode][role]) <= 0.015


@pytest.mark.parametrize("hue", range(0, 360, 30))
def test_adjacent_seed_updates_are_continuous_across_hues(hue):
    from one_tone.palette import _oklab_delta_e, _oklch_color

    seeds = [_oklch_color(hue / 360, 0.60, c) for c in (0.031, 0.04)]
    first, second = map(generate_mode_palettes, seeds)
    for mode in first:
        for role in ("accent", "accent_text", "surface", "selection_background", "border"):
            assert _oklab_delta_e(first[mode][role], second[mode][role]) < 0.055
        for seed, palette in zip(seeds, (first[mode], second[mode])):
            assert _oklch_hue_distance(seed, palette["accent_text"]) < 0.045
            assert contrast_ratio(palette["accent_text"], palette["surface"]) >= 4.5


@pytest.mark.parametrize("seed", ("#000000", "#FFFF00", "#8A7A6A", "#0000FF", "#00FF00"))
def test_editor_roles_use_actual_adjacent_backgrounds(seed):
    from one_tone.field_mappings import _INTERACTIVE_BORDER_BACKGROUNDS, vscode_theme_colors

    for mode, palette in generate_mode_palettes(seed).items():
        colors = vscode_theme_colors(palette, mode)
        assert colors["editor.background"] != colors["sideBar.background"]
        for field, references in _INTERACTIVE_BORDER_BACKGROUNDS.items():
            for reference in references:
                background = colors.get(reference) or (
                    palette["surface_subtle"] if reference == "sidebar_surface" else palette[reference]
                )
                assert contrast_ratio(colors[field], background) >= 3


@pytest.mark.parametrize("seed", (
    "#%02X%02X%02X" % (red, green, blue)
    for red in (0, 128, 255) for green in (0, 128, 255) for blue in (0, 128, 255)
))
def test_rgb_cube_preserves_both_modes_and_editor_mapping(seed):
    from one_tone.field_mappings import vscode_theme_colors

    palettes = generate_mode_palettes(seed)
    assert not validate_mode_coherence(seed, palettes)
    for mode, palette in palettes.items():
        colors = vscode_theme_colors(palette, mode)
        assert contrast_ratio(colors["editor.foreground"], colors["editor.background"]) >= 7
        assert contrast_ratio(colors["focusBorder"], colors["editor.background"]) >= 3


def test_oklch_tonal_ramp_v4_standard_green_and_saturated_primaries():
    green = generate_mode_palettes("#008000")
    assert validate_mode_coherence("#008000", green) == []
    # Light mode: visibly green tinted surface (no washed-out cool gray) + rich accent with light ink
    light_l, light_c, _ = _oklch_components(green["light"]["surface"])
    assert 0.91 <= light_l <= 0.945
    assert light_c >= 0.032
    assert relative_luminance(green["light"]["accent_foreground"]) > 0.80
    assert contrast_ratio(green["light"]["accent_foreground"], green["light"]["accent"]) >= 4.5
    # Dark mode: forest-green surface lifted clear of near-black + moderately lifted non-neon accent
    dark_l, dark_c, _ = _oklch_components(green["dark"]["surface"])
    assert 0.245 <= dark_l <= 0.285
    assert dark_c >= 0.035
    dark_accent_l = _oklch_components(green["dark"]["accent"])[0]
    assert 0.58 <= dark_accent_l <= 0.68
    assert dark_accent_l > _oklch_components(green["light"]["accent"])[0] + 0.08
    # Structural & secondary contrast floors + success stays pure green (<= 150 deg, no cyan/teal drift)
    for mode in ("light", "dark"):
        assert contrast_ratio(green[mode]["muted_foreground"], green[mode]["surface"]) >= 5.5
        assert contrast_ratio(green[mode]["border"], green[mode]["surface"]) >= 1.55
        assert contrast_ratio(green[mode]["selection_background"], green[mode]["surface"]) >= 1.75
        assert _oklch_components(green[mode]["success"])[2] * 360 <= 150.0
        assert _oklch_components(green[mode]["success_text"])[2] * 360 <= 150.0
        assert _oklab_delta_e(green[mode]["accent_text"], green[mode]["success_text"]) >= 0.06
    # Pure red preserves natural vivid chroma instead of dull salmon
    red_light = generate_palette("#FF0000", "light")
    assert _oklch_components(red_light["accent"])[1] >= 0.19


def test_semantic_colors_are_continuous_across_hue_center():
    from one_tone.palette import _oklab_delta_e, generate_mode_palettes

    left, right = map(generate_mode_palettes, ("#FF002A", "#FF002B"))
    for mode in ("light", "dark"):
        for role in ("error", "error_text"):
            assert _oklab_delta_e(left[mode][role], right[mode][role]) < 0.01
