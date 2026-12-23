from __future__ import annotations

import copy
import json
import os
import shutil
from pathlib import Path
from typing import Any, Mapping

from ..inventory import inventory_groups, inventory_report
from ..palette import mode_independent_surface
from ..plan import Plan
from ..storage import atomic_write_bytes, atomic_write_text
from .base import AdapterResult, field_capabilities

try:
    import winreg
except ImportError:  # pragma: no cover - production target is Windows.
    winreg = None

ANTIGRAVITY_CONFIG_SCHEMA_V1 = "antigravity-config-v1"
_PERSONALIZE_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
_SEED_KEYS = (
    "background",
    "primary",
    "foregroundOverride",
    "primaryForegroundOverride",
    "codeForegroundOverride",
)
_TYPEFACE_VALUES = frozenset({"system", "inter", "google-sans"})


def detect_windows_app_mode() -> str | None:
    if winreg is None:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _PERSONALIZE_KEY) as key:
            value = winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
    except OSError:
        return None
    return "light" if value == 1 else "dark" if value == 0 else None


def default_antigravity_config_path() -> Path:
    configured = os.environ.get("ONE_TONE_ANTIGRAVITY_CONFIG")
    if configured:
        return Path(configured)
    userprofile = os.environ.get("USERPROFILE")
    home = Path(userprofile) if userprofile else Path.home()
    return home / ".gemini" / "config" / "config.json"


def default_antigravity_storage_path() -> Path:
    configured = os.environ.get("ONE_TONE_ANTIGRAVITY_STORAGE")
    if configured:
        return Path(configured)
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "Antigravity" / "app_storage.json"
    userprofile = os.environ.get("USERPROFILE")
    home = Path(userprofile) if userprofile else Path.home()
    return home / "AppData" / "Roaming" / "Antigravity" / "app_storage.json"


def _seed_values(palette: Mapping[str, str]) -> dict[str, str]:
    return {
        "background": palette["surface"],
        "primary": palette["accent"],
        "foregroundOverride": palette["foreground"],
        "primaryForegroundOverride": palette["accent_foreground"],
        "codeForegroundOverride": palette["accent_text"],
    }


def _generated_values(plan: Plan) -> dict[str, Any]:
    values: dict[str, Any] = {}
    if plan.has_color and plan.seed_color is not None:
        values["userSettings.themeMode"] = "THEME_MODE_INHERIT"
        values["hubSurfaceBackgroundColor"] = mode_independent_surface(plan.seed_color)
        for table, mode in (("customThemeSeedsLight", "light"), ("customThemeSeedsDark", "dark")):
            for key, value in _seed_values(plan.palette_for(mode)).items():
                values[f"userSettings.{table}.{key}"] = value
    if plan.has_typography:
        if plan.typography.get("ui_font_size") is not None:
            size = int(plan.typography["ui_font_size"])
            values["userSettings.fontSize"] = size
            values["jetski.fontSize"] = str(size)
        if plan.typography.get("antigravity_font") is not None:
            values["jetski.typeface"] = str(plan.typography["antigravity_font"])
    return values


def _load_json_object(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _is_valid_config_payload(payload: dict[str, Any]) -> bool:
    user_settings = payload.get("userSettings")
    if user_settings is not None and not isinstance(user_settings, dict):
        return False
    if isinstance(user_settings, dict):
        theme_mode = user_settings.get("themeMode")
        if theme_mode is not None and not isinstance(theme_mode, str):
            return False
        for table in ("customThemeSeedsLight", "customThemeSeedsDark"):
            seeds = user_settings.get(table)
            if seeds is not None and not isinstance(seeds, dict):
                return False
            if isinstance(seeds, dict) and any(
                key in seeds and not isinstance(seeds[key], str) for key in _SEED_KEYS
            ):
                return False
    return True


def _is_valid_storage_payload(payload: dict[str, Any]) -> bool:
    hub_color = payload.get("hubSurfaceBackgroundColor")
    if hub_color is not None and not isinstance(hub_color, str):
        return False
    typeface = payload.get("jetski.typeface")
    if typeface is not None and not isinstance(typeface, str):
        return False
    font_size = payload.get("jetski.fontSize")
    if font_size is not None and not isinstance(font_size, (str, int)):
        return False
    return True


class AntigravityAdapter:
    target = "antigravity"

    def __init__(
        self,
        config_path: Path | None = None,
        storage_path: Path | None = None,
        target_instance: Mapping[str, Any] | None = None,
    ) -> None:
        instance = dict(target_instance or {})
        self.config_path = Path(str(instance["config_path"])) if instance.get("config_path") else (config_path or default_antigravity_config_path())
        self.storage_path = Path(str(instance["storage_path"])) if instance.get("storage_path") else (storage_path or default_antigravity_storage_path())
        self._last_managed: dict[str, Any] | None = None

    def _inspect(self) -> tuple[bool, dict[str, Any] | None, dict[str, Any] | None, str]:
        config_exists = self.config_path.is_file()
        storage_exists = self.storage_path.is_file()
        if not config_exists and not storage_exists:
            return False, None, None, f"Antigravity config not found: {self.config_path}"
        config_payload: dict[str, Any] = {}
        if config_exists:
            loaded = _load_json_object(self.config_path)
            if loaded is None or not _is_valid_config_payload(loaded):
                return False, None, None, f"Antigravity config.json does not match {ANTIGRAVITY_CONFIG_SCHEMA_V1}"
            config_payload = loaded
        storage_payload: dict[str, Any] = {}
        if storage_exists:
            loaded = _load_json_object(self.storage_path)
            if loaded is None or not _is_valid_storage_payload(loaded):
                return False, None, None, f"Antigravity app_storage.json does not match {ANTIGRAVITY_CONFIG_SCHEMA_V1}"
            storage_payload = loaded
        return True, config_payload, storage_payload, "verified"

    def target_instance(self) -> dict[str, Any]:
        ok, _, _, reason = self._inspect()
        if not ok:
            return {"status": "skipped", "reason": reason}
        return {
            "status": "ok",
            "config_path": str(self.config_path),
            "storage_path": str(self.storage_path),
        }

    def _metadata(self, plan: Plan | None = None, status: str = "supported") -> dict[str, Any]:
        statuses = {
            name: status if capability == "supported" else capability
            for name, capability in field_capabilities(self.target).items()
        }
        values = _generated_values(plan) if plan else {}
        return {
            "field_capabilities": statuses,
            "generated_values": values,
            "field_inventory": inventory_report(self.target, statuses, values),
            "field_groups": inventory_groups(self.target, statuses, values),
            "target_instance": self.target_instance(),
            "rendering_verification": "untested",
        }

    def detect(self) -> AdapterResult:
        ok, _, _, reason = self._inspect()
        if not ok:
            return AdapterResult(self.target, "skipped", False, False, reason)
        return AdapterResult(
            self.target,
            "ok",
            False,
            True,
            f"verified Antigravity config: {self.config_path}; storage: {self.storage_path}; rendering untested",
            version=ANTIGRAVITY_CONFIG_SCHEMA_V1,
            metadata=self._metadata(),
        )

    def snapshot(self, backup_dir: Path) -> AdapterResult:
        ok, config_payload, storage_payload, reason = self._inspect()
        if not ok or config_payload is None or storage_payload is None:
            return AdapterResult(self.target, "skipped", False, False, reason)
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            config_exists = self.config_path.is_file()
            storage_exists = self.storage_path.is_file()
            user_settings = config_payload.get("userSettings") if isinstance(config_payload.get("userSettings"), dict) else {}
            config_containers = {
                "userSettings": isinstance(config_payload.get("userSettings"), dict),
                "customThemeSeedsLight": isinstance(user_settings.get("customThemeSeedsLight"), dict),
                "customThemeSeedsDark": isinstance(user_settings.get("customThemeSeedsDark"), dict),
            }
            config_entries: dict[str, Any] = {
                "userSettings.themeMode": (
                    {"existed": True, "value": copy.deepcopy(user_settings["themeMode"])}
                    if "themeMode" in user_settings
                    else {"existed": False}
                ),
                "userSettings.fontSize": (
                    {"existed": True, "value": copy.deepcopy(user_settings["fontSize"])}
                    if "fontSize" in user_settings
                    else {"existed": False}
                ),
            }
            for table in ("customThemeSeedsLight", "customThemeSeedsDark"):
                seeds = user_settings.get(table) if isinstance(user_settings.get(table), dict) else {}
                for key in _SEED_KEYS:
                    dotted = f"userSettings.{table}.{key}"
                    config_entries[dotted] = (
                        {"existed": True, "value": copy.deepcopy(seeds[key])}
                        if key in seeds
                        else {"existed": False}
                    )
            storage_entries = {
                key: (
                    {"existed": True, "value": copy.deepcopy(storage_payload[key])}
                    if key in storage_payload
                    else {"existed": False}
                )
                for key in ("hubSurfaceBackgroundColor", "jetski.fontSize", "jetski.typeface")
            }
            state = {
                "schema": ANTIGRAVITY_CONFIG_SCHEMA_V1,
                "config_exists": config_exists,
                "storage_exists": storage_exists,
                "config_containers": config_containers,
                "config_entries": config_entries,
                "storage_entries": storage_entries,
            }
            atomic_write_text(backup_dir / "antigravity-state.json", json.dumps(state, ensure_ascii=False, sort_keys=True))
            if config_exists:
                shutil.copy2(self.config_path, backup_dir / "antigravity-config.json")
            if storage_exists:
                shutil.copy2(self.storage_path, backup_dir / "antigravity-storage.json")
            return AdapterResult(
                self.target,
                "ok",
                False,
                True,
                "Antigravity config and storage snapshot saved",
                version=ANTIGRAVITY_CONFIG_SCHEMA_V1,
                metadata={"target_instance": self.target_instance()},
            )
        except OSError as error:
            return AdapterResult(self.target, "failed", False, False, f"Antigravity snapshot failed: {error}", version=ANTIGRAVITY_CONFIG_SCHEMA_V1)

    def apply(self, plan: Plan) -> AdapterResult:
        return self._apply_impl(plan, backup_dir=None)

    def apply_with_backup(self, plan: Plan, backup_dir: Path) -> AdapterResult:
        return self._apply_impl(plan, backup_dir=backup_dir)

    def _apply_impl(self, plan: Plan, *, backup_dir: Path | None) -> AdapterResult:
        ok, config_payload, storage_payload, reason = self._inspect()
        if not ok or config_payload is None or storage_payload is None:
            return AdapterResult(self.target, "skipped", False, False, reason)
        want_color = plan.has_color and plan.seed_color is not None
        want_font_size = plan.has_typography and plan.typography.get("ui_font_size") is not None
        want_typeface = plan.has_typography and plan.typography.get("antigravity_font") is not None
        if not (want_color or want_font_size or want_typeface):
            return AdapterResult(
                self.target,
                "skipped",
                False,
                False,
                "Antigravity has no applicable fields for this Plan (supports discrete presets: system, inter, google-sans)",
                version=ANTIGRAVITY_CONFIG_SCHEMA_V1,
                metadata=self._metadata(plan, "skipped"),
            )
        try:
            updated_config = copy.deepcopy(config_payload)
            updated_storage = copy.deepcopy(storage_payload)
            touched_config = False
            touched_storage = False
            if want_color and plan.seed_color is not None:
                user_settings = dict(updated_config.get("userSettings") or {})
                user_settings["themeMode"] = "THEME_MODE_INHERIT"
                for table, mode in (("customThemeSeedsLight", "light"), ("customThemeSeedsDark", "dark")):
                    existing_seeds = dict(user_settings.get(table) or {})
                    existing_seeds.update(_seed_values(plan.palette_for(mode)))
                    user_settings[table] = existing_seeds
                updated_config["userSettings"] = user_settings
                updated_storage["hubSurfaceBackgroundColor"] = mode_independent_surface(plan.seed_color)
                touched_config = True
                touched_storage = True
            if want_font_size:
                size = int(plan.typography["ui_font_size"])
                user_settings = dict(updated_config.get("userSettings") or {})
                user_settings["fontSize"] = size
                updated_config["userSettings"] = user_settings
                updated_storage["jetski.fontSize"] = str(size)
                touched_config = True
                touched_storage = True
            if want_typeface:
                updated_storage["jetski.typeface"] = str(plan.typography["antigravity_font"])
                touched_storage = True

            managed = {"color": want_color, "font_size": want_font_size, "typeface": want_typeface}
            self._last_managed = managed
            if backup_dir is not None:
                atomic_write_text(backup_dir / "antigravity-managed.json", json.dumps(managed, sort_keys=True))

            if touched_config:
                self.config_path.parent.mkdir(parents=True, exist_ok=True)
                atomic_write_text(self.config_path, json.dumps(updated_config, ensure_ascii=False, indent=2) + "\n")
            if touched_storage:
                self.storage_path.parent.mkdir(parents=True, exist_ok=True)
                atomic_write_text(self.storage_path, json.dumps(updated_storage, ensure_ascii=False, indent=2) + "\n")
            unsupported_sans = bool(plan.typography.get("sans_font") and not want_typeface)
            status = "partial" if unsupported_sans else "ok"
            msg = "Antigravity theme/typography updated"
            if unsupported_sans:
                msg += "; arbitrary sans_font unsupported (use --antigravity-font for system/inter/google-sans)"
            return AdapterResult(
                self.target,
                status,
                True,
                False,
                msg,
                version=ANTIGRAVITY_CONFIG_SCHEMA_V1,
                metadata=self._metadata(plan, "applied"),
            )
        except OSError as error:
            return AdapterResult(self.target, "failed", False, False, f"Antigravity apply failed: {error}", version=ANTIGRAVITY_CONFIG_SCHEMA_V1)

    def verify(self, plan: Plan) -> AdapterResult:
        ok, config_payload, storage_payload, reason = self._inspect()
        if not ok or config_payload is None or storage_payload is None:
            return AdapterResult(self.target, "skipped", False, False, reason)
        want_color = plan.has_color and plan.seed_color is not None
        want_font_size = plan.has_typography and plan.typography.get("ui_font_size") is not None
        want_typeface = plan.has_typography and plan.typography.get("antigravity_font") is not None
        if not (want_color or want_font_size or want_typeface):
            return AdapterResult(
                self.target,
                "skipped",
                False,
                False,
                "Antigravity has no applicable fields for this Plan",
                version=ANTIGRAVITY_CONFIG_SCHEMA_V1,
                metadata=self._metadata(plan, "skipped"),
            )
        user_settings = config_payload.get("userSettings")
        verified = True
        if want_color and plan.seed_color is not None:
            verified = verified and isinstance(user_settings, dict) and user_settings.get("themeMode") == "THEME_MODE_INHERIT"
            for table, mode in (("customThemeSeedsLight", "light"), ("customThemeSeedsDark", "dark")):
                seeds = user_settings.get(table) if isinstance(user_settings, dict) else None
                expected = _seed_values(plan.palette_for(mode))
                verified = verified and isinstance(seeds, dict) and all(seeds.get(key) == value for key, value in expected.items())
            # Antigravity replaces the startup fallback with the rendered background.
            hub_colors = (
                mode_independent_surface(plan.seed_color),
                plan.palette_for("light")["surface"],
                plan.palette_for("dark")["surface"],
            )
            verified = verified and storage_payload.get("hubSurfaceBackgroundColor") in hub_colors
        if want_font_size:
            expected_size = int(plan.typography["ui_font_size"])
            verified = verified and isinstance(user_settings, dict) and user_settings.get("fontSize") == expected_size
            verified = verified and str(storage_payload.get("jetski.fontSize")) == str(expected_size)
        if want_typeface:
            verified = verified and storage_payload.get("jetski.typeface") == str(plan.typography["antigravity_font"])
        unsupported_sans = bool(plan.typography.get("sans_font") and not want_typeface)
        status = ("partial" if unsupported_sans else "ok") if verified else "failed"
        return AdapterResult(
            self.target,
            status,
            False,
            verified,
            "Antigravity configuration verified; rendering untested" if verified else "Antigravity config or storage does not match Plan; rendering untested",
            version=ANTIGRAVITY_CONFIG_SCHEMA_V1,
            metadata=self._metadata(plan, "verified" if verified else "failed"),
        )

    def rollback(self, backup_dir: Path, metadata: Mapping[str, Any] | None = None) -> AdapterResult:
        state_path = backup_dir / "antigravity-state.json"
        if not state_path.is_file():
            return AdapterResult(self.target, "failed", False, False, "Antigravity backup state not found", version=ANTIGRAVITY_CONFIG_SCHEMA_V1)
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            managed_path = backup_dir / "antigravity-managed.json"
            if managed_path.is_file():
                managed = json.loads(managed_path.read_text(encoding="utf-8"))
            elif self._last_managed is not None:
                managed = dict(self._last_managed)
            else:
                managed = {"color": True, "font_size": False, "typeface": False}
            restore_color = bool(managed.get("color", False))
            restore_font_size = bool(managed.get("font_size", False))
            restore_typeface = bool(managed.get("typeface", False))

            config_backup = backup_dir / "antigravity-config.json"
            storage_backup = backup_dir / "antigravity-storage.json"
            config_entries = state.get("config_entries")
            storage_entries = state.get("storage_entries")
            config_containers = state.get("config_containers") or {}

            if isinstance(config_entries, dict) and isinstance(storage_entries, dict):
                current_config = _load_json_object(self.config_path) if self.config_path.is_file() else {}
                if current_config is None:
                    return AdapterResult(self.target, "failed", False, False, "Antigravity rollback aborted: current config.json is invalid", version=ANTIGRAVITY_CONFIG_SCHEMA_V1)
                current_storage = _load_json_object(self.storage_path) if self.storage_path.is_file() else {}
                if current_storage is None:
                    return AdapterResult(self.target, "failed", False, False, "Antigravity rollback aborted: current app_storage.json is invalid", version=ANTIGRAVITY_CONFIG_SCHEMA_V1)
                restored_config = copy.deepcopy(current_config)
                user_settings = dict(restored_config.get("userSettings") or {}) if isinstance(restored_config.get("userSettings"), dict) else {}
                if restore_color:
                    tm_state = config_entries.get("userSettings.themeMode") or {}
                    if tm_state.get("existed"):
                        user_settings["themeMode"] = copy.deepcopy(tm_state["value"])
                    else:
                        user_settings.pop("themeMode", None)
                    for table in ("customThemeSeedsLight", "customThemeSeedsDark"):
                        seeds = dict(user_settings.get(table) or {}) if isinstance(user_settings.get(table), dict) else {}
                        for key in _SEED_KEYS:
                            entry = config_entries.get(f"userSettings.{table}.{key}") or {}
                            if entry.get("existed"):
                                seeds[key] = copy.deepcopy(entry["value"])
                            else:
                                seeds.pop(key, None)
                        if seeds or config_containers.get(table) is True:
                            user_settings[table] = seeds
                        else:
                            user_settings.pop(table, None)
                if restore_font_size:
                    fs_state = config_entries.get("userSettings.fontSize") or {}
                    if fs_state.get("existed"):
                        user_settings["fontSize"] = copy.deepcopy(fs_state["value"])
                    else:
                        user_settings.pop("fontSize", None)
                if restore_color or restore_font_size:
                    if user_settings or config_containers.get("userSettings") is True:
                        restored_config["userSettings"] = user_settings
                    else:
                        restored_config.pop("userSettings", None)

                restored_storage = copy.deepcopy(current_storage)
                storage_keys_to_restore: list[str] = []
                if restore_color:
                    storage_keys_to_restore.append("hubSurfaceBackgroundColor")
                if restore_font_size:
                    storage_keys_to_restore.append("jetski.fontSize")
                if restore_typeface:
                    storage_keys_to_restore.append("jetski.typeface")
                for key in storage_keys_to_restore:
                    entry = storage_entries.get(key) or {}
                    if entry.get("existed"):
                        restored_storage[key] = copy.deepcopy(entry["value"])
                    else:
                        restored_storage.pop(key, None)

                config_restored = True
                if restore_color or restore_font_size:
                    if not state.get("config_exists") and not restored_config:
                        if self.config_path.exists():
                            self.config_path.unlink()
                        config_restored = not self.config_path.exists()
                    else:
                        atomic_write_text(self.config_path, json.dumps(restored_config, ensure_ascii=False, indent=2) + "\n")
                        verified_cfg = _load_json_object(self.config_path)
                        verified_us = verified_cfg.get("userSettings") if isinstance(verified_cfg, dict) and isinstance(verified_cfg.get("userSettings"), dict) else {}
                        config_restored = verified_cfg is not None
                        if restore_color:
                            tm_state = config_entries.get("userSettings.themeMode") or {}
                            config_restored = config_restored and (
                                (verified_us.get("themeMode") == tm_state.get("value"))
                                if tm_state.get("existed")
                                else ("themeMode" not in verified_us)
                            ) and all(
                                (
                                    isinstance(verified_us.get(table), dict)
                                    and key in verified_us[table]
                                    and verified_us[table][key] == config_entries[f"userSettings.{table}.{key}"]["value"]
                                )
                                if (config_entries.get(f"userSettings.{table}.{key}") or {}).get("existed")
                                else (
                                    not isinstance(verified_us.get(table), dict)
                                    or key not in verified_us[table]
                                )
                                for table in ("customThemeSeedsLight", "customThemeSeedsDark")
                                for key in _SEED_KEYS
                            )
                        if restore_font_size:
                            fs_state = config_entries.get("userSettings.fontSize") or {}
                            config_restored = config_restored and (
                                ("fontSize" in verified_us and verified_us["fontSize"] == fs_state["value"])
                                if fs_state.get("existed")
                                else ("fontSize" not in verified_us)
                            )

                storage_restored = True
                if storage_keys_to_restore:
                    if not state.get("storage_exists") and not restored_storage:
                        if self.storage_path.exists():
                            self.storage_path.unlink()
                        storage_restored = not self.storage_path.exists()
                    else:
                        atomic_write_text(self.storage_path, json.dumps(restored_storage, ensure_ascii=False, indent=2) + "\n")
                        verified_storage = _load_json_object(self.storage_path)
                        storage_restored = verified_storage is not None and all(
                            (key in verified_storage and verified_storage[key] == (storage_entries.get(key) or {}).get("value"))
                            if (storage_entries.get(key) or {}).get("existed")
                            else (key not in verified_storage)
                            for key in storage_keys_to_restore
                        )
                restored = config_restored and storage_restored
            else:
                if state.get("config_exists"):
                    if not config_backup.is_file():
                        return AdapterResult(self.target, "failed", False, False, "Antigravity config backup not found", version=ANTIGRAVITY_CONFIG_SCHEMA_V1)
                    atomic_write_bytes(self.config_path, config_backup.read_bytes())
                elif self.config_path.exists():
                    self.config_path.unlink()
                if state.get("storage_exists"):
                    if not storage_backup.is_file():
                        return AdapterResult(self.target, "failed", False, False, "Antigravity storage backup not found", version=ANTIGRAVITY_CONFIG_SCHEMA_V1)
                    atomic_write_bytes(self.storage_path, storage_backup.read_bytes())
                elif self.storage_path.exists():
                    self.storage_path.unlink()
                config_restored = (
                    (self.config_path.is_file() and self.config_path.read_bytes() == config_backup.read_bytes())
                    if state.get("config_exists")
                    else not self.config_path.exists()
                )
                storage_restored = (
                    (self.storage_path.is_file() and self.storage_path.read_bytes() == storage_backup.read_bytes())
                    if state.get("storage_exists")
                    else not self.storage_path.exists()
                )
                restored = config_restored and storage_restored
            return AdapterResult(
                self.target,
                "ok" if restored else "failed",
                True,
                restored,
                "Antigravity config and storage restored" if restored else "Antigravity restore verification failed",
                version=ANTIGRAVITY_CONFIG_SCHEMA_V1,
            )
        except (OSError, json.JSONDecodeError) as error:
            return AdapterResult(self.target, "failed", False, False, f"Antigravity rollback failed: {error}", version=ANTIGRAVITY_CONFIG_SCHEMA_V1)
