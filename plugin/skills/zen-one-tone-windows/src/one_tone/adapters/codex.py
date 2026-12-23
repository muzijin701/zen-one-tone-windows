from __future__ import annotations

import json
import os
import shutil
import tomllib
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

import tomlkit
from tomlkit.exceptions import TOMLKitError

from ..plan import Plan
from ..inventory import inventory_groups, inventory_report
from ..storage import atomic_write_text
from ..typography import clamp_chatgpt_font_size
from .base import AdapterResult, field_capabilities

CHATGPT_APP_CONFIG_SCHEMA_V1 = "chatgpt-app-config-v1"
_THEME_TABLES = (
    "desktop.appearanceLightChromeTheme",
    "desktop.appearanceDarkChromeTheme",
)
_THEME_FIELDS = ("accent", "ink", "surface")
_SEMANTIC_FIELDS = ("diffAdded", "diffRemoved", "skill")


def default_codex_config_path() -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home:
        return Path(codex_home) / "config.toml"
    userprofile = os.environ.get("USERPROFILE")
    home = Path(userprofile) if userprofile else Path.home()
    return home / ".codex" / "config.toml"


def _read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def _load_payload(path: Path) -> tuple[str, dict[str, Any]] | None:
    try:
        text = _read_text(path)
        payload = tomllib.loads(text)
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        return None
    return text, payload


def _is_v1_payload(payload: object) -> bool:
    if not isinstance(payload, dict):
        return False
    desktop = payload.get("desktop")
    if not isinstance(desktop, dict):
        return False
    appearance_theme = desktop.get("appearanceTheme")
    if appearance_theme is not None and appearance_theme not in ("dark", "light", "system"):
        return False
    for size_key in ("sansFontSize", "pagesFontSize", "codeFontSize"):
        if size_key in desktop and (not isinstance(desktop[size_key], int) or isinstance(desktop[size_key], bool)):
            return False
    for table_name in ("appearanceLightChromeTheme", "appearanceDarkChromeTheme"):
        if table_name not in desktop:
            continue
        theme = desktop.get(table_name)
        if not isinstance(theme, dict):
            return False
        if any(key in theme and not isinstance(theme.get(key), str) for key in _THEME_FIELDS):
            return False
        if "accentSource" in theme and not isinstance(theme.get("accentSource"), str):
            return False
        if "contrast" in theme and (not isinstance(theme.get("contrast"), (int, float)) or isinstance(theme.get("contrast"), bool)):
            return False
        if "opaqueWindows" in theme and not isinstance(theme.get("opaqueWindows"), bool):
            return False
        for optional_table in ("fonts", "semanticColors"):
            value = theme.get(optional_table)
            if value is not None and not isinstance(value, dict):
                return False
        semantic = theme.get("semanticColors")
        if isinstance(semantic, dict) and any(
            key in semantic and not isinstance(semantic[key], str) for key in _SEMANTIC_FIELDS
        ):
            return False
    return True


def locate_verified_codex_config(explicit_path: Path | None = None) -> Path | None:
    path = explicit_path or default_codex_config_path()
    loaded = _load_payload(path) if path.is_file() else None
    if loaded is None or not _is_v1_payload(loaded[1]):
        return None
    return path


def _skip_result(message: str) -> AdapterResult:
    return AdapterResult("chatgpt-app", "skipped", False, False, message)


def _plan_updates(plan: Plan) -> dict[str, dict[str, Any]]:
    updates: dict[str, dict[str, Any]] = {}
    if plan.has_color:
        updates.update(_theme_updates(plan.palettes))
    if plan.has_typography:
        desktop_updates = updates.setdefault("desktop", {})
        if plan.typography.get("ui_font_size") is not None:
            size = clamp_chatgpt_font_size(int(plan.typography["ui_font_size"]))
            desktop_updates["sansFontSize"] = size
            desktop_updates["pagesFontSize"] = size
        if plan.typography.get("code_font_size") is not None:
            desktop_updates["codeFontSize"] = clamp_chatgpt_font_size(int(plan.typography["code_font_size"]))
        if not desktop_updates:
            updates.pop("desktop", None)
        font_updates: dict[str, str] = {}
        if plan.typography.get("sans_font"):
            font_updates["ui"] = str(plan.typography["sans_font"])
        if plan.typography.get("mono_font"):
            font_updates["code"] = str(plan.typography["mono_font"])
        if font_updates:
            for table_name in _THEME_TABLES:
                updates[f"{table_name}.fonts"] = dict(font_updates)
    return updates


def _generated_values(plan: Plan) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for table, entries in _plan_updates(plan).items():
        prefix = table.removeprefix("desktop.") if table != "desktop" else ""
        for key, value in entries.items():
            values[f"{prefix}.{key}" if prefix else key] = value
    return values


def _theme_metadata(plan: Plan | None = None, status: str = "supported", *, target_instance: Mapping[str, Any] | None = None) -> dict[str, Any]:
    statuses = {name: status if capability == "supported" else capability for name, capability in field_capabilities("chatgpt-app").items()}
    values = _generated_values(plan) if plan else {}
    metadata: dict[str, Any] = {
        "field_capabilities": statuses,
        "generated_values": values,
        "field_inventory": inventory_report("chatgpt-app", statuses, values),
        "field_groups": inventory_groups("chatgpt-app", statuses, values),
        "rendering_verification": "untested",
        "embedded_terminal": {
            "status": "unsupported",
            "reason": "The embedded terminal uses an independent xterm/CSS theme; no verified user setting exposes its ANSI table or minimumContrastRatio",
        },
    }
    if target_instance is not None:
        metadata["target_instance"] = dict(target_instance)
    return metadata


def _theme_updates(palettes: Mapping[str, Mapping[str, str]]) -> dict[str, dict[str, Any]]:
    updates: dict[str, dict[str, Any]] = {"desktop": {"appearanceTheme": "system"}}
    for table_name, mode in zip(_THEME_TABLES, ("light", "dark")):
        palette = palettes[mode]
        updates[table_name] = {
            "accent": palette["accent"],
            "accentSource": "custom",
            "contrast": 100,
            "ink": palette["foreground"],
            "opaqueWindows": True,
            "surface": palette["surface"],
        }
        updates[f"{table_name}.semanticColors"] = {
            "diffAdded": palette["success_text"],
            "diffRemoved": palette["error_text"],
            "skill": palette["accent_text"],
        }
    return updates


def _missing_font_tables(payload: dict[str, Any]) -> tuple[str, ...]:
    desktop = payload["desktop"]
    return tuple(
        table_name
        for table_name in _THEME_TABLES
        if not isinstance(desktop.get(table_name.split(".", 1)[1]), dict)
        or "fonts" not in desktop[table_name.split(".", 1)[1]]
    )


def _restore_items(current, original, keys: tuple[str, ...]) -> None:
    for key in keys:
        if key in original:
            if key not in current or current[key] != original[key]:
                current[key] = deepcopy(original.item(key))
        else:
            current.pop(key, None)


def _restore_theme(current, original, name: str, *, restore_color: bool = True, font_keys: tuple[str, ...] = ()) -> None:
    if name not in current and name not in original:
        return
    baseline = original.get(name, tomlkit.table())
    theme = current.setdefault(name, tomlkit.table())
    if restore_color:
        _restore_items(theme, baseline, (*_THEME_FIELDS, "accentSource", "contrast", "opaqueWindows"))
        if "semanticColors" in theme or "semanticColors" in baseline:
            semantic = theme.setdefault("semanticColors", tomlkit.table())
            _restore_items(semantic, baseline.get("semanticColors", tomlkit.table()), _SEMANTIC_FIELDS)
            if "semanticColors" not in baseline and not semantic:
                del theme["semanticColors"]
    if font_keys and ("fonts" in theme or "fonts" in baseline):
        fonts = theme.setdefault("fonts", tomlkit.table())
        _restore_items(fonts, baseline.get("fonts", tomlkit.table()), font_keys)
    if "fonts" not in baseline and "fonts" in theme and not theme["fonts"]:
        del theme["fonts"]
    if name not in original and not theme:
        del current[name]


def _matches_plan(payload: dict[str, Any], plan: Plan) -> bool:
    desktop = payload["desktop"]
    updates = _plan_updates(plan)
    for key, value in updates.get("desktop", {}).items():
        if desktop.get(key) != value:
            return False
    if plan.has_color:
        for full_table_name in _THEME_TABLES:
            theme = desktop.get(full_table_name.split(".", 1)[1])
            if not isinstance(theme, dict):
                return False
            expected = updates[full_table_name]
            if any(theme.get(key) != value for key, value in expected.items()):
                return False
            if not isinstance(theme.get("fonts"), dict):
                return False
            semantic = theme.get("semanticColors")
            expected_semantic = updates[f"{full_table_name}.semanticColors"]
            if not isinstance(semantic, dict) or any(semantic.get(key) != value for key, value in expected_semantic.items()):
                return False
    for full_table_name in _THEME_TABLES:
        font_expected = updates.get(f"{full_table_name}.fonts")
        if font_expected:
            theme = desktop.get(full_table_name.split(".", 1)[1])
            fonts = theme.get("fonts") if isinstance(theme, dict) else None
            if not isinstance(fonts, dict) or any(fonts.get(key) != value for key, value in font_expected.items()):
                return False
    return True


class CodexAdapter:
    target = "chatgpt-app"

    def __init__(self, config_path: Path | None = None, *, target_instance: Mapping[str, Any] | None = None) -> None:
        self._frozen_instance: dict[str, Any] | None = dict(target_instance) if target_instance is not None else None
        self._last_managed: dict[str, Any] | None = None
        if self._frozen_instance is not None:
            raw_path = self._frozen_instance.get("config_path")
            if self._frozen_instance.get("status") == "ok" and isinstance(raw_path, str) and raw_path and Path(raw_path).is_absolute():
                self.config_path: Path | None = Path(raw_path)
            else:
                self.config_path = None
        else:
            self.config_path = locate_verified_codex_config(config_path)

    def target_instance(self) -> dict[str, Any]:
        if self._frozen_instance is not None:
            return dict(self._frozen_instance)
        document = self._document()
        if self.config_path is None or document is None:
            return {"status": "skipped", "reason": f"ChatGPT App config.toml does not match {CHATGPT_APP_CONFIG_SCHEMA_V1}"}
        return {"status": "ok", "config_path": str(self.config_path.resolve())}

    def _document(self) -> tuple[str, dict[str, Any]] | None:
        if self.config_path is None:
            return None
        loaded = _load_payload(self.config_path)
        if loaded is None or not _is_v1_payload(loaded[1]):
            return None
        return loaded

    def detect(self) -> AdapterResult:
        if self.config_path is None:
            return _skip_result(f"ChatGPT App config.toml does not match {CHATGPT_APP_CONFIG_SCHEMA_V1}")
        document = self._document()
        if document is None:
            return _skip_result(f"ChatGPT App config.toml does not match {CHATGPT_APP_CONFIG_SCHEMA_V1}")
        missing_font_tables = _missing_font_tables(document[1])
        repair_message = (
            f"; Apply will add {', '.join(f'{table}.fonts' for table in missing_font_tables)}"
            if missing_font_tables
            else ""
        )
        return AdapterResult(
            self.target,
            "ok",
            False,
            not missing_font_tables,
            f"verified ChatGPT App config.toml: {self.config_path}{repair_message}; embedded terminal unsupported; rendering untested",
            version=CHATGPT_APP_CONFIG_SCHEMA_V1,
            metadata=_theme_metadata(target_instance=self.target_instance()),
        )

    def snapshot(self, backup_dir: Path) -> AdapterResult:
        if self._document() is None or self.config_path is None:
            return _skip_result(f"ChatGPT App config.toml does not match {CHATGPT_APP_CONFIG_SCHEMA_V1}")
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.config_path, backup_dir / "codex-config.toml")
            return AdapterResult(
                self.target,
                "ok",
                False,
                True,
                "ChatGPT App config.toml snapshot saved",
                version=CHATGPT_APP_CONFIG_SCHEMA_V1,
                metadata={"target_instance": self.target_instance()},
            )
        except OSError as error:
            return AdapterResult(self.target, "failed", False, False, f"ChatGPT App snapshot failed: {error}", version=CHATGPT_APP_CONFIG_SCHEMA_V1)

    def apply(self, plan: Plan) -> AdapterResult:
        return self._apply_impl(plan, backup_dir=None)

    def apply_with_backup(self, plan: Plan, backup_dir: Path) -> AdapterResult:
        return self._apply_impl(plan, backup_dir=backup_dir)

    def _apply_impl(self, plan: Plan, *, backup_dir: Path | None) -> AdapterResult:
        document = self._document()
        if document is None or self.config_path is None:
            return _skip_result(f"ChatGPT App config.toml does not match {CHATGPT_APP_CONFIG_SCHEMA_V1}")
        updates = _plan_updates(plan)
        if not updates:
            return _skip_result("ChatGPT App has no applicable fields for this Plan")
        original, _ = document
        try:
            updated_document = tomlkit.parse(original)
            for path, values in updates.items():
                section = updated_document
                for name in path.split("."):
                    section = section.setdefault(name, tomlkit.table())
                section.update(values)
            if plan.has_color:
                for table_name in _THEME_TABLES:
                    name = table_name.removeprefix("desktop.")
                    updated_document["desktop"][name].setdefault("fonts", tomlkit.table())
            updated = updated_document.as_string()
            candidate = tomllib.loads(updated)
            if not _is_v1_payload(candidate) or not _matches_plan(candidate, plan):
                return _skip_result("ChatGPT App TOML layout cannot be safely updated; configuration preserved")
            if _read_text(self.config_path) != original:
                return _skip_result("ChatGPT App config.toml changed during Apply; configuration preserved")
            managed = {
                "color": plan.has_color,
                "desktop_keys": sorted(updates.get("desktop", {}).keys()),
                "font_keys": sorted(updates.get(f"{_THEME_TABLES[0]}.fonts", {}).keys()),
            }
            self._last_managed = managed
            if backup_dir is not None:
                atomic_write_text(backup_dir / "codex-managed.json", json.dumps(managed, sort_keys=True))
            if updated != original:
                atomic_write_text(self.config_path, updated, newline="")
            return AdapterResult(
                self.target,
                "ok",
                updated != original,
                False,
                "ChatGPT App config.toml updated",
                version=CHATGPT_APP_CONFIG_SCHEMA_V1,
                metadata=_theme_metadata(plan, "applied", target_instance=self.target_instance()),
            )
        except (TOMLKitError, tomllib.TOMLDecodeError, TypeError, ValueError):
            return _skip_result("ChatGPT App TOML layout cannot be safely updated; configuration preserved")
        except OSError as error:
            return AdapterResult(self.target, "failed", False, False, f"ChatGPT App apply failed: {error}", version=CHATGPT_APP_CONFIG_SCHEMA_V1)

    def verify(self, plan: Plan) -> AdapterResult:
        document = self._document()
        if document is None:
            return _skip_result(f"ChatGPT App config.toml does not match {CHATGPT_APP_CONFIG_SCHEMA_V1}")
        verified = _matches_plan(document[1], plan)
        return AdapterResult(
            self.target,
            "ok" if verified else "failed",
            False,
            verified,
            "ChatGPT App config.toml theme verified; embedded terminal unsupported; rendering untested" if verified else "ChatGPT App config.toml theme does not match Plan; rendering untested",
            version=CHATGPT_APP_CONFIG_SCHEMA_V1,
            metadata=_theme_metadata(plan, "verified" if verified else "failed", target_instance=self.target_instance()),
        )

    def rollback(self, backup_dir: Path, metadata: Mapping[str, Any] | None = None) -> AdapterResult:
        target_path = self.config_path
        if target_path is None and isinstance(metadata, Mapping) and isinstance(metadata.get("target_instance"), Mapping):
            raw_meta_path = metadata["target_instance"].get("config_path")
            if isinstance(raw_meta_path, str) and raw_meta_path and Path(raw_meta_path).is_absolute():
                target_path = Path(raw_meta_path)
        if target_path is None:
            return _skip_result(f"ChatGPT App config.toml does not match {CHATGPT_APP_CONFIG_SCHEMA_V1}")
        backup = backup_dir / "codex-config.toml"
        if not backup.is_file():
            return AdapterResult(self.target, "failed", False, False, "ChatGPT App config.toml backup not found", version=CHATGPT_APP_CONFIG_SCHEMA_V1)
        try:
            before = _load_payload(target_path)
            saved = _load_payload(backup)
            if before is None or saved is None or not all(_is_v1_payload(doc[1]) for doc in (before, saved)):
                raise ValueError("current or saved config.toml has an unsupported layout")
            current_doc = tomlkit.parse(before[0])
            baseline = tomlkit.parse(saved[0])
            desktop = current_doc["desktop"]
            original = baseline["desktop"]
            managed_path = backup_dir / "codex-managed.json"
            if managed_path.is_file():
                managed = json.loads(managed_path.read_text(encoding="utf-8"))
            elif self._last_managed is not None:
                managed = dict(self._last_managed)
            else:
                managed = {"color": True, "desktop_keys": ["appearanceTheme"], "font_keys": []}
            restore_color = bool(managed.get("color", False))
            desktop_keys = tuple(managed.get("desktop_keys", ()))
            font_keys = tuple(managed.get("font_keys", ()))
            if desktop_keys:
                _restore_items(desktop, original, desktop_keys)
            for table_name in _THEME_TABLES:
                _restore_theme(desktop, original, table_name.removeprefix("desktop."), restore_color=restore_color, font_keys=font_keys)
            candidate = current_doc.as_string()
            actual = tomllib.loads(candidate)
            if actual != current_doc.unwrap() or not _is_v1_payload(actual):
                raise ValueError("restored TOML does not match the updated configuration")
            if _read_text(target_path) != before[0]:
                raise ValueError("config.toml changed during Rollback")
            changed = candidate != before[0]
            if changed:
                atomic_write_text(target_path, candidate, newline="")
            restored = _read_text(target_path) == candidate
            return AdapterResult(
                self.target,
                "ok" if restored else "failed",
                changed,
                restored,
                "ChatGPT App managed theme restored" if restored else "ChatGPT App config.toml restore verification failed",
                version=CHATGPT_APP_CONFIG_SCHEMA_V1,
            )
        except (OSError, TypeError, ValueError, TOMLKitError) as error:
            return AdapterResult(self.target, "failed", False, False, f"ChatGPT App rollback failed: {error}", version=CHATGPT_APP_CONFIG_SCHEMA_V1)
