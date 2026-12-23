from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .palette import REQUIRED_KEYS, generate_mode_palettes, parse_hex_color, validate_mode_coherence, validate_palette
from .github_copilot_presets import (
    COPILOT_MAX_MEAN_DISTANCE,
    COPILOT_MAX_ROLE_DISTANCE,
    GITHUB_COPILOT_CATALOG_VERSION,
    GITHUB_COPILOT_PRESETS_BY_NAME,
    THEME_SETTINGS_VERSION,
    match_github_copilot_preset,
    preset_distances,
)
from .dsh_theme import DSH_SUPPORTED_VERSIONS
from .inventory import expected_capabilities
from .editor_instance import validate_editor_instance
from .storage import atomic_write_text, validate_safe_component
from .typography import normalize_typography

APPEARANCE_POLICY = {
    "revision": "2026-12-23.v22",
    "palette_algorithm": "oklch-tonal-ramp-v3",
    "windows.EnableTransparency": 0,
    "windows.taskbar_custom_mode": "shell_dark_preserve_app_mode",
    "windows.single_value_surfaces": "mode_independent_seed_derived_with_idesktopwallpaper",
    "windows.scaling": "non_admin_text_scale_and_per_monitor_dpi",
    "antigravity.hub_surface": "mode_independent_seed_derived",
    "terminal": "system-following paired themes and schemes; solid profiles and unfocused appearances; adaptive PSReadLine colors",
    "chatgpt-app.appearanceTheme": "system",
    "matlab.MATLABTheme": "System",
    "matlab.contrast_guard": "body>=7.0;syntax>=4.5-across-surface-and-highlights",
    "chrome": "native_preferences_local_only_no_sync_toggle_mutation",
    "github-copilot": "preset_matched_system_following_sqlite_field_level",
    "deepseek-harness": "desktop_profile_system_mode_dual_token_bundle_managed_shutdown",
    "typography": "decoupled_optional_fields_and_non_admin_scaling",
    "live_process_shutdown": "graceful_3s_then_force_no_relaunch",
    "fonts": "manage_requested_dimensions_preserve_unspecified",
    "app_mode_auto_colorization_high_contrast": "preserve",
}


class PlanIntegrityError(ValueError):
    """Raised when a saved Plan no longer matches its recorded Hash."""


@dataclass(frozen=True)
class Plan:
    id: str
    seed_color: str | None
    mode: str
    targets: tuple[str, ...]
    created_at: str
    hash: str
    palettes: dict[str, dict[str, str]]
    field_capabilities: dict[str, dict[str, str]] = field(default_factory=dict)
    target_instances: dict[str, dict[str, Any]] = field(default_factory=dict)
    appearance_policy: dict[str, Any] = field(default_factory=lambda: dict(APPEARANCE_POLICY))
    typography: dict[str, Any] = field(default_factory=dict)

    @property
    def has_color(self) -> bool:
        return self.seed_color is not None

    @property
    def has_typography(self) -> bool:
        return bool(self.typography)

    def palette_for(self, mode: str) -> dict[str, str]:
        if mode not in {"light", "dark"}:
            raise ValueError(f"Unknown mode: {mode}")
        try:
            return dict(self.palettes[mode])
        except KeyError as error:
            raise ValueError(f"Plan is missing {mode} palette") from error

    def to_dict(self, include_hash: bool = True) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "id": self.id,
            "seed_color": self.seed_color,
            "mode": self.mode,
            "targets": list(self.targets),
            "palettes": {mode: dict(palette) for mode, palette in self.palettes.items()},
            "typography": dict(self.typography),
            "field_capabilities": {target: dict(fields) for target, fields in self.field_capabilities.items()},
            "target_instances": {target: dict(instance) for target, instance in self.target_instances.items()},
            "created_at": self.created_at,
            "appearance_policy": dict(self.appearance_policy),
        }
        if include_hash:
            payload["hash"] = self.hash
        return payload


def _canonical_json(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def compute_plan_hash(payload: Mapping[str, Any]) -> str:
    without_hash = dict(payload)
    without_hash.pop("hash", None)
    return hashlib.sha256(_canonical_json(without_hash).encode("utf-8")).hexdigest()


def _new_id(prefix: str) -> str:
    now = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{prefix}-{now}-{uuid.uuid4().hex[:6]}"


def copilot_preset_requires_opt_in(plan: Plan) -> bool:
    if not plan.has_color:
        return False
    instance = plan.target_instances.get("github-copilot", {})
    return instance.get("preset_outside_tolerance") is True and instance.get("allow_distant_preset") is not True


def copilot_preset_skip_message(plan: Plan) -> str:
    instance = plan.target_instances["github-copilot"]
    return (
        f"GitHub Copilot kept its current theme: {instance['preset_name']!r} exceeds the preset distance limit "
        f"(mean OKLab distance {instance['preset_score']:.3f}). "
        "Review the candidate in Preview; use --allow-distant-copilot-preset for a new Plan only if acceptable."
    )


def create_plan(
    seed_color: str | None,
    targets: Iterable[str],
    plan_id: str | None = None,
    created_at: datetime | None = None,
    mode: str = "dark",
    target_instances: Mapping[str, Mapping[str, Any]] | None = None,
    *,
    allow_distant_copilot_preset: bool = False,
    typography: Mapping[str, Any] | None = None,
) -> Plan:
    normalized_typography = normalize_typography(typography)
    normalized_seed: str | None = None
    palettes: dict[str, dict[str, str]] = {}
    if seed_color is not None:
        normalized_seed = "#" + "".join(f"{channel:02X}" for channel in parse_hex_color(seed_color))
    if normalized_seed is None and not normalized_typography:
        raise ValueError("At least one appearance dimension (--seed-color or typography/scaling options) is required")
    normalized_targets = tuple(sorted({
        validate_safe_component(target.strip(), "target")
        for target in targets
        if target.strip()
    }))
    if not normalized_targets:
        raise ValueError("At least one target is required")
    timestamp = (created_at or datetime.now(timezone.utc)).isoformat()
    safe_plan_id = validate_safe_component(plan_id, "plan_id") if plan_id else _new_id("plan")
    if mode not in {"light", "dark"}:
        raise ValueError("mode must be 'light' or 'dark'")
    if normalized_seed is not None:
        palettes = generate_mode_palettes(normalized_seed)
        coherence_errors = validate_mode_coherence(normalized_seed, palettes)
        if coherence_errors:
            raise ValueError("Generated palettes failed Mode coherence validation: " + "; ".join(coherence_errors))
    normalized_instances = {
        target: dict(instance)
        for target, instance in (target_instances or {}).items()
    }
    if normalized_seed is not None and "github-copilot" in normalized_targets:
        copilot_instance = normalized_instances.get("github-copilot")
        if isinstance(copilot_instance, dict) and copilot_instance.get("status") == "ok":
            matched_preset, matched_score = match_github_copilot_preset(normalized_seed, palettes=palettes)
            copilot_instance["preset_name"] = matched_preset.name
            distances = preset_distances(palettes, matched_preset)
            distant = matched_score > COPILOT_MAX_MEAN_DISTANCE or max(distances.values()) > COPILOT_MAX_ROLE_DISTANCE
            copilot_instance["preset_score"] = round(matched_score, 6)
            copilot_instance["preset_distances"] = {role: round(distance, 6) for role, distance in distances.items()}
            copilot_instance["preset_outside_tolerance"] = distant
            copilot_instance["allow_distant_preset"] = bool(allow_distant_copilot_preset)
            copilot_instance["preset_catalog_version"] = GITHUB_COPILOT_CATALOG_VERSION
            copilot_instance["light_bg"] = matched_preset.light_bg
            copilot_instance["dark_bg"] = matched_preset.dark_bg
    capabilities = expected_capabilities(
        normalized_targets,
        normalized_instances,
        has_color=normalized_seed is not None,
        typography=normalized_typography,
    )
    payload = {
        "id": safe_plan_id,
        "seed_color": normalized_seed,
        "mode": mode,
        "targets": list(normalized_targets),
        "palettes": palettes,
        "typography": normalized_typography,
        "field_capabilities": capabilities,
        "target_instances": normalized_instances,
        "created_at": timestamp,
        "appearance_policy": dict(APPEARANCE_POLICY),
    }
    return Plan(
        id=payload["id"],
        seed_color=payload["seed_color"],
        mode=payload["mode"],
        targets=normalized_targets,
        created_at=payload["created_at"],
        hash=compute_plan_hash(payload),
        palettes=palettes,
        field_capabilities=payload["field_capabilities"],
        target_instances=payload["target_instances"],
        typography=normalized_typography,
    )


def save_plan(plan: Plan, plans_dir: Path) -> Path:
    validate_safe_component(plan.id, "plan_id")
    payload = plan.to_dict(include_hash=False)
    computed_hash = compute_plan_hash(payload)
    if plan.hash and plan.hash != computed_hash:
        raise PlanIntegrityError(f"Plan Hash mismatch for {plan.id}")
    plan = replace(plan, hash=computed_hash)
    plans_dir.mkdir(parents=True, exist_ok=True)
    path = plans_dir / f"{plan.id}.json"
    atomic_write_text(path, _canonical_json(plan.to_dict()) + "\n")
    return path


def load_plan(plan_id: str, plans_dir: Path) -> Plan:
    validate_safe_component(plan_id, "plan_id")
    path = plans_dir / f"{plan_id}.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise FileNotFoundError(f"Plan not found: {plan_id}") from error
    if not isinstance(payload, dict):
        raise PlanIntegrityError(f"Plan payload must be an object for {plan_id}")
    if "palette" in payload:
        raise PlanIntegrityError(f"legacy single-palette Plan {plan_id} must be recreated through Preview")
    if payload.get("appearance_policy") != APPEARANCE_POLICY:
        raise PlanIntegrityError(f"Plan {plan_id} must be recreated through Preview for the current appearance policy")
    required = {"id", "seed_color", "mode", "targets", "palettes", "typography", "created_at", "hash", "target_instances"}
    missing = required - payload.keys()
    if missing:
        raise PlanIntegrityError(f"Plan is missing fields: {', '.join(sorted(missing))}")
    if payload.get("mode") not in {"light", "dark"}:
        raise PlanIntegrityError(f"Plan mode is invalid for {plan_id}")
    try:
        normalized_typography = normalize_typography(payload.get("typography"))
    except ValueError as error:
        raise PlanIntegrityError(f"Plan typography is invalid for {plan_id}: {error}") from error
    if payload.get("typography") != normalized_typography:
        raise PlanIntegrityError(f"Plan typography is not canonical for {plan_id}")
    seed_color = payload.get("seed_color")
    palettes = payload.get("palettes")
    if seed_color is None and not normalized_typography:
        raise PlanIntegrityError(f"Plan must specify seed_color or typography for {plan_id}")
    if seed_color is not None:
        if not isinstance(palettes, dict) or set(palettes) != {"light", "dark"}:
            raise PlanIntegrityError(f"Plan must contain exactly light and dark palettes for {plan_id}")
        try:
            parse_hex_color(seed_color)
        except ValueError as error:
            raise PlanIntegrityError(f"Plan Seed Color is invalid: {error}") from error
        required_palette_keys = set(REQUIRED_KEYS) | {"surface_subtle", "surface_raised"}
        for mode, palette in palettes.items():
            if not isinstance(palette, dict) or set(palette) < required_palette_keys:
                raise PlanIntegrityError(f"Plan {mode} palette is incomplete for {plan_id}")
            errors = validate_palette(palette, mode=mode)
            if errors:
                raise PlanIntegrityError(f"Plan {mode} palette is invalid: {'; '.join(errors)}")
        coherence_errors = validate_mode_coherence(seed_color, palettes)
        if coherence_errors:
            raise PlanIntegrityError(f"Plan palettes are incoherent for {plan_id}: {'; '.join(coherence_errors)}")
    else:
        if not isinstance(palettes, dict) or palettes:
            raise PlanIntegrityError(f"Typography-only Plan must have empty palettes for {plan_id}")
    expected_hash = payload.get("hash", "")
    actual_hash = compute_plan_hash(payload)
    if expected_hash != actual_hash:
        raise PlanIntegrityError(f"Plan Hash mismatch for {plan_id}")
    if payload["id"] != plan_id:
        raise PlanIntegrityError(f"Plan ID mismatch for {plan_id}")
    validate_safe_component(payload["id"], "plan_id")
    if not isinstance(payload["targets"], (list, tuple)) or any(not isinstance(target, str) for target in payload["targets"]):
        raise PlanIntegrityError(f"Plan targets are invalid for {plan_id}")
    for target in payload["targets"]:
        validate_safe_component(target, "target")
        if target == "codex":
            raise PlanIntegrityError(f"legacy target codex is no longer supported in Plan {plan_id}")
    payload["targets"] = tuple(payload["targets"])
    field_capabilities = payload.get("field_capabilities", expected_capabilities(payload["targets"]))
    if not isinstance(field_capabilities, dict):
        raise PlanIntegrityError(f"Plan field capabilities are invalid for {plan_id}")
    target_instances = payload.get("target_instances")
    if not isinstance(target_instances, dict):
        raise PlanIntegrityError(f"Plan target instances are invalid for {plan_id}")
    if "matlab" in payload["targets"] and "matlab" not in target_instances:
        raise PlanIntegrityError(f"Plan is missing frozen matlab target instance for {plan_id}")
    if "chrome" in payload["targets"] and "chrome" not in target_instances:
        raise PlanIntegrityError(f"Plan is missing frozen chrome target instance for {plan_id}")
    if "github-copilot" in payload["targets"] and "github-copilot" not in target_instances:
        raise PlanIntegrityError(f"Plan is missing frozen github-copilot target instance for {plan_id}")
    if "deepseek-harness" in payload["targets"] and "deepseek-harness" not in target_instances:
        raise PlanIntegrityError(f"Plan is missing frozen deepseek-harness target instance for {plan_id}")
    for target, instance in target_instances.items():
        validate_safe_component(target, "target")
        if target not in payload["targets"] or not isinstance(instance, dict):
            raise PlanIntegrityError(f"Plan target instance is invalid for {plan_id}")
        status = instance.get("status")
        if status not in {"ok", "skipped"}:
            raise PlanIntegrityError(f"Plan target instance status is invalid for {plan_id}")
        if target in {"vscode", "trae", "antigravity-ide"} and not validate_editor_instance(target, instance):
            raise PlanIntegrityError(f"Plan target instance paths are invalid for {plan_id}")
        required_instance_keys = (
            () if target == "windows"
            else ("settings_path",) if target == "terminal"
            else ("config_path", "storage_path") if target == "antigravity"
            else ("config_path",) if target == "chatgpt-app"
            else ("settings_path", "release") if target == "matlab"
            else ("preferences_path", "profile") if target == "chrome"
            else (("data_db_path", "preset_name") if seed_color is not None else ("data_db_path",)) if target == "github-copilot"
            else ("home", "executable") if target == "deepseek-harness"
            else ("executable", "settings_path", "extensions_dir")
        )
        if target not in {"vscode", "trae", "antigravity-ide"} and status == "ok" and any(not isinstance(instance.get(key), str) for key in required_instance_keys):
            raise PlanIntegrityError(f"Plan target instance paths are invalid for {plan_id}")
        if target == "chatgpt-app" and status == "ok":
            if not Path(str(instance["config_path"])).is_absolute():
                raise PlanIntegrityError(f"Plan chatgpt-app config_path must be absolute for {plan_id}")
        if target == "chrome" and status == "ok":
            if not Path(str(instance["preferences_path"])).is_absolute():
                raise PlanIntegrityError(f"Plan chrome preferences_path must be absolute for {plan_id}")
            if not str(instance["profile"]).strip():
                raise PlanIntegrityError(f"Plan chrome profile is invalid for {plan_id}")
        if target == "github-copilot" and status == "ok":
            if not Path(str(instance["data_db_path"])).is_absolute():
                raise PlanIntegrityError(f"Plan github-copilot data_db_path must be absolute for {plan_id}")
            if seed_color is not None:
                if str(instance["preset_name"]) not in GITHUB_COPILOT_PRESETS_BY_NAME:
                    raise PlanIntegrityError(f"Plan github-copilot preset_name is invalid for {plan_id}")
                preset = GITHUB_COPILOT_PRESETS_BY_NAME[str(instance["preset_name"])]
                distances = preset_distances(palettes, preset)
                mean_distance = sum(distances.values()) / len(distances)
                should_skip = mean_distance > COPILOT_MAX_MEAN_DISTANCE or max(distances.values()) > COPILOT_MAX_ROLE_DISTANCE
                if (
                    type(instance.get("allow_distant_preset")) is not bool
                    or instance.get("preset_outside_tolerance") is not should_skip
                    or instance.get("preset_score") != round(mean_distance, 6)
                    or instance.get("preset_distances") != {role: round(distance, 6) for role, distance in distances.items()}
                ):
                    raise PlanIntegrityError(f"Plan github-copilot preset distance policy is invalid for {plan_id}")
                schema_version = instance.get("schema_version")
                if type(schema_version) is not int or schema_version != THEME_SETTINGS_VERSION:
                    raise PlanIntegrityError(f"Plan github-copilot schema_version is invalid for {plan_id}")
                if instance.get("preset_catalog_version") != GITHUB_COPILOT_CATALOG_VERSION:
                    raise PlanIntegrityError(f"Plan github-copilot preset_catalog_version is invalid for {plan_id}")
        if target == "deepseek-harness" and status == "ok":
            if (
                not all(Path(instance[key]).is_absolute() for key in required_instance_keys)
                or instance.get("version") not in DSH_SUPPORTED_VERSIONS
                or type(instance.get("install_bundle")) is not bool
                or not re.fullmatch(r"[a-f0-9]{64}", str(instance.get("bundle_sha256", "")))
            ):
                raise PlanIntegrityError(f"Plan deepseek-harness instance is invalid for {plan_id}")
        if target == "matlab" and status == "ok":
            if not Path(str(instance["settings_path"])).is_absolute():
                raise PlanIntegrityError(f"Plan matlab settings_path must be absolute for {plan_id}")
            release_match = re.match(r"^R(\d{4})([ab])$", str(instance["release"]).strip(), re.IGNORECASE)
            if not release_match or int(release_match.group(1)) < 2025:
                raise PlanIntegrityError(f"Plan matlab release is invalid for {plan_id}")
        if target == "terminal" and any(
            key in instance and not isinstance(instance.get(key), str)
            for key in ("powershell_executable", "profile_path")
        ):
            raise PlanIntegrityError(f"Plan terminal instance paths are invalid for {plan_id}")
        if target == "terminal" and "native_correction" in instance:
            native = instance["native_correction"]
            if not isinstance(native, dict) or native.get("status") not in {"supported", "unsupported"}:
                raise PlanIntegrityError(f"Plan terminal capability is invalid for {plan_id}")
            if native["status"] == "supported" and any(not isinstance(native.get(key), str) or not native[key] for key in ("executable", "version")):
                raise PlanIntegrityError(f"Plan terminal capability evidence is missing for {plan_id}")
    expected = expected_capabilities(
        payload["targets"],
        target_instances,
        has_color=seed_color is not None,
        typography=normalized_typography,
    )
    if field_capabilities != expected:
        raise PlanIntegrityError(f"Plan {plan_id} field contract changed; recreate through Preview")
    return Plan(
        id=payload["id"],
        seed_color=payload["seed_color"],
        mode=payload["mode"],
        targets=payload["targets"],
        created_at=payload["created_at"],
        hash=payload["hash"],
        palettes=payload["palettes"],
        field_capabilities=field_capabilities,
        target_instances=target_instances,
        typography=normalized_typography,
    )
