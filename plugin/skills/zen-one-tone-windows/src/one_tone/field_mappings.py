from __future__ import annotations

from dataclasses import dataclass
import re
import json
from pathlib import Path
from typing import Any
from typing import Mapping

from .palette import _blend, contrast_ratio, parse_hex_color, readable_color_on


@dataclass(frozen=True)
class FieldMapping:
    field: str
    visual_role: str
    palette_key: str
    visual_region: str
    checked_on: str | None = None
    text_class: str = "none"
    paired_background_role: str = "not-applicable"
    opacity_policy: str = "not-applicable"
    registered_baselines: tuple[str, ...] = ()
    condition: str = ""


def _fields(names: str, role: str, *, key: str | None = None, region: str = "workbench", checked_on: str | None = None, text_class: str | None = None) -> tuple[FieldMapping, ...]:
    default_text_class, paired = {
        "foreground": ("dense-primary", "surface"),
        "muted_foreground": ("secondary", "surface"),
        "selection": ("state", "selection"),
        "accent_text": ("semantic", "surface"),
        "error_text": ("semantic", "surface"),
        "warning_text": ("semantic", "surface"),
        "success_text": ("semantic", "surface"),
        "info_text": ("semantic", "surface"),
        "purple_text": ("semantic", "surface"),
        "cyan_text": ("semantic", "surface"),
        "accent_foreground": ("state", "accent"),
        "prediction_foreground": ("secondary", "surface"),
    }.get(role, ("none", "not-applicable"))
    text_class = text_class or default_text_class
    return tuple(FieldMapping(name, role, key or role, region, checked_on, text_class, paired, "opaque" if text_class != "none" else "not-applicable") for name in names.split())


# One distributable, explicit mapping; fixtures keep independent official inventories.
VSCODE_FIELD_DATA = json.loads(Path(__file__).with_name("vscode_fields.json").read_text(encoding="utf-8"))
_vscode_mappings = []
for name, (role, key, opacity, baselines, condition, text_class, background) in VSCODE_FIELD_DATA["fields"].items():
    region = "workbench git decorations" if name.startswith("gitDecoration.") else "editor" if name.startswith(("editor", "terminal")) else "workbench"
    _vscode_mappings.append(FieldMapping(name, role, key, region, None, text_class, background, opacity, tuple(baselines), condition))
VSCODE_FIELD_MAPPINGS = tuple(_vscode_mappings)


def vscode_capabilities(baseline: str) -> dict[str, str]:
    return {mapping.field: "not-applicable" if mapping.condition.startswith("not-applicable")
            else "supported" if baseline in mapping.registered_baselines else "unsupported"
            for mapping in VSCODE_FIELD_MAPPINGS}


TERMINAL_FIELD_MAPPINGS = (
    *_fields("background", "surface", region="terminal"),
    *_fields("foreground", "foreground", region="terminal"),
    # ANSI slots are used as backgrounds too; black pairs with primary/white text.
    *_fields("black", "surface", region="terminal"),
    *_fields("white brightWhite", "foreground", region="terminal", text_class="semantic"),
    *_fields("brightBlack", "muted_foreground", region="terminal", text_class="semantic"),
    *_fields("selectionBackground", "selection", key="selection_background", region="terminal"),
    *_fields("cursorColor", "accent_text", region="terminal"),
    *_fields("red brightRed", "error_text", region="terminal"),
    *_fields("green brightGreen", "success_text", region="terminal"),
    *_fields("yellow brightYellow", "warning_text", region="terminal"),
    *_fields("blue brightBlue", "info_text", region="terminal"),
    *_fields("purple brightPurple", "purple_text", region="terminal"),
    *_fields("cyan brightCyan", "cyan_text", region="terminal"),
    *_fields("window.frame", "accent", region="terminal"),
    *_fields("tab.background", "surface", region="terminal tabs"),
    *_fields("profile.colorScheme window.applicationTheme", "surface", region="terminal"),
    *_fields("profile.adjustIndistinguishableColors", "foreground", region="terminal", text_class="none"),
    *_fields("InlinePrediction ListPrediction", "prediction_foreground", region="terminal"),
    *_fields("ListPredictionSelected", "selection", key="selection_foreground", region="terminal"),
    *_fields("window.unfocusedFrame", "muted_foreground", region="terminal"),
    *_fields("tabRow.background tab.unfocusedBackground", "surface", key="surface_subtle", region="terminal tabs"),
    *_fields("tabRow.unfocusedBackground", "surface", key="background", region="terminal tabs"),
)


TERMINAL_APPEARANCE_FIELDS = {
    "profile.colorScheme": ({"light": "One Tone Light", "dark": "One Tone Dark"}, (1, 16)),
    "profile.tabColor": ("remove", (1, 0)),
    "profile.useAcrylic": (False, (1, 0)),
    "profile.opacity": (100, (1, 12)),
    "profile.backgroundImage": ("", (1, 0)),
    "theme": ({"light": "One Tone Light", "dark": "One Tone Dark"}, (1, 17)),
    "window.useMica": (False, (1, 17)),
    "window.frame": (None, (1, 22)),
    "window.unfocusedFrame": (None, (1, 22)),
    "profile.adjustIndistinguishableColors": ("always", (1, 16)),
}


def terminal_capabilities(instance: Mapping[str, Any]) -> dict[str, str]:
    version = str(instance.get("native_correction", {}).get("version", ""))
    match = re.fullmatch(r"(\d+)\.(\d+)\.\d+(?:\.\d+)?", version)
    baseline = tuple(map(int, match.groups())) if match else (0, 0)
    statuses = {name: "supported" if baseline >= minimum else "unsupported"
                for name, (_, minimum) in TERMINAL_APPEARANCE_FIELDS.items()}
    build = instance.get("windows_build")
    for name in ("window.useMica", "window.frame", "window.unfocusedFrame"):
        if isinstance(build, int) and build < 22621:
            statuses[name] = "not-applicable"
        elif not isinstance(build, int):
            statuses[name] = "unsupported"
    return statuses


_TARGET_MAPPINGS = {
    "terminal": TERMINAL_FIELD_MAPPINGS,
    "vscode": VSCODE_FIELD_MAPPINGS,
    "trae": VSCODE_FIELD_MAPPINGS,
    "antigravity-ide": VSCODE_FIELD_MAPPINGS,
}


def field_mappings_for(target: str) -> tuple[FieldMapping, ...]:
    return _TARGET_MAPPINGS.get(target, ())


def vscode_field_mappings() -> tuple[FieldMapping, ...]:
    return VSCODE_FIELD_MAPPINGS


def terminal_scheme_colors(palette: Mapping[str, str]) -> dict[str, str]:
    names = {"background", "foreground", "selectionBackground", "cursorColor", "black", "red", "green", "yellow", "blue", "purple", "cyan", "white", "brightBlack", "brightRed", "brightGreen", "brightYellow", "brightBlue", "brightPurple", "brightCyan", "brightWhite"}
    return {mapping.field: palette[mapping.palette_key] for mapping in TERMINAL_FIELD_MAPPINGS if mapping.field in names}


def terminal_palette_key(field: str) -> str:
    return next(mapping.palette_key for mapping in TERMINAL_FIELD_MAPPINGS if mapping.field == field)


_INTERACTIVE_BORDER_BACKGROUNDS = {
    "focusBorder": ("surface",),
    "agentsChatInput.focusBorder": ("agentsChatInput.background",),
    "inlineChatInput.focusBorder": ("inlineChatInput.background",),
    "inputOption.activeBorder": ("inputOption.activeBackground",),
    "list.focusOutline": ("list.focusBackground", "sidebar_surface"),
    "radio.activeBorder": ("radio.activeBackground",),
    "statusBar.focusBorder": ("statusBar.background",),
}

_DIFF_CHANGE_ROLES = {"inserted": "success", "removed": "error"}


def _composite(color: str, base: str) -> str:
    return _blend(base, color[:7], int(color[-2:], 16) / 255)


def _diff_overlay(
    color: str, background: str, foreground: str, minimum: float, max_alpha: int,
) -> str | None:
    for alpha in range(1, max_alpha + 1):
        overlay = f"{color}{alpha:02X}"
        composite = _composite(overlay, background)
        if contrast_ratio(composite, background) >= minimum and contrast_ratio(foreground, composite) >= 7:
            return overlay
    return None


def _diff_colors(palette: Mapping[str, str]) -> dict[str, str]:
    surface, foreground = palette["surface"], palette["foreground"]
    colors = {}
    for change, role in _DIFF_CHANGE_ROLES.items():
        line = _diff_overlay(palette[role], surface, foreground, 1.2, 64)
        if line is None:
            raise ValueError(f"Diff {change} lines cannot preserve region and text contrast")
        line_background = _composite(line, surface)
        word = _diff_overlay(palette[role], line_background, foreground, 1.12, 26)
        # Explicit transparency overrides the host's default when using a border.
        colors[f"diffEditor.{change}LineBackground"] = line
        colors[f"diffEditor.{change}TextBackground"] = word or "#00000000"
        colors[f"diffEditor.{change}TextBorder"] = "#00000000" if word else readable_color_on(
            palette[f"{role}_text"], (line_background,), 3,
        )
    return colors


def vscode_diff_backgrounds(colors: Mapping[str, str]) -> dict[str, str]:
    surface = colors["editor.background"]
    backgrounds = {}
    for change in _DIFF_CHANGE_ROLES:
        line = f"diffEditor.{change}LineBackground"
        word = f"diffEditor.{change}TextBackground"
        backgrounds[line] = _composite(colors[line], surface)
        backgrounds[word] = _composite(colors[word], backgrounds[line])
    return backgrounds


def vscode_theme_colors(
    palette: Mapping[str, str],
    mode: str,
    baseline: str = "1.140.0",
) -> dict[str, str]:
    statuses = vscode_capabilities(baseline)
    if not any(status == "supported" for status in statuses.values()):
        return {}
    contextual = {
        "sidebar_surface": palette["surface_subtle"],
        "indent_guide": _blend(palette["surface"], palette["border"], 0.55),
        "light_mode_surface": palette["surface"] if mode == "light" else palette["background"],
        "light_mode_foreground": palette["foreground"] if mode == "light" else palette["background_foreground"],
    }
    diff_colors = _diff_colors(palette)
    colors = {}
    for mapping in VSCODE_FIELD_MAPPINGS:
        if statuses[mapping.field] != "supported":
            continue
        if mapping.field in diff_colors:
            colors[mapping.field] = diff_colors[mapping.field]
            continue
        color = contextual.get(mapping.palette_key, palette.get(mapping.palette_key))
        if mapping.opacity_policy == "semantic-overlay":
            # Keep diff/merge regions distinct without reducing body-text readability.
            endpoints = (0, 255) if mode == "light" else (255, 0)
            matched = False
            for endpoint in endpoints:
                for weight in range(101):
                    candidate = "#" + "".join(f"{round(channel * (1 - weight / 100) + endpoint * weight / 100):02X}" for channel in parse_hex_color(color)) + "40"
                    background = _composite(candidate, palette["surface"])
                    if contrast_ratio(background, palette["surface"]) >= 1.2 and contrast_ratio(palette["foreground"], background) >= 7:
                        color = candidate
                        matched = True
                        break
                if matched:
                    break
            else:
                raise ValueError(f"{mapping.field} cannot preserve region and text contrast")
        elif mapping.opacity_policy == "overlay":
            color += "40"
        colors[mapping.field] = color
    diff_backgrounds = vscode_diff_backgrounds(colors)

    def background_color(reference: str) -> str:
        if reference in diff_backgrounds:
            return diff_backgrounds[reference]
        color = colors[reference] if reference in colors else contextual.get(reference, palette.get(reference))
        if color is None:
            raise ValueError(f"Unknown background reference: {reference}")
        if len(color) == 9:
            color = _composite(color, palette["surface"])
        return color
    for mapping in VSCODE_FIELD_MAPPINGS:
        if mapping.field not in colors:
            continue
        paired = mapping.paired_background_role
        if mapping.text_class != "none" and paired not in {"not-applicable", "selection"}:
            backgrounds = [background_color(reference) for reference in paired.removeprefix("field:").split("|")]
            minimum = 7 if mapping.text_class == "dense-primary" else 4.5
            try:
                colors[mapping.field] = readable_color_on(colors[mapping.field], tuple(backgrounds), minimum)
            except ValueError as error:
                raise ValueError(f"{mapping.field} cannot satisfy its actual backgrounds") from error
    for field, references in _INTERACTIVE_BORDER_BACKGROUNDS.items():
        if field not in colors:
            continue
        backgrounds = tuple(background_color(reference) for reference in references)
        colors[field] = readable_color_on(palette["accent"], backgrounds, 3)
    return colors
