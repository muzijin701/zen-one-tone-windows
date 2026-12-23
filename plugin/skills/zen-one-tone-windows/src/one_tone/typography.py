from __future__ import annotations

from typing import Any, Mapping, Sequence

MIN_FONT_SIZE = 8
MAX_FONT_SIZE = 72
MIN_WINDOWS_TEXT_SCALE = 100
MAX_WINDOWS_TEXT_SCALE = 225
MIN_COPILOT_SCALE = 50
MAX_COPILOT_SCALE = 200
COPILOT_BASE_FONT_SIZE = 16
CHATGPT_MIN_FONT_SIZE = 11
CHATGPT_MAX_FONT_SIZE = 24

VALID_DISPLAY_SCALES: tuple[int, ...] = (100, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500)
VALID_ANTIGRAVITY_FONTS: tuple[str, ...] = ("system", "inter", "google-sans")

_STRING_KEYS: tuple[str, ...] = ("sans_font", "mono_font", "serif_font")
_INT_BOUNDS: dict[str, tuple[int, int]] = {
    "ui_font_size": (MIN_FONT_SIZE, MAX_FONT_SIZE),
    "code_font_size": (MIN_FONT_SIZE, MAX_FONT_SIZE),
    "windows_text_scale": (MIN_WINDOWS_TEXT_SCALE, MAX_WINDOWS_TEXT_SCALE),
    "copilot_ui_scale": (MIN_COPILOT_SCALE, MAX_COPILOT_SCALE),
    "copilot_code_scale": (MIN_COPILOT_SCALE, MAX_COPILOT_SCALE),
}
_ALLOWED_KEYS = frozenset((*_STRING_KEYS, *_INT_BOUNDS, "display_scales", "antigravity_font"))


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_font_name(key: str, value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a non-empty string")
    cleaned = value.strip()
    if not cleaned or any(ord(ch) < 32 for ch in cleaned):
        raise ValueError(f"{key} must be a valid font family name")
    return cleaned


def _validate_int_range(key: str, value: Any, low: int, high: int) -> int:
    if not _is_strict_int(value) or not (low <= value <= high):
        raise ValueError(f"{key} must be an integer between {low} and {high}")
    return int(value)


def normalize_display_scales(raw: Mapping[str, Any] | None) -> dict[str, int]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise ValueError("display_scales must be a mapping of monitor selector to percentage")
    normalized: dict[str, int] = {}
    for raw_key, raw_scale in raw.items():
        if not isinstance(raw_key, str) or not raw_key.strip():
            raise ValueError("display_scales monitor selector must be a non-empty string")
        selector = raw_key.strip()
        if not _is_strict_int(raw_scale) or int(raw_scale) not in VALID_DISPLAY_SCALES:
            raise ValueError(f"display_scales[{selector!r}] must be one of {VALID_DISPLAY_SCALES}")
        normalized[selector] = int(raw_scale)
    return dict(sorted(normalized.items()))


def parse_display_scale_args(items: Sequence[str] | None) -> dict[str, int]:
    """Parse repeatable CLI --display-scale arguments (e.g. '125' or 'NE160QDM-NYJ=125')."""
    if not items:
        return {}
    parsed: dict[str, int] = {}
    for raw in items:
        text = str(raw).strip()
        if not text:
            raise ValueError("--display-scale cannot be empty")
        if "=" in text:
            selector, raw_value = text.split("=", 1)
            selector = selector.strip()
            if not selector:
                raise ValueError(f"Invalid --display-scale selector: {raw!r}")
        else:
            selector, raw_value = "*", text
        raw_value = raw_value.strip().rstrip("%")
        if not raw_value.isdigit():
            raise ValueError(f"Invalid --display-scale value: {raw!r}")
        scale = int(raw_value)
        if scale not in VALID_DISPLAY_SCALES:
            raise ValueError(f"Unsupported display scale {scale}%; expected one of {VALID_DISPLAY_SCALES}")
        parsed[selector] = scale
    return normalize_display_scales(parsed)


def normalize_typography(raw: Mapping[str, Any] | None) -> dict[str, Any]:
    """Validate and return a canonical typography dictionary (omitting unset options)."""
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise ValueError("typography must be a mapping")
    unknown = sorted(set(raw.keys()) - _ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unknown typography fields: {', '.join(unknown)}")

    result: dict[str, Any] = {}
    for key in _STRING_KEYS:
        if raw.get(key) is not None:
            result[key] = _validate_font_name(key, raw[key])
    for key, (low, high) in _INT_BOUNDS.items():
        if raw.get(key) is not None:
            result[key] = _validate_int_range(key, raw[key], low, high)
    if raw.get("antigravity_font") is not None:
        preset = raw["antigravity_font"]
        if not isinstance(preset, str) or preset not in VALID_ANTIGRAVITY_FONTS:
            raise ValueError(f"antigravity_font must be one of {VALID_ANTIGRAVITY_FONTS}")
        result["antigravity_font"] = preset
    if raw.get("display_scales"):
        scales = normalize_display_scales(raw["display_scales"])
        if scales:
            result["display_scales"] = scales
    return result


def has_typography(typography: Mapping[str, Any] | None) -> bool:
    return bool(typography)


def px_to_pt_terminal(px: int) -> int | float:
    """Convert CSS px (96 DPI) to Windows Terminal typographic points (72 DPI, 0.5pt precision)."""
    pt = max(6.0, round((int(px) * 0.75) * 2) / 2)
    return int(pt) if pt.is_integer() else pt


def px_to_pt_int(px: int) -> int:
    """Convert CSS px (96 DPI) to integer typographic points (72 DPI) for MATLAB."""
    return max(6, round(int(px) * 0.75))


def px_to_scale_percent(px: int, *, base: int = COPILOT_BASE_FONT_SIZE, low: int = MIN_COPILOT_SCALE, high: int = MAX_COPILOT_SCALE) -> int:
    raw = round((px / base) * 100)
    return max(low, min(high, raw))


def effective_copilot_scales(typography: Mapping[str, Any]) -> tuple[int | None, int | None, bool]:
    """Return (ui_scale, code_scale, approximated_from_px) for GitHub Copilot."""
    approximated = False
    ui_scale = typography.get("copilot_ui_scale")
    if ui_scale is None and typography.get("ui_font_size") is not None:
        ui_scale = px_to_scale_percent(int(typography["ui_font_size"]))
        approximated = True
    code_scale = typography.get("copilot_code_scale")
    if code_scale is None and typography.get("code_font_size") is not None:
        code_scale = px_to_scale_percent(int(typography["code_font_size"]))
        approximated = True
    return (
        int(ui_scale) if ui_scale is not None else None,
        int(code_scale) if code_scale is not None else None,
        approximated,
    )


def clamp_chatgpt_font_size(size: int) -> int:
    return max(CHATGPT_MIN_FONT_SIZE, min(CHATGPT_MAX_FONT_SIZE, int(size)))


def target_has_typography_work(target: str, typography: Mapping[str, Any]) -> bool:
    """Return whether a target has at least one requested typography/scaling field to manage."""
    if not typography:
        return False
    if target == "windows":
        return bool(typography.get("windows_text_scale") is not None or typography.get("display_scales"))
    if target == "chrome":
        return any(typography.get(k) is not None for k in ("sans_font", "mono_font", "serif_font", "ui_font_size", "code_font_size"))
    if target == "terminal":
        return any(typography.get(k) is not None for k in ("mono_font", "code_font_size"))
    if target in {"vscode", "trae", "antigravity-ide"}:
        return any(typography.get(k) is not None for k in ("sans_font", "mono_font", "code_font_size", "ui_font_size"))
    if target == "chatgpt-app":
        return any(typography.get(k) is not None for k in ("sans_font", "mono_font", "ui_font_size", "code_font_size"))
    if target == "antigravity":
        return any(typography.get(k) is not None for k in ("antigravity_font", "ui_font_size"))
    if target == "matlab":
        return any(typography.get(k) is not None for k in ("sans_font", "mono_font", "ui_font_size", "code_font_size"))
    if target == "deepseek-harness":
        return any(typography.get(k) is not None for k in ("sans_font", "mono_font", "ui_font_size", "code_font_size"))
    if target == "github-copilot":
        ui_scale, code_scale, _ = effective_copilot_scales(typography)
        return bool(typography.get("mono_font") or ui_scale is not None or code_scale is not None)
    return False
