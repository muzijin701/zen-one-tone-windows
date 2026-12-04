from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from math import hypot

from .palette import _oklab_components, _oklab_delta_e, generate_mode_palettes

GITHUB_COPILOT_CATALOG_VERSION = "1.6.0"
THEME_SETTINGS_VERSION = 7


@dataclass(frozen=True)
class GitHubCopilotPreset:
    name: str
    light_bg: str
    dark_bg: str
    light_accent: str
    dark_accent: str


# Verified against local GitHub Copilot desktop v1.6.0 (github.exe) bundled theme catalog.
GITHUB_COPILOT_PRESETS: tuple[GitHubCopilotPreset, ...] = (
    GitHubCopilotPreset("A cup of coffee", "#FBFBFB", "#1E1E1E", "#0451A5", "#2472C8"),
    GitHubCopilotPreset("ABOLKOG", "#FFFFFF", "#282C34", "#81A1C1", "#81A1C1"),
    GitHubCopilotPreset("Aurora", "#FDF5DE", "#23262E", "#2040C8", "#4F6EF7"),
    GitHubCopilotPreset("Ayu", "#F8F9FA", "#1F2430", "#22A4E6", "#3BBBF4"),
    GitHubCopilotPreset("Base16 Flat", "#ECF0F1", "#2C3E50", "#3498DB", "#3498DB"),
    GitHubCopilotPreset("Base16 Mocha", "#F5EEEB", "#3B3228", "#8AB3B5", "#8AB3B5"),
    GitHubCopilotPreset("Blue Dolphin", "#EAF3F6", "#006984", "#1A58A0", "#AAC8FF"),
    GitHubCopilotPreset("Calm Days, Sober Nights Sky", "#FFFFFF", "#192030", "#2EA0D1", "#6ED0FA"),
    GitHubCopilotPreset("Catppuccin Frappé", "#EFF1F5", "#303446", "#1E66F5", "#8CAAEE"),
    GitHubCopilotPreset("Catppuccin Macchiato", "#EFF1F5", "#24273A", "#1E66F5", "#8AADF4"),
    GitHubCopilotPreset("Catppuccin Mocha", "#EFF1F5", "#1E1E2E", "#1E66F5", "#89B4FA"),
    GitHubCopilotPreset("Chai", "#F7F7F7", "#010107", "#275FE4", "#49ACE9"),
    GitHubCopilotPreset("Chinolor", "#F8F4ED", "#2B312C", "#619AC3", "#619AC3"),
    GitHubCopilotPreset("Cyberdyne", "#EDECF3", "#151144", "#0048A0", "#0071CF"),
    GitHubCopilotPreset("Desert", "#F3F0EC", "#333333", "#6A3C18", "#CD853F"),
    GitHubCopilotPreset("Django Reborn Again", "#ECF4F0", "#051F14", "#1A3820", "#3D7A60"),
    GitHubCopilotPreset("Espresso", "#F0EEE7", "#1E1714", "#4A6670", "#88B4D4"),
    GitHubCopilotPreset("EyeHealth", "#FFFAE8", "#424242", "#4A89DC", "#4A89DC"),
    GitHubCopilotPreset("Flexoki", "#FFFCF0", "#100F0F", "#205EA6", "#4385BE"),
    GitHubCopilotPreset("Fox", "#F6F2EE", "#192330", "#2848A9", "#719CD6"),
    GitHubCopilotPreset("Garbage Oracle", "#F2E2F1", "#371D32", "#684F54", "#19D3DB"),
    GitHubCopilotPreset("GitHub", "#FFFFFF", "#0D1117", "#0969DA", "#58A6FF"),
    GitHubCopilotPreset("GitHub Dimmed", "#FFFFFF", "#212830", "#0969DA", "#539BF5"),
    GitHubCopilotPreset("Gruvbox Material", "#FBF1C7", "#292828", "#45707A", "#7DAEA3"),
    GitHubCopilotPreset("Homebrew", "#EAF6EA", "#000000", "#080878", "#4D72FF"),
    GitHubCopilotPreset("IC Orange PPL", "#F6F1EA", "#262626", "#783000", "#BD6D00"),
    GitHubCopilotPreset("IKKI", "#FFFCF4", "#535353", "#4A89DC", "#4A89DC"),
    GitHubCopilotPreset("Kanso Ink", "#F2F1EF", "#14171D", "#4D699B", "#8BA4B0"),
    GitHubCopilotPreset("Kary Pro Colors", "#F0F6FB", "#1A1A1A", "#3778B7", "#819DC2"),
    GitHubCopilotPreset("Light purple", "#EFEAE9", "#39293B", "#288ED7", "#8078D1"),
    GitHubCopilotPreset("Mondrian", "#FFFFFF", "#1A1A2E", "#4285F4", "#4285F4"),
    GitHubCopilotPreset("Monochrome", "#F1F5F9", "#0F172A", "#979CA6", "#69707D"),
    GitHubCopilotPreset("Monochrome Stone", "#F5F5F4", "#1C1917", "#9E9D9C", "#73716F"),
    GitHubCopilotPreset("Monokai Pro Spectrum", "#F8EFE7", "#222222", "#D4572B", "#FD9353"),
    GitHubCopilotPreset("Monospace", "#FFFFFF", "#171F2B", "#3C60DD", "#708FFF"),
    GitHubCopilotPreset("Noctis Azureus", "#FEF8EC", "#07273B", "#0094F0", "#49ACE9"),
    GitHubCopilotPreset("Noctis Hibernus", "#F4F6F6", "#292640", "#0094F0", "#49ACE9"),
    GitHubCopilotPreset("Noir Essence", "#F7F3EA", "#111314", "#699289", "#7DAEA3"),
    GitHubCopilotPreset("Nord Midnight", "#ECEFF4", "#1A1D23", "#3B5E85", "#81A1C1"),
    GitHubCopilotPreset("Notionish", "#FFFFFF", "#191918", "#0075DE", "#62AEF0"),
    GitHubCopilotPreset("Phonebook", "#E4D7C4", "#2C2621", "#1E88E5", "#1E88E5"),
    GitHubCopilotPreset("Polychrome", "#FBFAF9", "#2A2833", "#502DB4", "#BBB4D8"),
    GitHubCopilotPreset("Purplepeter", "#F0ECF7", "#2A1A4A", "#0D7D94", "#66D9EF"),
    GitHubCopilotPreset("Rainglow Codecourse", "#FFFFFF", "#05080A", "#547F91", "#FFFFFF"),
    GitHubCopilotPreset("Rainglow Crisp", "#FFFFFF", "#0C090C", "#FC6A0F", "#FC6A0F"),
    GitHubCopilotPreset("Rainglow Lavender", "#FFFFFF", "#080709", "#F5B0EF", "#F5B0EF"),
    GitHubCopilotPreset("Remedy Tilted", "#FEF8EB", "#3F3433", "#5F819D", "#5F819D"),
    GitHubCopilotPreset("Rosé Pine", "#FAF4ED", "#191724", "#56949F", "#9CCFD8"),
    GitHubCopilotPreset("Selene Selenized", "#FEF3DA", "#053D48", "#0073D2", "#0096F5"),
    GitHubCopilotPreset("Shades of Purple", "#FBFAFF", "#2D2B55", "#462C9F", "#A599E9"),
    GitHubCopilotPreset("Soft Color", "#F8FFF3", "#252525", "#0451A5", "#2472C8"),
    GitHubCopilotPreset("Tearout", "#E5EDE0", "#34392D", "#705038", "#B5955E"),
    GitHubCopilotPreset("Tokyo Night", "#E1E2E7", "#1A1B26", "#2E7DE9", "#7AA2F7"),
    GitHubCopilotPreset("Tomorrow Night Eighties", "#FFFFFF", "#2D2D2D", "#4271AE", "#6699CC"),
    GitHubCopilotPreset("Vaporizer Turquoise", "#F3F3F3", "#191919", "#5F9FE6", "#5F9FE6"),
    GitHubCopilotPreset("Xotopio", "#F7F5F4", "#040616", "#5885A5", "#54D4FF"),
    GitHubCopilotPreset("Yuttari", "#FFEDF4", "#1E181C", "#7A8BB8", "#8494C0"),
    GitHubCopilotPreset("Zenbones Rosebones", "#FBF6F0", "#1A1825", "#5795A0", "#9CCFD8"),
    GitHubCopilotPreset("Zhxo'red", "#FFF6F0", "#1A1A1D", "#1F5FA5", "#668BE2"),
)

GITHUB_COPILOT_PRESETS_BY_NAME: dict[str, GitHubCopilotPreset] = {
    preset.name: preset for preset in GITHUB_COPILOT_PRESETS
}


# Distances are in OKLab's normalized units, against the generated dual-mode
# target. Use both the average and the worst visible role for the opt-in gate.
COPILOT_MAX_MEAN_DISTANCE = 0.11
COPILOT_MAX_ROLE_DISTANCE = 0.16


def preset_distances(palettes: Mapping[str, Mapping[str, str]], preset: GitHubCopilotPreset) -> dict[str, float]:
    return {
        f"{mode}_{role}": _oklab_delta_e(
            palettes[mode][role], getattr(preset, f"{mode}_{'bg' if role == 'surface' else 'accent'}")
        )
        for mode in ("light", "dark")
        for role in ("surface", "accent")
    }


def match_github_copilot_preset(
    seed_color: str, *, palettes: Mapping[str, Mapping[str, str]] | None = None,
) -> tuple[GitHubCopilotPreset, float]:
    """Select a dual-mode preset by its background and accent error."""
    if palettes is None:
        palettes = generate_mode_palettes(seed_color)

    def ranking(preset: GitHubCopilotPreset) -> tuple[float, float, str]:
        distances = tuple(preset_distances(palettes, preset).values())
        # When a target is nearly neutral, giving it an unrelated tint is
        # worse than a small change in tone. Fade that preference in smoothly.
        tint_penalties = []
        for mode in ("light", "dark"):
            for role, slot in (("surface", "bg"), ("accent", "accent")):
                _, a, b = _oklab_components(palettes[mode][role])
                _, candidate_a, candidate_b = _oklab_components(getattr(preset, f"{mode}_{slot}"))
                neutrality = 0.025 / (0.025 + hypot(a, b))
                tint_penalties.append(neutrality * hypot(a - candidate_a, b - candidate_b))
        # A single badly mismatched role should not disappear in the mean.
        return (round(sum(distances) / 4 + 0.25 * max(distances) + sum(tint_penalties) / 4, 8),
                round(max(distances), 8), preset.name)

    best = min(GITHUB_COPILOT_PRESETS, key=ranking)
    return best, sum(preset_distances(palettes, best).values()) / 4
