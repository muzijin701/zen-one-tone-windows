from __future__ import annotations

from typing import TYPE_CHECKING

from .palette import _blend, contrast_ratio, readable_text, relative_luminance

if TYPE_CHECKING:
    from .plan import Plan

DSH_VERSION = "0.2.2-rc.5"
DSH_MODE = "ui-theme.preference"
DSH_BUNDLE = "one-tone-dsh-theme"
DSH_BUNDLE_VERSION = "0.1.0"
DSH_INSTALL = "desktop.theme_bundle"
DSH_SOLID = "--dsw-menu-backdrop-filter"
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


def theme_tokens(plan: Plan) -> dict[str, dict[str, str]]:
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
    return tokens
