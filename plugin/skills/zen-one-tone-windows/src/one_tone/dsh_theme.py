from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .palette import _blend, contrast_ratio, readable_text, relative_luminance

if TYPE_CHECKING:
    from .plan import Plan

DSH_VERSION = "0.2.2-rc.5"
DSH_SUPPORTED_VERSIONS: tuple[str, ...] = ("0.2.2-rc.5", "0.3.0-rc.4")
DSH_MODE = "ui-theme.preference"
DSH_BUNDLE = "one-tone-dsh-theme"
DSH_BUNDLE_VERSION = "0.2.0"
DSH_INSTALL = "desktop.theme_bundle"
DSH_SOLID = "--dsw-menu-backdrop-filter"
DSH_TYPOGRAPHY_TOKENS: tuple[str, ...] = (
    "--dsw-font-family",
    "--dsh-font-family-text",
    "--dsw-font-mono",
    "--dsh-font-family-code",
    "--ds-font-family-code",
    "--dsh-font-family-terminal",
    "--dsh-content-font-size",
    "--dsh-content-font-size-secondary",
    "--dsh-code-font-size",
    "--dsh-terminal-font-size",
)
DSH_COLORS = {
    "--dsw-alias-bg-base": "surface",
    "--dsw-alias-bg-layer-1": "surface_subtle",
    "--dsw-alias-bg-layer-2": "surface_raised",
    "--dsw-alias-bg-layer-3": "surface_raised",
    "--dsw-alias-bg-overlay": "surface_raised",
    "--dsw-alias-border-l1": "border",
    "--dsw-alias-border-l2": "border",
    "--dsw-alias-brand-primary": "accent",
    "--dsw-alias-button-primary-hover": "accent",
    "--dsw-alias-label-primary": "foreground",
    "--dsw-alias-label-primary-foreground": "accent_foreground",
    "--dsw-alias-label-secondary": "muted_foreground",
    "--dsw-alias-label-tertiary": "muted_foreground",
    "--dsw-alias-state-error-primary": "error_text",
    "--dsw-alias-state-success-primary": "success_text",
    "--dsw-alias-state-warn-label": "warning_text",
    "--dsw-alias-state-warn-primary": "warning_text",
    "--dsw-focus-ring-color": "accent",
    "--dsw-menu-surface-fill": "surface_raised",
    "--dsw-specific-bubble": "surface_subtle",
    "--dsw-specific-input-major": "surface_raised",
    "--dsw-specific-sidebar-fill": "surface_subtle",
    "--dsw-specific-sidebar-nav-item-active": "surface_raised",
    "--dsw-specific-sidebar-nav-item-active-accent": "surface_raised",
}


def validate_theme_tokens(tokens: dict) -> None:
    """Check the entire merged payload against the host.js injection contract."""
    for name, pair in tokens.items():
        if not isinstance(pair, dict) or pair.keys() != {"light", "dark"}:
            raise ValueError(f"Invalid Harness mode pair for {name}")
        for value in pair.values():
            if not isinstance(value, str):
                raise ValueError(f"Invalid Harness token value for {name}")
            if name in DSH_COLORS:
                valid = re.fullmatch(r"#[0-9A-Fa-f]{6}", value)
            elif name in DSH_TYPOGRAPHY_TOKENS and "font-size" in name:
                valid = re.fullmatch(r"(?:[89]|[1-6]\d|7[0-2])px", value)
            elif name in DSH_TYPOGRAPHY_TOKENS:
                valid = value.strip() and not re.search(r"[\x00-\x1f;{}()<>\\]", value)
            else:
                valid = name == DSH_SOLID and value == "none"
            if not valid:
                raise ValueError(f"Invalid Harness token: {name}")


def typography_tokens(typography: dict[str, object]) -> dict[str, dict[str, str]]:
    tokens: dict[str, dict[str, str]] = {}
    sans = typography.get("sans_font")
    if isinstance(sans, str) and sans:
        pair = {"light": sans, "dark": sans}
        tokens["--dsw-font-family"] = dict(pair)
        tokens["--dsh-font-family-text"] = dict(pair)
    mono = typography.get("mono_font")
    if isinstance(mono, str) and mono:
        pair = {"light": mono, "dark": mono}
        tokens["--dsw-font-mono"] = dict(pair)
        tokens["--dsh-font-family-code"] = dict(pair)
        tokens["--ds-font-family-code"] = dict(pair)
        tokens["--dsh-font-family-terminal"] = dict(pair)
    ui_size = typography.get("ui_font_size")
    if isinstance(ui_size, int) and not isinstance(ui_size, bool):
        pair = {"light": f"{ui_size}px", "dark": f"{ui_size}px"}
        tokens["--dsh-content-font-size"] = dict(pair)
        secondary = max(10, ui_size - 2)
        tokens["--dsh-content-font-size-secondary"] = {"light": f"{secondary}px", "dark": f"{secondary}px"}
    code_size = typography.get("code_font_size")
    if isinstance(code_size, int) and not isinstance(code_size, bool):
        pair = {"light": f"{code_size}px", "dark": f"{code_size}px"}
        tokens["--dsh-code-font-size"] = dict(pair)
        tokens["--dsh-terminal-font-size"] = dict(pair)
    return tokens


def theme_tokens(plan: Plan) -> dict[str, dict[str, str]]:
    tokens: dict[str, dict[str, str]] = {}
    if plan.has_color:
        tokens = {
            name: {mode: plan.palette_for(mode)[role] for mode in ("light", "dark")}
            for name, role in DSH_COLORS.items()
        }
        thresholds = {
            "--dsw-alias-label-primary": 7.0,
            "--dsw-alias-label-secondary": 4.5,
            "--dsw-alias-label-tertiary": 4.5,
            "--dsw-alias-state-error-primary": 4.5,
            "--dsw-alias-state-success-primary": 4.5,
            "--dsw-alias-state-warn-label": 4.5,
            "--dsw-alias-state-warn-primary": 4.5,
            "--dsw-alias-brand-primary": 3.0,
        }
        for mode in ("light", "dark"):
            palette = plan.palette_for(mode)
            backgrounds = tuple(palette[role] for role in ("surface", "surface_subtle", "surface_raised"))
            for name, threshold in thresholds.items():
                current = tokens[name][mode]
                limiting_background = min(backgrounds, key=lambda bg: contrast_ratio(current, bg))
                tokens[name][mode] = readable_text(current, limiting_background, threshold)
            accent = tokens["--dsw-alias-brand-primary"][mode]
            button_text = readable_text(palette["accent_foreground"], accent)
            hover_endpoint = "#000000" if relative_luminance(button_text) > relative_luminance(accent) else "#FFFFFF"
            tokens["--dsw-focus-ring-color"][mode] = accent
            tokens["--dsw-alias-label-primary-foreground"][mode] = button_text
            tokens["--dsw-alias-button-primary-hover"][mode] = _blend(accent, hover_endpoint, 0.16)
        tokens[DSH_SOLID] = {"light": "none", "dark": "none"}
    if plan.has_typography:
        tokens.update(typography_tokens(plan.typography))
    return tokens
