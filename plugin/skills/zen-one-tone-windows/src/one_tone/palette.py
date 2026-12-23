from __future__ import annotations

import math
from collections.abc import Mapping

REQUIRED_KEYS = (
    "background",
    "background_foreground",
    "surface",
    "foreground",
    "muted_foreground",
    "accent",
    "accent_text",
    "accent_foreground",
    "selection_background",
    "selection_foreground",
    "border",
    "error",
    "error_text",
    "warning",
    "warning_text",
    "success",
    "success_text",
)

_CONTRAST_PAIRS = (
    ("background_foreground", "background", 7),
    ("foreground", "surface", 4.5),
    ("muted_foreground", "surface", 4.5),
    ("prediction_foreground", "surface", 4.5),
    ("accent_text", "surface", 4.5),
    ("error_text", "surface", 4.5),
    ("warning_text", "surface", 4.5),
    ("success_text", "surface", 4.5),
    ("accent_foreground", "accent", 4.5),
    ("selection_foreground", "selection_background", 4.5),
)

REGION_SEPARATION_PAIRS = (
    ("surface_subtle", "surface", 0.025),
    ("surface_raised", "surface", 0.022),
    ("surface", "background", 0.05),
)

INTERACTIVE_SEPARATION_PAIRS = (
    ("accent", "surface", 3),
)

STRUCTURAL_SEPARATION_PAIRS = (
    ("border", "surface", 1.25),
    ("selection_background", "surface", 1.35),
)

MODE_ACCENT_HUE_TOLERANCE = 0.04
MODE_ACCENT_MIN_LIGHTNESS = 0.08
MODE_ACCENT_MAX_LIGHTNESS = 0.92
MODE_ACCENT_LIGHTNESS_DELTA = 0.55
MODE_TONAL_LIGHTNESS_DELTA = 0.75
MODE_LIGHT_SURFACE_MAX_LUMINANCE = 0.995
MODE_DARK_SURFACE_MIN_LUMINANCE = 0.005
PREDICTION_MIN_CONTRAST = 4.5
PREDICTION_MIN_DISTANCE = 0.20
PREDICTION_MAX_CHROMA = 0.14
PREDICTION_MIN_SEMANTIC_DISTANCE = 0.035

_SEMANTIC_HUE_SPECS: tuple[tuple[str, float, float], ...] = (
    ("error_text", 0.070, 0.16),
    ("warning_text", 0.195, 0.14),
    ("success_text", 0.405, 0.15),
    ("cyan_text", 0.555, 0.12),
    ("info_text", 0.700, 0.15),
    ("purple_text", 0.835, 0.15),
)


def parse_hex_color(value: str) -> tuple[int, int, int]:
    if not isinstance(value, str):
        raise ValueError("HEX color must be a string")
    normalized = value.strip().removeprefix("#")
    if len(normalized) == 3:
        normalized = "".join(char * 2 for char in normalized)
    if len(normalized) != 6 or any(char not in "0123456789abcdefABCDEF" for char in normalized):
        raise ValueError(f"Invalid HEX color: {value!r}")
    return tuple(int(normalized[index:index + 2], 16) for index in (0, 2, 4))


def _to_hex(rgb: tuple[int, int, int]) -> str:
    return "#" + "".join(f"{max(0, min(255, channel)):02X}" for channel in rgb)


def _srgb_to_linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _linear_to_srgb(channel: float) -> float:
    return 12.92 * channel if channel <= 0.0031308 else 1.055 * (max(0.0, channel) ** (1 / 2.4)) - 0.055


def _cbrt(value: float) -> float:
    return math.copysign(abs(value) ** (1 / 3), value)


def _oklch_components(color: str) -> tuple[float, float, float]:
    red, green, blue = (_srgb_to_linear(channel / 255) for channel in parse_hex_color(color))
    l = _cbrt(0.4122214708 * red + 0.5363325363 * green + 0.0514459929 * blue)
    m = _cbrt(0.2119034982 * red + 0.6806995451 * green + 0.1073969566 * blue)
    s = _cbrt(0.0883024619 * red + 0.2817188376 * green + 0.6299787005 * blue)
    lightness = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    b = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return lightness, math.hypot(a, b), math.atan2(b, a) / (2 * math.pi) % 1


def _oklab_components(color: str) -> tuple[float, float, float]:
    lightness, chroma, hue = _oklch_components(color)
    angle = hue * 2 * math.pi
    return lightness, chroma * math.cos(angle), chroma * math.sin(angle)


def _oklab_delta_e(first: str, second: str) -> float:
    return math.dist(_oklab_components(first), _oklab_components(second))


def _oklch_color(hue: float, lightness: float, chroma: float) -> str:
    angle = hue * 2 * math.pi
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    def linear_rgb(candidate_chroma: float) -> tuple[float, float, float]:
        a = candidate_chroma * cos_a
        b = candidate_chroma * sin_a
        l = lightness + 0.3963377774 * a + 0.2158037573 * b
        m = lightness - 0.1055613458 * a - 0.0638541728 * b
        s = lightness - 0.0894841775 * a - 1.2914855480 * b
        l, m, s = l**3, m**3, s**3
        return (
            4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
        )

    target_chroma = max(0.0, chroma)
    rgb = linear_rgb(target_chroma)
    if not all(0.0 <= channel <= 1.0 for channel in rgb):
        lower, upper = 0.0, target_chroma
        rgb = linear_rgb(lower)
        for _ in range(16):
            candidate = (lower + upper) / 2
            candidate_rgb = linear_rgb(candidate)
            if all(0.0 <= channel <= 1.0 for channel in candidate_rgb):
                lower = candidate
                rgb = candidate_rgb
            else:
                upper = candidate
    return _to_hex(tuple(
        round(max(0.0, min(1.0, _linear_to_srgb(channel))) * 255)
        for channel in rgb
    ))


def _blend(first: str, second: str, second_weight: float) -> str:
    first_rgb = parse_hex_color(first)
    second_rgb = parse_hex_color(second)
    return _to_hex(
        tuple(
            round(left * (1 - second_weight) + right * second_weight)
            for left, right in zip(first_rgb, second_rgb)
        )
    )


def _channel_luminance(channel: int) -> float:
    value = channel / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def relative_luminance(color: str) -> float:
    red, green, blue = parse_hex_color(color)
    return (
        0.2126 * _channel_luminance(red)
        + 0.7152 * _channel_luminance(green)
        + 0.0722 * _channel_luminance(blue)
    )


def contrast_ratio(foreground: str, background: str) -> float:
    first = relative_luminance(foreground)
    second = relative_luminance(background)
    return (max(first, second) + 0.05) / (min(first, second) + 0.05)


def _circular_hue_distance(first: float, second: float) -> float:
    distance = abs(first - second)
    return min(distance, 1 - distance)


def _signed_hue_delta(target: float, source: float) -> float:
    return (target - source + 0.5) % 1.0 - 0.5


def _seed_tint(chroma: float) -> float:
    """Smoothly taper near-neutral chroma to zero without hard cutoffs or jumps."""
    return chroma * chroma / (chroma + 0.012)


def _solve_lightness_for_contrast(
    hue: float,
    chroma: float,
    background: str,
    minimum_ratio: float,
    *,
    start_l: float,
    darken: bool,
    low: float = 0.04,
    high: float = 0.99,
) -> str:
    """Binary-search OKLCH lightness from start_l toward dark/light to satisfy minimum_ratio."""
    clamped_start = max(low, min(high, start_l))
    initial = _oklch_color(hue, clamped_start, chroma)
    if initial not in {"#000000", "#FFFFFF"} and contrast_ratio(initial, background) >= minimum_ratio:
        return initial
    if darken:
        lo, hi = low, clamped_start
        best = _oklch_color(hue, lo, chroma)
        for _ in range(14):
            mid = (lo + hi) / 2
            candidate = _oklch_color(hue, mid, chroma)
            if candidate not in {"#000000", "#FFFFFF"} and contrast_ratio(candidate, background) >= minimum_ratio:
                best = candidate
                lo = mid
            else:
                hi = mid
        return best
    lo, hi = clamped_start, high
    best = _oklch_color(hue, hi, chroma)
    for _ in range(14):
        mid = (lo + hi) / 2
        candidate = _oklch_color(hue, mid, chroma)
        if candidate not in {"#000000", "#FFFFFF"} and contrast_ratio(candidate, background) >= minimum_ratio:
            best = candidate
            hi = mid
        else:
            lo = mid
    return best


def _oklch_readable_foreground(
    background: str,
    minimum_ratio: float,
    hue: float,
    chroma: float,
    *,
    prefer_light: bool | None = None,
    light_start: float = 0.96,
    dark_start: float = 0.20,
) -> str:
    """Pick a pure-OKLCH readable ink on background (strictly neutral when chroma == 0)."""
    dark_candidate = _solve_lightness_for_contrast(
        hue, chroma, background, minimum_ratio,
        start_l=dark_start, darken=True, low=0.04, high=0.45,
    )
    light_candidate = _solve_lightness_for_contrast(
        hue, chroma, background, minimum_ratio,
        start_l=light_start, darken=False, low=0.65, high=0.992,
    )
    dark_ratio = contrast_ratio(dark_candidate, background)
    light_ratio = contrast_ratio(light_candidate, background)
    if prefer_light is True and light_ratio >= minimum_ratio:
        return light_candidate
    if prefer_light is False and dark_ratio >= minimum_ratio:
        return dark_candidate
    if light_ratio >= minimum_ratio and dark_ratio >= minimum_ratio:
        return dark_candidate if relative_luminance(background) > 0.179 else light_candidate
    if light_ratio >= minimum_ratio:
        return light_candidate
    if dark_ratio >= minimum_ratio:
        return dark_candidate
    for endpoint in ("#060606", "#FAFAFA", "#010101", "#FEFEFE"):
        if contrast_ratio(endpoint, background) >= minimum_ratio:
            return endpoint
    return light_candidate if light_ratio >= dark_ratio else dark_candidate


def readable_text(color: str, background: str, minimum_ratio: float = 4.5) -> str:
    """Keep color when readable; otherwise adjust lightness in OKLCH to meet minimum_ratio."""
    if contrast_ratio(color, background) >= minimum_ratio:
        return color
    lightness, chroma, hue = _oklch_components(color)
    if minimum_ratio >= 7:
        result = _oklch_readable_foreground(background, minimum_ratio, hue, min(0.008, chroma))
    else:
        prefer_light = relative_luminance(background) <= 0.179
        result = _solve_lightness_for_contrast(
            hue, chroma, background, minimum_ratio,
            start_l=lightness, darken=not prefer_light, low=0.04, high=0.985,
        )
        if contrast_ratio(result, background) < minimum_ratio:
            result = _oklch_readable_foreground(background, minimum_ratio, hue, min(0.012, chroma))
    if contrast_ratio(result, background) < minimum_ratio:
        raise ValueError("No readable text color for the managed background")
    return result


def readable_color_on(
    color: str, backgrounds: tuple[str, ...], minimum_ratio: float,
) -> str:
    """Preserve a mapped role if readable; otherwise solve all its backgrounds together in OKLCH."""
    def passes(candidate: str) -> bool:
        return all(contrast_ratio(candidate, background) >= minimum_ratio for background in backgrounds)

    if passes(color):
        return color
    lightness, chroma, hue = _oklch_components(color)
    origin = round(lightness * 200)
    for distance in range(200):
        for step in dict.fromkeys((origin - distance, origin + distance)):
            if 2 <= step <= 198:
                candidate = _oklch_color(hue, step / 200, chroma)
                if candidate not in {"#000000", "#FFFFFF"} and passes(candidate):
                    return candidate
    for endpoint in ("#060606", "#FAFAFA", "#010101", "#FEFEFE"):
        if passes(endpoint):
            return endpoint
    raise ValueError("No color satisfies the contrast requirements on all managed backgrounds")


def _disambiguate_semantic_hue(
    role: str, semantic_hue: float, seed_hue: float, tint: float, max_shift: float = 0.042
) -> float:
    """Continuously nudge a semantic hue within its own family without pushing green into cyan."""
    delta = _signed_hue_delta(semantic_hue, seed_hue)
    distance = abs(delta)
    radius = 0.07
    if distance >= radius or tint <= 1e-6:
        return semantic_hue
    strength = min(1.0, tint / 0.05) * ((1.0 - distance / radius) ** 2)
    # Fade the signed displacement through zero at the semantic hue.
    direction = max(-1.0, min(1.0, delta / 0.01))
    shifted = (semantic_hue + direction * max_shift * strength) % 1.0
    if role == "success_text":
        # Keep success strictly inside pure green (<= 149.4 deg) so green themes never drift cyan/teal.
        return min(0.415, max(0.382, shifted))
    return shifted


def _generate_palette(seed_color: str, mode: str) -> dict[str, str]:
    seed = _to_hex(parse_hex_color(seed_color))
    seed_lightness, seed_chroma, hue = _oklch_components(seed)
    tint = _seed_tint(seed_chroma)
    fg_chroma = min(0.006, tint * 0.04)
    is_light = mode == "light"

    # 1. Pure-OKLCH visibly tinted tonal ramp (clear theme identity in both light and dark modes)
    if is_light:
        background = _oklch_color(hue, 0.860, min(0.048, tint * 0.30))
        surface_subtle = _oklch_color(hue, 0.895, min(0.045, tint * 0.28))
        surface = _oklch_color(hue, 0.930, min(0.040, tint * 0.25))
        surface_raised = _oklch_color(hue, 0.965, min(0.032, tint * 0.20))
    else:
        background = _oklch_color(hue, 0.200, min(0.044, tint * 0.28))
        surface_subtle = _oklch_color(hue, 0.230, min(0.045, tint * 0.28))
        surface = _oklch_color(hue, 0.265, min(0.044, tint * 0.27))
        surface_raised = _oklch_color(hue, 0.310, min(0.044, tint * 0.27))

    # 2. Pure OKLCH foreground & muted foreground (strictly neutral on grays, subtle harmony on hues)
    background_foreground = _oklch_readable_foreground(
        background, 7.0, hue, fg_chroma, prefer_light=not is_light, light_start=0.955, dark_start=0.16,
    )
    foreground = _oklch_readable_foreground(
        surface, 7.0, hue, fg_chroma, prefer_light=not is_light, light_start=0.960, dark_start=0.16,
    )
    muted_chroma = min(0.018, tint * 0.13)
    muted_foreground = _solve_lightness_for_contrast(
        hue, muted_chroma, surface, 5.5,
        start_l=0.43 if is_light else 0.75,
        darken=is_light, low=0.22, high=0.88,
    )

    # 3. Mode-adaptive accent: rich in light mode, gently lifted (non-neon) in dark mode
    accent_chroma = min(0.22, tint * 1.05)
    if is_light:
        accent = _solve_lightness_for_contrast(
            hue, accent_chroma, surface, 3.5,
            start_l=0.44 + 0.10 * seed_lightness,
            darken=True, low=0.28, high=0.60,
        )
        accent_foreground = _oklch_readable_foreground(
            accent, 4.5, hue, fg_chroma * 0.5, prefer_light=True, light_start=0.985,
        )
        if contrast_ratio(accent_foreground, accent) < 4.5:
            accent = _solve_lightness_for_contrast(
                hue, accent_chroma, "#FAFAFA", 4.6,
                start_l=_oklch_components(accent)[0],
                darken=True, low=0.25, high=0.56,
            )
            accent_foreground = _oklch_readable_foreground(
                accent, 4.5, hue, fg_chroma * 0.5, prefer_light=True, light_start=0.985,
            )
    else:
        accent = _solve_lightness_for_contrast(
            hue, accent_chroma, surface, 3.5,
            start_l=0.58 + 0.08 * seed_lightness,
            darken=False, low=0.56, high=0.76,
        )
        accent_foreground = _oklch_readable_foreground(
            accent, 4.5, hue, fg_chroma * 0.5, prefer_light=None, light_start=0.98, dark_start=0.14,
        )
        if contrast_ratio(accent_foreground, accent) < 4.5:
            accent = _solve_lightness_for_contrast(
                hue, accent_chroma, "#060606", 4.6,
                start_l=_oklch_components(accent)[0],
                darken=False, low=0.56, high=0.82,
            )
            accent_foreground = _oklch_readable_foreground(
                accent, 4.5, hue, fg_chroma * 0.5, prefer_light=False, dark_start=0.14,
            )

    # 4. Accent text, selection, border, and prediction colors
    accent_text = _solve_lightness_for_contrast(
        hue, min(0.19, tint * 1.20), surface, 5.2,
        start_l=0.40 if is_light else 0.80,
        darken=is_light, low=0.20, high=0.92,
    )
    selection_background = _solve_lightness_for_contrast(
        hue, min(0.095, tint * 0.56), surface, 1.75,
        start_l=0.76 if is_light else 0.41,
        darken=is_light, low=0.28, high=0.84,
    )
    selection_foreground = _oklch_readable_foreground(
        selection_background, 4.5, hue, fg_chroma * 0.5, prefer_light=not is_light, light_start=0.96, dark_start=0.16,
    )
    border = _solve_lightness_for_contrast(
        hue, min(0.056, tint * 0.35), surface, 1.55,
        start_l=0.77 if is_light else 0.43,
        darken=is_light, low=0.28, high=0.82,
    )
    prediction_foreground = _solve_lightness_for_contrast(
        (hue + 0.5) % 1.0, min(0.050, tint * 0.28), surface, 4.8,
        start_l=0.47 if is_light else 0.72,
        darken=is_light, low=0.24, high=0.86,
    )

    # 5. Harmonized semantic & syntax colors (pure green success without cyan drift)
    semantic_text: dict[str, str] = {}
    semantic_hues: dict[str, float] = {}
    for role, base_hue, base_chroma in _SEMANTIC_HUE_SPECS:
        adjusted_hue = _disambiguate_semantic_hue(role, base_hue, hue, tint)
        semantic_hues[role] = adjusted_hue
        delta = abs(_signed_hue_delta(base_hue, hue))
        l_nudge = (0.06 if is_light else -0.07) * max(0.0, 1.0 - delta / 0.08) * min(1.0, tint / 0.05)
        semantic_text[role] = _solve_lightness_for_contrast(
            adjusted_hue, base_chroma, surface, 5.0,
            start_l=(0.45 + l_nudge) if is_light else (0.79 + l_nudge),
            darken=is_light, low=0.24, high=0.92,
        )

    error = _oklch_color(semantic_hues["error_text"], 0.56 if is_light else 0.68, 0.18)
    warning = _oklch_color(semantic_hues["warning_text"], 0.64 if is_light else 0.76, 0.16)
    success = _oklch_color(semantic_hues["success_text"], 0.54 if is_light else 0.68, 0.16)

    palette = {
        "background": background,
        "background_foreground": background_foreground,
        "surface": surface,
        "surface_subtle": surface_subtle,
        "surface_raised": surface_raised,
        "foreground": foreground,
        "muted_foreground": muted_foreground,
        "prediction_foreground": prediction_foreground,
        "accent": accent,
        "accent_text": accent_text,
        "accent_foreground": accent_foreground,
        "selection_background": selection_background,
        "selection_foreground": selection_foreground,
        "border": border,
        "error": error,
        "warning": warning,
        "success": success,
        **semantic_text,
    }
    errors = validate_palette(palette, mode=mode)
    if errors:
        raise ValueError("Generated palette failed validation: " + "; ".join(errors))
    return palette


def mode_independent_surface(seed_color: str) -> str:
    """Derive a mode-independent, low-chroma, mid-dark surface preserving Seed hue and white-icon contrast."""
    seed = _to_hex(parse_hex_color(seed_color))
    _seed_l, seed_chroma, hue = _oklch_components(seed)
    chroma = min(0.042, _seed_tint(seed_chroma) * 0.28)
    return _solve_lightness_for_contrast(
        hue, chroma, "#FFFFFF", 4.5, start_l=0.44, darken=True, low=0.22, high=0.45,
    )


def mode_independent_inactive_titlebar(seed_color: str, *, shell_accent: str | None = None) -> str:
    """Derive a mode-independent inactive titlebar surface separated from both wallpaper and active titlebar."""
    backdrop = mode_independent_surface(seed_color)
    backdrop_l, backdrop_c, hue = _oklch_components(backdrop)
    inactive_c = min(0.032, backdrop_c * 0.90)

    preferred = backdrop_l - 0.08
    for step in range(round(preferred * 200), 0, -1):
        candidate = _oklch_color(hue, step / 200, inactive_c)
        if (
            candidate != "#000000"
            and backdrop_l - _oklch_components(candidate)[0] >= 0.06
            and contrast_ratio(candidate, "#FFFFFF") >= 4.5
            and (shell_accent is None or _oklab_delta_e(candidate, shell_accent) >= 0.06)
        ):
            return candidate
    raise ValueError("No darker tonal surface satisfies the inactive title bar contrast")


def generate_mode_palettes(seed_color: str) -> dict[str, dict[str, str]]:
    """Generate and validate explicit Light and Dark palettes."""
    return {mode: _generate_palette(seed_color, mode) for mode in ("light", "dark")}


def generate_palette(seed_color: str, mode: str = "dark") -> dict[str, str]:
    """Return one variant from the same canonical dual-mode generator as Preview."""
    if mode not in {"light", "dark"}:
        raise ValueError("mode must be 'light' or 'dark'")
    return generate_mode_palettes(seed_color)[mode]


def validate_palette(palette: Mapping[str, str], *, mode: str | None = None) -> list[str]:
    errors: list[str] = []
    invalid_keys: set[str] = set()
    required_keys = REQUIRED_KEYS
    missing = [key for key in required_keys if key not in palette]
    if missing:
        errors.append("missing keys: " + ", ".join(missing))
    for key in required_keys:
        if key in palette:
            try:
                parse_hex_color(palette[key])
            except ValueError as error:
                invalid_keys.add(key)
                errors.append(f"{key}: {error}")
    for optional_key in ("prediction_foreground", "info_text", "purple_text", "cyan_text"):
        if optional_key in palette:
            try:
                parse_hex_color(palette[optional_key])
            except ValueError as error:
                invalid_keys.add(optional_key)
                errors.append(f"{optional_key}: {error}")
    for foreground, background, minimum_ratio in (
        *_CONTRAST_PAIRS,
        ("info_text", "surface", 4.5),
        ("purple_text", "surface", 4.5),
        ("cyan_text", "surface", 4.5),
    ):
        if mode in {"light", "dark"} and foreground == "foreground":
            minimum_ratio = 7
        if foreground in palette and background in palette and not ({foreground, background} & invalid_keys):
            ratio = contrast_ratio(palette[foreground], palette[background])
            if ratio < minimum_ratio:
                errors.append(f"contrast: {foreground}/{background} is {ratio:.2f}:1, required >= {minimum_ratio:g}:1")
    if mode in {"light", "dark"} and "muted_foreground" in palette and "foreground" in palette:
        if not ({"muted_foreground", "foreground"} & invalid_keys):
            muted_distance = _oklab_delta_e(palette["muted_foreground"], palette["foreground"])
            if muted_distance < 0.08:
                errors.append(f"hierarchy: muted_foreground/foreground deltaE is {muted_distance:.3f}, required >= 0.08")
    if "surface_subtle" in palette:
        tonal_roles = ("background", "surface", "surface_subtle", "surface_raised")
        interactive_roles = ("accent", "border", "selection_background")
        for role in tonal_roles + interactive_roles:
            if role not in palette:
                continue
            color = palette[role].upper()
            if color in {"#000000", "#FFFFFF"}:
                errors.append(f"appearance safety: {role} must not be pure black or white")
            if role in tonal_roles and _oklch_components(color)[1] > 0.06:
                errors.append(f"appearance safety: {role} chroma is too high for a large area")
        for first, second, minimum_delta in REGION_SEPARATION_PAIRS:
            if first in palette and second in palette and not ({first, second} & invalid_keys):
                delta = abs(_oklch_components(palette[first])[0] - _oklch_components(palette[second])[0])
                if delta < minimum_delta:
                    errors.append(f"separation: {first}/{second} OKLCH deltaL is {delta:.3f}, required >= {minimum_delta:g}")
        for foreground, background, minimum_ratio in INTERACTIVE_SEPARATION_PAIRS + STRUCTURAL_SEPARATION_PAIRS:
            if foreground in palette and background in palette and not ({foreground, background} & invalid_keys):
                ratio = contrast_ratio(palette[foreground], palette[background])
                if ratio < minimum_ratio:
                    errors.append(f"separation: {foreground}/{background} is {ratio:.2f}:1, required >= {minimum_ratio:g}:1")
    if "prediction_foreground" in palette and "foreground" in palette:
        if not {"prediction_foreground", "foreground"} & invalid_keys:
            distance = _oklab_delta_e(palette["prediction_foreground"], palette["foreground"])
            if distance < PREDICTION_MIN_DISTANCE:
                errors.append(
                    f"distance: prediction_foreground/foreground is {distance:.3f}, "
                    f"required >= {PREDICTION_MIN_DISTANCE:.2f}"
                )
            if _oklch_components(palette["prediction_foreground"])[1] > PREDICTION_MAX_CHROMA:
                errors.append(f"prediction: prediction_foreground chroma exceeds {PREDICTION_MAX_CHROMA:.2f}")
            semantic_roles = ("accent_text", "error_text", "warning_text", "success_text")
            semantic_distances = (
                _oklab_delta_e(palette["prediction_foreground"], palette[role])
                for role in semantic_roles
                if role in palette and role not in invalid_keys
            )
            if min(semantic_distances, default=1) < PREDICTION_MIN_SEMANTIC_DISTANCE:
                errors.append("prediction: prediction_foreground is too close to a semantic text color")
    return errors


def validate_mode_coherence(
    seed_color: str,
    palettes: Mapping[str, Mapping[str, str]],
) -> list[str]:
    """Validate shared visual identity across the explicit Light/Dark Palettes."""
    errors: list[str] = []
    if set(palettes) != {"light", "dark"}:
        return ["mode coherence: palettes must contain exactly light and dark"]
    try:
        _seed_lightness, seed_chroma, seed_hue = _oklch_components(seed_color)
    except ValueError as error:
        return [f"mode coherence: invalid Seed Color: {error}"]

    light = palettes["light"]
    dark = palettes["dark"]
    tonal_roles = ("surface_subtle", "surface", "surface_raised")
    large_area_roles = ("background",) + tonal_roles
    for mode, palette in (("light", light), ("dark", dark)):
        for role in ("accent",) + large_area_roles:
            if role not in palette:
                errors.append(f"mode coherence: {mode} Palette is missing {role}")
        if all(role in palette for role in tonal_roles):
            tonal_luminances = tuple(relative_luminance(palette[role]) for role in tonal_roles)
            if not tonal_luminances[0] < tonal_luminances[1] < tonal_luminances[2]:
                errors.append(f"mode coherence: {mode} Tonal surface ordering is invalid")
        if all(role in palette for role in large_area_roles):
            large_area_luminances = tuple(relative_luminance(palette[role]) for role in large_area_roles)
            if mode == "light" and any(luminance >= MODE_LIGHT_SURFACE_MAX_LUMINANCE for luminance in large_area_luminances):
                errors.append("mode coherence: Light Tonal surface is too close to white")
            if mode == "dark" and any(luminance <= MODE_DARK_SURFACE_MIN_LUMINANCE for luminance in large_area_luminances):
                errors.append("mode coherence: Dark Tonal surface is too close to black")

    for role in large_area_roles:
        if role in light and role in dark:
            lightness_delta = abs(_oklch_components(light[role])[0] - _oklch_components(dark[role])[0])
            if lightness_delta > MODE_TONAL_LIGHTNESS_DELTA:
                errors.append(
                    f"mode coherence: {role} Light/Dark lightness changed by {lightness_delta:.2f}, "
                    f"maximum is {MODE_TONAL_LIGHTNESS_DELTA:g}"
                )

    if "accent" not in light or "accent" not in dark:
        return errors
    light_accent = _oklch_components(light["accent"])
    dark_accent = _oklch_components(dark["accent"])
    if seed_chroma >= 0.035:
        for mode, accent in (("light", light_accent), ("dark", dark_accent)):
            if _circular_hue_distance(accent[2], seed_hue) > MODE_ACCENT_HUE_TOLERANCE:
                errors.append(f"mode coherence: {mode} Accent lost the Seed Color hue")
            if not MODE_ACCENT_MIN_LIGHTNESS <= accent[0] <= MODE_ACCENT_MAX_LIGHTNESS:
                errors.append(f"mode coherence: {mode} Accent lightness is out of bounds")
        if _circular_hue_distance(light_accent[2], dark_accent[2]) > MODE_ACCENT_HUE_TOLERANCE:
            errors.append("mode coherence: Light and Dark Accents use different hue families")
        if abs(light_accent[0] - dark_accent[0]) > MODE_ACCENT_LIGHTNESS_DELTA:
            errors.append("mode coherence: Light and Dark Accent lightness changed too much")
        for role in tonal_roles:
            if role in light and role in dark:
                for mode, color in (("light", light[role]), ("dark", dark[role])):
                    if _oklch_components(color)[1] >= 0.008 and _circular_hue_distance(_oklch_components(color)[2], seed_hue) > MODE_ACCENT_HUE_TOLERANCE:
                        errors.append(f"mode coherence: {mode} {role} lost the Seed Color hue")
    if abs(light_accent[1] - dark_accent[1]) > 0.14:
        errors.append("mode coherence: Light and Dark Accent chroma changed too much")
    return errors
