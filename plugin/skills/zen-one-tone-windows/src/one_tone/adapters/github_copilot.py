from __future__ import annotations

import contextlib
import copy
import hashlib
import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Mapping

from ..github_copilot_presets import (
    GITHUB_COPILOT_CATALOG_VERSION,
    GITHUB_COPILOT_PRESETS,
    GITHUB_COPILOT_PRESETS_BY_NAME,
    THEME_SETTINGS_VERSION,
    GitHubCopilotPreset,
    match_github_copilot_preset,
)
from ..inventory import inventory_groups, inventory_report
from ..palette import parse_hex_color
from ..storage import atomic_write_text
from ..typography import effective_copilot_scales
from .antigravity import detect_windows_app_mode
from .base import (
    AdapterResult,
    close_windows_process,
    create_kernel32,
    field_capabilities,
    probe_windows_process,
    verify_unredirected_path,
    win32_file_version,
)

if TYPE_CHECKING:
    from ..plan import Plan

GITHUB_COPILOT_SCHEMA_V1 = "github-copilot-app-state-v7"
THEME_SETTINGS_KEY = "theme-settings-v2"
THEME_APP_STATE_KEY = "theme-app-state-v1"
FIRST_PAINT_KEY = "native-first-paint-theme-v1"
_MANAGED_STATE_KEYS: tuple[str, ...] = ("themeName", "mode", "terminalMode")
_SCALE_STATE_KEYS: tuple[str, ...] = ("uiFontScale", "codeFontScale")
_DEFAULT_THEME_STATE: dict[str, Any] = {
    "themeName": "GitHub",
    "imageTheme": None,
    "mode": "system",
    "colorMode": "default",
    "highContrast": False,
    "colorVisionProfile": "none",
    "recentThemes": [],
    "codeFontScale": 100,
    "uiFontScale": 100,
    "showPointerOnHover": False,
    "terminalMode": "system",
}

__all__ = [
    "FIRST_PAINT_KEY",
    "GITHUB_COPILOT_CATALOG_VERSION",
    "GITHUB_COPILOT_PRESETS",
    "GITHUB_COPILOT_PRESETS_BY_NAME",
    "GITHUB_COPILOT_SCHEMA_V1",
    "GitHubCopilotAdapter",
    "GitHubCopilotPreset",
    "THEME_SETTINGS_KEY",
    "THEME_SETTINGS_VERSION",
    "discover_github_copilot_instance",
    "match_github_copilot_preset",
    "probe_github_copilot_process",
]


class _LiveProcessBlockedError(RuntimeError):
    """Raised when github.exe is running or process status cannot be verified."""


class _WriteTargetRedirectedError(OSError):
    """Raised when the GitHub Copilot data.db target changed or redirected."""


_create_kernel32 = create_kernel32


def probe_github_copilot_process() -> tuple[str, str]:
    """Probe whether github.exe is running on Windows (fail-closed -> 'unknown')."""
    if sys.platform != "win32":
        return "stopped", "non-windows host"
    return probe_windows_process("github.exe", kernel32_factory=_create_kernel32)


def _abs_unexpanded_path(path: Path) -> Path:
    return Path(os.path.abspath(str(path.expanduser())))


def _norm_path(path: str | Path) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _first_paint_rgba(hex_color: str) -> list[int]:
    red, green, blue = parse_hex_color(hex_color)
    return [red, green, blue, 255]


def _preset_for_plan(plan: Plan, instance: Mapping[str, Any] | None = None) -> tuple[GitHubCopilotPreset, float]:
    plan_instance = plan.target_instances.get("github-copilot") if isinstance(plan.target_instances, Mapping) else None
    frozen = instance if isinstance(instance, Mapping) and instance.get("preset_name") else plan_instance
    if isinstance(frozen, Mapping) and frozen.get("preset_name"):
        name = str(frozen["preset_name"])
        preset = GITHUB_COPILOT_PRESETS_BY_NAME.get(name)
        if preset is None:
            raise ValueError(f"Unknown frozen GitHub Copilot preset: {name!r}")
        score = frozen.get("preset_score")
        return preset, float(score) if isinstance(score, (int, float)) else 0.0
    return match_github_copilot_preset(plan.seed_color, palettes=plan.palettes)


def _generated_values(plan: Plan) -> dict[str, Any]:
    from ..plan import copilot_preset_requires_opt_in

    values: dict[str, Any] = {}
    if plan.has_color and not copilot_preset_requires_opt_in(plan):
        preset, _ = _preset_for_plan(plan)
        values.update({
            "app_state.theme-settings-v2.state.themeName": preset.name,
            "app_state.theme-settings-v2.state.mode": "system",
            "app_state.theme-settings-v2.state.terminalMode": "system",
            "app_state.native-first-paint-theme-v1": {
                "mode": "system",
                "light_color": _first_paint_rgba(preset.light_bg),
                "dark_color": _first_paint_rgba(preset.dark_bg),
            },
        })
    if plan.has_typography:
        ui_scale, code_scale, _ = effective_copilot_scales(plan.typography)
        if ui_scale is not None:
            values["app_state.theme-settings-v2.state.uiFontScale"] = ui_scale
        if code_scale is not None:
            values["app_state.theme-settings-v2.state.codeFontScale"] = code_scale
    return values


def _read_app_state_snapshot(conn: sqlite3.Connection, *, expected_version: int = THEME_SETTINGS_VERSION) -> tuple[bool, bool, dict[str, dict[str, Any]], str]:
    """Validate app_state table schema and read theme rows on an open SQLite connection."""
    table = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='app_state'"
    ).fetchone()
    if table is None:
        return False, False, {}, "GitHub Copilot data.db is missing app_state table"
    columns = [row[1] for row in conn.execute('PRAGMA table_info("app_state")').fetchall()]
    if "key" not in columns or "value" not in columns:
        return False, False, {}, "GitHub Copilot app_state table has unexpected columns"
    has_updated_at = "updated_at" in columns
    select_cols = "key, value, updated_at" if has_updated_at else "key, value, NULL"
    rows: dict[str, dict[str, Any]] = {}
    for key in (THEME_SETTINGS_KEY, THEME_APP_STATE_KEY, FIRST_PAINT_KEY):
        row = conn.execute(f"SELECT {select_cols} FROM app_state WHERE key = ?", (key,)).fetchone()
        if row is None:
            rows[key] = {"present": False, "raw_value": None, "updated_at": None, "parsed": None}
            continue
        raw_value = row[1]
        if not isinstance(raw_value, str):
            return False, has_updated_at, {}, f"GitHub Copilot app_state['{key}'] value must be JSON text"
        try:
            parsed = json.loads(raw_value)
        except json.JSONDecodeError as error:
            return False, has_updated_at, {}, f"GitHub Copilot app_state['{key}'] has invalid JSON: {error}"
        if not isinstance(parsed, dict):
            return False, has_updated_at, {}, f"GitHub Copilot app_state['{key}'] must be a JSON object"
        if key == THEME_SETTINGS_KEY:
            version = parsed.get("version")
            if not _is_strict_int(version) or version != expected_version:
                return False, has_updated_at, {}, (
                    f"Unsupported GitHub Copilot {THEME_SETTINGS_KEY} version: {version!r} (expected {expected_version})"
                )
            if not isinstance(parsed.get("state"), dict):
                return False, has_updated_at, {}, f"GitHub Copilot {THEME_SETTINGS_KEY}.state must be a JSON object"
        if key == THEME_APP_STATE_KEY:
            if not isinstance(parsed.get("state"), dict):
                return False, has_updated_at, {}, f"GitHub Copilot {THEME_APP_STATE_KEY}.state must be a JSON object"
        rows[key] = {
            "present": True,
            "raw_value": raw_value,
            "updated_at": row[2] if isinstance(row[2], str) else None,
            "parsed": parsed,
        }
    return True, has_updated_at, rows, "ok"


def _read_and_validate_db(path: Path, *, expected_version: int = THEME_SETTINGS_VERSION) -> tuple[bool, Path | None, bool, dict[str, dict[str, Any]], str]:
    ok_path, resolved, path_err = verify_unredirected_path(path, "GitHub Copilot data.db", require_file=True)
    if not ok_path or resolved is None:
        return False, None, False, {}, path_err
    try:
        with contextlib.closing(sqlite3.connect(f"{resolved.as_uri()}?mode=ro", uri=True)) as conn:
            ok_rows, has_updated_at, rows, row_err = _read_app_state_snapshot(conn, expected_version=expected_version)
    except (sqlite3.Error, OSError, ValueError) as error:
        return False, resolved, False, {}, f"GitHub Copilot data.db unreadable: {error}"
    if not ok_rows:
        return False, resolved, has_updated_at, {}, row_err
    return True, resolved, has_updated_at, rows, "ok"


def _state_digest(rows: Mapping[str, Mapping[str, Any]]) -> str:
    canonical = {
        key: {
            "present": bool(rows[key]["present"]),
            "raw_value": rows[key]["raw_value"],
            "updated_at": rows[key]["updated_at"],
        }
        for key in (THEME_SETTINGS_KEY, THEME_APP_STATE_KEY, FIRST_PAINT_KEY)
        if key in rows
    }
    encoded = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _installed_theme_schema() -> int | None:
    executable = os.environ.get("ONE_TONE_GITHUB_COPILOT_EXECUTABLE") or shutil.which("github.exe")
    if not executable:
        return None
    path = Path(executable)
    if not path.is_absolute() or path.name.lower() != "github.exe":
        return None
    version = win32_file_version(path)
    return THEME_SETTINGS_VERSION if version == f"{GITHUB_COPILOT_CATALOG_VERSION}.0" else None


def discover_github_copilot_instance(
    userprofile: Path | None = None,
    *,
    explicit_data_db: Path | None = None,
) -> dict[str, Any]:
    """Discover and validate the local GitHub Copilot desktop SQLite store."""
    env_db = os.environ.get("ONE_TONE_GITHUB_COPILOT_DATA_DB")
    copilot_home = os.environ.get("COPILOT_HOME")
    if explicit_data_db is not None:
        candidate, source = _abs_unexpanded_path(explicit_data_db), "explicit"
    elif env_db:
        candidate, source = _abs_unexpanded_path(Path(env_db)), "env"
    elif copilot_home:
        raw_candidate = _abs_unexpanded_path(Path(copilot_home) / "data.db")
        # Resolve Scoop's current -> persist junction at discovery time while preserving symlink guards on the DB file itself.
        if raw_candidate.is_file() and not raw_candidate.is_symlink():
            candidate = Path(os.path.realpath(str(raw_candidate)))
        else:
            candidate = raw_candidate
        source = "copilot_home"
    else:
        home = userprofile if userprofile is not None else Path(os.environ.get("USERPROFILE", Path.home()))
        candidate, source = _abs_unexpanded_path(home / ".copilot" / "data.db"), "default"

    ok, _, _, rows, reason = _read_and_validate_db(candidate)
    if not ok:
        return {"status": "skipped", "reason": reason}
    theme_row = rows[THEME_SETTINGS_KEY]
    app_state_row = rows[THEME_APP_STATE_KEY]
    schema_version = theme_row["parsed"]["version"] if theme_row["present"] else _installed_theme_schema()
    if schema_version is None and not app_state_row["present"]:
        return {"status": "skipped", "reason": "GitHub Copilot theme row is absent and the installed app's theme schema version is unverified"}
    return {
        "status": "ok",
        "data_db_path": str(candidate),
        "schema_version": schema_version if schema_version is not None else THEME_SETTINGS_VERSION,
        "has_theme_settings": bool(theme_row["present"] or schema_version is not None),
        "has_theme_app_state": bool(app_state_row["present"]),
        "source": source,
    }


def _upsert_app_state(
    conn: sqlite3.Connection,
    *,
    has_updated_at: bool,
    key: str,
    raw_value: str,
    updated_at: str | None = None,
) -> None:
    timestamp = updated_at if updated_at is not None else _utc_now_iso()
    if has_updated_at:
        conn.execute(
            "INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
            (key, raw_value, timestamp),
        )
    else:
        conn.execute(
            "INSERT INTO app_state (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, raw_value),
        )


class GitHubCopilotAdapter:
    target = "github-copilot"

    def __init__(
        self,
        target_instance: Mapping[str, Any] | None = None,
        *,
        data_db_path: Path | None = None,
        userprofile: Path | None = None,
        app_mode: str | None = None,
        process_probe: Callable[[], tuple[str, str]] | None = None,
        process_closer: Callable[[], tuple[bool, str]] | None = None,
    ) -> None:
        self._explicit_data_db = data_db_path
        self._userprofile = userprofile
        self._app_mode = app_mode
        self._process_probe = process_probe or probe_github_copilot_process
        if process_closer is not None:
            self._process_closer: Callable[[], tuple[bool, str]] | None = process_closer
        elif process_probe is None:
            self._process_closer = lambda: close_windows_process("github.exe", process_probe=self._process_probe)
        else:
            self._process_closer = None

        self._frozen_instance: dict[str, Any] | None = dict(target_instance) if target_instance is not None else None
        self._cached_instance: dict[str, Any] | None = None
        self._last_managed: dict[str, Any] | None = None
        self.data_db_path: Path | None = None
        if self._frozen_instance is not None:
            raw_path = self._frozen_instance.get("data_db_path")
            if self._frozen_instance.get("status") == "ok" and isinstance(raw_path, str) and raw_path and Path(raw_path).is_absolute():
                self.data_db_path = Path(raw_path)
            elif self._frozen_instance.get("status") == "ok":
                self._frozen_instance = {"status": "skipped", "reason": f"Invalid frozen GitHub Copilot data_db_path: {raw_path!r}"}
        elif data_db_path is not None:
            self.data_db_path = _abs_unexpanded_path(data_db_path)

    def _fail(
        self,
        message: str,
        *,
        changed: bool = False,
        aborted_before_write: bool = False,
        metadata: dict[str, Any] | None = None,
    ) -> AdapterResult:
        meta = dict(metadata or {})
        if aborted_before_write:
            meta["aborted_before_write"] = True
        return AdapterResult(self.target, "failed", changed, False, message, version=GITHUB_COPILOT_SCHEMA_V1, metadata=meta)

    def _skip(self, message: str, *, instance: Mapping[str, Any] | None = None) -> AdapterResult:
        if instance is None:
            return AdapterResult(self.target, "skipped", False, False, message)
        return AdapterResult(
            self.target,
            "skipped",
            False,
            False,
            message,
            version=GITHUB_COPILOT_SCHEMA_V1,
            metadata={"target_instance": dict(instance)},
        )

    def _resolve_instance(self) -> dict[str, Any]:
        if self._frozen_instance is not None:
            return dict(self._frozen_instance)
        if self._cached_instance is None:
            self._cached_instance = discover_github_copilot_instance(self._userprofile, explicit_data_db=self._explicit_data_db)
            if self._cached_instance.get("status") == "ok" and self._cached_instance.get("data_db_path"):
                self.data_db_path = Path(str(self._cached_instance["data_db_path"]))
        return dict(self._cached_instance)

    def target_instance(self) -> dict[str, Any]:
        return self._resolve_instance()

    def _effective_tone(self) -> str:
        mode = self._app_mode if self._app_mode in {"light", "dark"} else detect_windows_app_mode()
        return mode if mode in {"light", "dark"} else "dark"

    def _is_process_blocked(self) -> tuple[bool, str]:
        try:
            status, detail = self._process_probe()
        except Exception as error:
            return True, f"Unable to verify whether GitHub Copilot is running ({error}); refusing to write data.db"
        if status != "stopped":
            suffix = f" ({detail})" if detail else ""
            return True, f"GitHub Copilot is running or process status could not be verified{suffix}; close GitHub Copilot completely and retry"
        return False, ""

    def _ensure_process_stopped(self) -> tuple[bool, str, bool]:
        try:
            status, detail = self._process_probe()
        except Exception as error:
            return True, f"Unable to verify whether GitHub Copilot is running ({error}); refusing to write data.db", False
        if status == "stopped":
            return False, "", False
        if status == "running" and self._process_closer is not None:
            try:
                closed, close_detail = self._process_closer()
            except Exception as error:
                return True, f"Unable to close running GitHub Copilot ({error}); refusing to write data.db", False
            try:
                status, detail = self._process_probe()
            except Exception as error:
                return True, f"Unable to verify GitHub Copilot exit after shutdown ({error}); refusing to write data.db", False
            if closed and status == "stopped":
                return False, "", True
            suffix = f" ({close_detail or detail})" if (close_detail or detail) else ""
            return True, f"GitHub Copilot remained running or could not be verified after shutdown attempt{suffix}; close GitHub Copilot completely and retry", False
        suffix = f" ({detail})" if detail else ""
        return True, f"GitHub Copilot is running or process status could not be verified{suffix}; close GitHub Copilot completely and retry", False

    def _metadata(
        self,
        plan: Plan | None = None,
        status: str = "supported",
        *,
        target_instance: Mapping[str, Any] | None = None,
        matched_preset: str | None = None,
        preset_score: float | None = None,
    ) -> dict[str, Any]:
        statuses = {
            name: status if cap == "supported" else cap
            for name, cap in field_capabilities(self.target).items()
        }
        values = _generated_values(plan) if plan is not None else {}
        meta: dict[str, Any] = {
            "field_capabilities": statuses,
            "generated_values": values,
            "field_inventory": inventory_report(self.target, statuses, values),
            "field_groups": inventory_groups(self.target, statuses, values),
            "target_instance": dict(target_instance) if target_instance is not None else self.target_instance(),
            "preset_approximated": True,
            "rendering_verification": "untested",
        }
        if matched_preset is not None:
            meta["matched_preset"] = matched_preset
        if preset_score is not None:
            meta["preset_score"] = preset_score
        return meta

    def _load_checked(self) -> tuple[bool, Path | None, dict[str, dict[str, Any]], dict[str, Any], str]:
        instance = self._resolve_instance()
        if instance.get("status") != "ok" or not instance.get("data_db_path"):
            return False, None, {}, instance, str(instance.get("reason") or "GitHub Copilot data.db not found")
        path = Path(str(instance["data_db_path"]))
        ok, _, _, rows, reason = _read_and_validate_db(path)
        if not ok:
            return False, path, {}, instance, reason
        theme = rows[THEME_SETTINGS_KEY]
        app_state = rows[THEME_APP_STATE_KEY]
        schema_version = theme["parsed"]["version"] if theme["present"] else _installed_theme_schema()
        if schema_version is not None and schema_version != instance.get("schema_version"):
            return False, path, {}, instance, "GitHub Copilot theme schema version no longer matches Preview. Run Preview again."
        if schema_version is None and not app_state["present"]:
            return False, path, {}, instance, "GitHub Copilot theme schema version no longer matches Preview. Run Preview again."
        return True, path, rows, instance, "ok"

    def detect(self) -> AdapterResult:
        ok, path, _, instance, reason = self._load_checked()
        if not ok or path is None:
            return self._skip(reason)
        return AdapterResult(
            self.target,
            "ok",
            False,
            True,
            f"verified GitHub Copilot desktop app_state store ({path}); preset-matched dual-mode theme; rendering untested",
            version=GITHUB_COPILOT_SCHEMA_V1,
            metadata=self._metadata(target_instance=instance),
        )

    def snapshot(self, backup_dir: Path) -> AdapterResult:
        ok, path, rows, instance, reason = self._load_checked()
        if not ok or path is None:
            return self._skip(reason)
        blocked, block_reason, was_closed = self._ensure_process_stopped()
        if blocked:
            return self._skip(block_reason, instance=instance)
        if was_closed:
            ok, path, rows, instance, reason = self._load_checked()
            if not ok or path is None:
                return self._skip(reason)

        try:
            theme_row = rows[THEME_SETTINGS_KEY]
            all_theme_keys = (*_MANAGED_STATE_KEYS, *_SCALE_STATE_KEYS)
            if theme_row["present"]:
                state_obj = theme_row["parsed"]["state"]
                managed_fields = {
                    key: ({"present": True, "value": copy.deepcopy(state_obj[key])} if key in state_obj else {"present": False})
                    for key in all_theme_keys
                }
            else:
                managed_fields = {key: {"present": False} for key in all_theme_keys}

            app_state_row = rows[THEME_APP_STATE_KEY]
            if app_state_row["present"]:
                as_obj = app_state_row["parsed"]["state"]
                app_state_fields = {
                    key: ({"present": True, "value": copy.deepcopy(as_obj[key])} if key in as_obj else {"present": False})
                    for key in _SCALE_STATE_KEYS
                }
            else:
                app_state_fields = {key: {"present": False} for key in _SCALE_STATE_KEYS}

            first_paint_row = rows[FIRST_PAINT_KEY]
            state_payload = {
                "schema": GITHUB_COPILOT_SCHEMA_V1,
                "schema_version": instance["schema_version"],
                "data_db_path": str(path),
                "snapshot_state_sha256": _state_digest(rows),
                "theme_settings": {
                    "present": bool(theme_row["present"]),
                    "updated_at": theme_row["updated_at"],
                    "raw_value": theme_row["raw_value"],
                    "managed_fields": managed_fields,
                },
                "theme_app_state": {
                    "present": bool(app_state_row["present"]),
                    "updated_at": app_state_row["updated_at"],
                    "raw_value": app_state_row["raw_value"],
                    "managed_fields": app_state_fields,
                },
                "first_paint": {
                    "present": bool(first_paint_row["present"]),
                    "updated_at": first_paint_row["updated_at"],
                    "raw_value": first_paint_row["raw_value"],
                },
            }
            backup_dir.mkdir(parents=True, exist_ok=True)
            atomic_write_text(
                backup_dir / "github-copilot-state.json",
                json.dumps(state_payload, ensure_ascii=False, sort_keys=True),
            )
            return AdapterResult(
                self.target,
                "ok",
                False,
                True,
                "GitHub Copilot app_state theme snapshot saved",
                version=GITHUB_COPILOT_SCHEMA_V1,
                metadata={"target_instance": instance},
            )
        except OSError as error:
            return self._fail(f"GitHub Copilot snapshot failed: {error}")

    @staticmethod
    def _read_snapshot_guard(backup_dir: Path) -> tuple[bool, tuple[str, str] | None, str]:
        try:
            state = json.loads((backup_dir / "github-copilot-state.json").read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            return False, None, f"GitHub Copilot snapshot state unreadable: {error}"
        if not isinstance(state, dict) or state.get("schema_version") != THEME_SETTINGS_VERSION:
            return False, None, "GitHub Copilot snapshot theme schema version is invalid"
        snap_path, snap_sha = state.get("data_db_path"), state.get("snapshot_state_sha256")
        if not isinstance(snap_path, str) or not snap_path or not Path(snap_path).is_absolute():
            return False, None, f"GitHub Copilot snapshot data_db_path is invalid: {snap_path!r}"
        if not isinstance(snap_sha, str) or len(snap_sha) != 64:
            return False, None, "GitHub Copilot snapshot state is missing snapshot_state_sha256"
        return True, (_norm_path(snap_path), snap_sha), "ok"

    def apply_with_backup(self, plan: Plan, backup_dir: Path) -> AdapterResult:
        return self.apply(plan, backup_dir=backup_dir)

    def apply(self, plan: Plan, *, backup_dir: Path | None = None) -> AdapterResult:
        from ..plan import copilot_preset_requires_opt_in, copilot_preset_skip_message

        if copilot_preset_requires_opt_in(plan):
            return self._skip(copilot_preset_skip_message(plan), instance=plan.target_instances[self.target])
        expected_snapshot: tuple[str, str] | None = None
        if backup_dir is not None:
            ok_guard, expected_snapshot, guard_err = self._read_snapshot_guard(backup_dir)
            if not ok_guard or expected_snapshot is None:
                return self._fail(f"GitHub Copilot apply aborted before write: {guard_err}", aborted_before_write=True)

        ok, path, rows, instance, reason = self._load_checked()
        if not ok or path is None:
            if expected_snapshot is not None:
                return self._fail(
                    f"GitHub Copilot apply aborted before write (data.db invalid since snapshot): {reason}",
                    aborted_before_write=True,
                )
            return self._skip(reason)

        ui_scale, code_scale, scale_approximated = effective_copilot_scales(plan.typography)
        want_scales = ui_scale is not None or code_scale is not None
        want_color = plan.has_color and bool(instance.get("has_theme_settings", True))
        if not want_color and not want_scales:
            return self._skip("GitHub Copilot has no applicable verified fields for this Plan", instance=instance)

        preset: GitHubCopilotPreset | None = None
        score: float | None = None
        if want_color:
            try:
                preset, score = _preset_for_plan(plan, instance if self._frozen_instance is not None else None)
            except ValueError as error:
                return self._fail(str(error), aborted_before_write=True)

        blocked, block_reason, was_closed = self._ensure_process_stopped()
        if blocked:
            return self._skip(block_reason, instance=instance)
        if was_closed:
            ok, path, rows, instance, reason = self._load_checked()
            if not ok or path is None:
                if expected_snapshot is not None:
                    return self._fail(
                        f"GitHub Copilot apply aborted before write (data.db invalid after closing app): {reason}",
                        aborted_before_write=True,
                    )
                return self._skip(reason)

        if expected_snapshot is not None and (_norm_path(path), _state_digest(rows)) != expected_snapshot:
            return self._fail(f"GitHub Copilot app_state changed since snapshot: {path}", aborted_before_write=True)

        committed = False
        managed_info = {
            "color": plan.has_color,
            "scale_keys": [k for k, v in (("uiFontScale", ui_scale), ("codeFontScale", code_scale)) if v is not None],
        }
        self._last_managed = managed_info
        if backup_dir is not None:
            atomic_write_text(backup_dir / "github-copilot-managed.json", json.dumps(managed_info, sort_keys=True))
        try:
            with contextlib.closing(sqlite3.connect(str(path), timeout=1.0, isolation_level=None)) as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    ok_path, _, path_err = verify_unredirected_path(path, "GitHub Copilot data.db", require_file=True)
                    if not ok_path:
                        raise _WriteTargetRedirectedError(path_err)
                    blocked_now, block_now_reason = self._is_process_blocked()
                    if blocked_now:
                        raise _LiveProcessBlockedError(block_now_reason)
                    ok_rows, has_updated_at, locked_rows, row_err = _read_app_state_snapshot(conn)
                    if not ok_rows:
                        raise _WriteTargetRedirectedError(row_err)
                    if expected_snapshot is not None and (_norm_path(path), _state_digest(locked_rows)) != expected_snapshot:
                        raise _WriteTargetRedirectedError(f"GitHub Copilot app_state changed concurrently before write: {path}")

                    now_iso = _utc_now_iso()
                    theme_entry = locked_rows[THEME_SETTINGS_KEY]
                    app_state_entry = locked_rows[THEME_APP_STATE_KEY]

                    if plan.has_color and preset is not None:
                        if theme_entry["present"]:
                            theme_payload = copy.deepcopy(theme_entry["parsed"])
                        else:
                            schema_version = _installed_theme_schema()
                            if schema_version != instance["schema_version"]:
                                raise _WriteTargetRedirectedError("GitHub Copilot installed theme schema version changed before write")
                            theme_payload = {"state": dict(_DEFAULT_THEME_STATE), "version": schema_version}
                        state_section = theme_payload["state"]
                        state_section["themeName"] = preset.name
                        state_section["mode"] = "system"
                        state_section["terminalMode"] = "system"
                        if ui_scale is not None:
                            state_section["uiFontScale"] = ui_scale
                        if code_scale is not None:
                            state_section["codeFontScale"] = code_scale

                        tone = self._effective_tone()
                        first_paint_payload = {
                            "mode": "system",
                            "tone": tone,
                            "color": _first_paint_rgba(preset.light_bg if tone == "light" else preset.dark_bg),
                        }
                        _upsert_app_state(
                            conn,
                            has_updated_at=has_updated_at,
                            key=THEME_SETTINGS_KEY,
                            raw_value=json.dumps(theme_payload, ensure_ascii=False, separators=(",", ":")),
                            updated_at=now_iso,
                        )
                        _upsert_app_state(
                            conn,
                            has_updated_at=has_updated_at,
                            key=FIRST_PAINT_KEY,
                            raw_value=json.dumps(first_paint_payload, ensure_ascii=False, separators=(",", ":")),
                            updated_at=now_iso,
                        )
                    elif want_scales and theme_entry["present"]:
                        theme_payload = copy.deepcopy(theme_entry["parsed"])
                        if ui_scale is not None:
                            theme_payload["state"]["uiFontScale"] = ui_scale
                        if code_scale is not None:
                            theme_payload["state"]["codeFontScale"] = code_scale
                        _upsert_app_state(
                            conn,
                            has_updated_at=has_updated_at,
                            key=THEME_SETTINGS_KEY,
                            raw_value=json.dumps(theme_payload, ensure_ascii=False, separators=(",", ":")),
                            updated_at=now_iso,
                        )

                    if want_scales and app_state_entry["present"]:
                        app_payload = copy.deepcopy(app_state_entry["parsed"])
                        if ui_scale is not None:
                            app_payload["state"]["uiFontScale"] = ui_scale
                        if code_scale is not None:
                            app_payload["state"]["codeFontScale"] = code_scale
                        _upsert_app_state(
                            conn,
                            has_updated_at=has_updated_at,
                            key=THEME_APP_STATE_KEY,
                            raw_value=json.dumps(app_payload, ensure_ascii=False, separators=(",", ":")),
                            updated_at=now_iso,
                        )
                    elif want_scales and not plan.has_color and not theme_entry["present"]:
                        raise _WriteTargetRedirectedError("GitHub Copilot app_state has neither theme-settings-v2 nor theme-app-state-v1")

                    blocked_commit, block_commit_reason = self._is_process_blocked()
                    if blocked_commit:
                        raise _LiveProcessBlockedError(block_commit_reason)
                    conn.execute("COMMIT")
                    committed = True
                except Exception:
                    with contextlib.suppress(sqlite3.Error):
                        conn.execute("ROLLBACK")
                    raise
        except _LiveProcessBlockedError as error:
            return self._skip(str(error), instance=instance)
        except (_WriteTargetRedirectedError, sqlite3.Error, OSError, ValueError) as error:
            return self._fail(
                f"GitHub Copilot apply failed after commit: {error}" if committed else f"GitHub Copilot apply failed: {error}",
                changed=committed,
                aborted_before_write=not committed,
            )

        status = "partial" if (plan.has_color or scale_approximated) else "ok"
        msg = (
            f"GitHub Copilot desktop preset '{preset.name}' applied (approximate match for Seed Color {plan.seed_color}; follows system Light/Dark)"
            if plan.has_color and preset is not None
            else "GitHub Copilot desktop font scale updated"
        )
        return AdapterResult(
            self.target,
            status,
            True,
            False,
            msg,
            requires_user_action=False,
            version=GITHUB_COPILOT_SCHEMA_V1,
            metadata=self._metadata(
                plan,
                "applied",
                target_instance=instance,
                matched_preset=preset.name if preset is not None else None,
                preset_score=score,
            ),
        )

    def verify(self, plan: Plan) -> AdapterResult:
        from ..plan import copilot_preset_requires_opt_in, copilot_preset_skip_message

        if copilot_preset_requires_opt_in(plan):
            return self._skip(copilot_preset_skip_message(plan), instance=plan.target_instances[self.target])
        instance = self._resolve_instance()
        if instance.get("status") != "ok" or not instance.get("data_db_path"):
            return self._skip(str(instance.get("reason") or "GitHub Copilot target not found"))
        path = Path(str(instance["data_db_path"]))
        ok, _, _, rows, reason = _read_and_validate_db(path)
        if not ok:
            return self._fail(
                f"GitHub Copilot verify failed: {reason}",
                metadata=self._metadata(plan, "failed", target_instance={"status": "skipped", "reason": reason}),
            )

        ui_scale, code_scale, scale_approximated = effective_copilot_scales(plan.typography)
        want_scales = ui_scale is not None or code_scale is not None
        if not plan.has_color and not want_scales:
            return self._skip("GitHub Copilot has no applicable fields for this Plan", instance=instance)

        preset: GitHubCopilotPreset | None = None
        score: float | None = None
        mismatches: list[str] = []
        if plan.has_color:
            try:
                preset, score = _preset_for_plan(plan, instance if self._frozen_instance is not None else None)
            except ValueError as error:
                return self._fail(f"GitHub Copilot verify failed: {error}")
            theme_entry = rows[THEME_SETTINGS_KEY]
            if not theme_entry["present"]:
                mismatches.append(THEME_SETTINGS_KEY)
            else:
                state = theme_entry["parsed"]["state"]
                if state.get("themeName") != preset.name:
                    mismatches.append("app_state.theme-settings-v2.state.themeName")
                if state.get("mode") != "system":
                    mismatches.append("app_state.theme-settings-v2.state.mode")
                if state.get("terminalMode") != "system":
                    mismatches.append("app_state.theme-settings-v2.state.terminalMode")

            first_paint_entry = rows[FIRST_PAINT_KEY]
            if not first_paint_entry["present"]:
                mismatches.append("app_state.native-first-paint-theme-v1")
            else:
                fp = first_paint_entry["parsed"]
                tone = fp.get("tone")
                color = fp.get("color")
                expected_colors = {
                    "light": _first_paint_rgba(preset.light_bg),
                    "dark": _first_paint_rgba(preset.dark_bg),
                }
                if (
                    fp.get("mode") != "system"
                    or tone not in {"light", "dark"}
                    or not isinstance(color, list)
                    or len(color) != 4
                    or not all(_is_strict_int(c) and 0 <= c <= 255 for c in color)
                    or color != expected_colors[tone]
                ):
                    mismatches.append("app_state.native-first-paint-theme-v1")

        if want_scales:
            checked_any = False
            for row_key in (THEME_SETTINGS_KEY, THEME_APP_STATE_KEY):
                entry = rows[row_key]
                if not entry["present"]:
                    continue
                checked_any = True
                st = entry["parsed"]["state"]
                if ui_scale is not None and (not _is_strict_int(st.get("uiFontScale")) or st.get("uiFontScale") != ui_scale):
                    mismatches.append(f"app_state.{row_key}.state.uiFontScale")
                if code_scale is not None and (not _is_strict_int(st.get("codeFontScale")) or st.get("codeFontScale") != code_scale):
                    mismatches.append(f"app_state.{row_key}.state.codeFontScale")
            if not checked_any:
                mismatches.append(THEME_APP_STATE_KEY)

        verified = not mismatches
        status = ("partial" if (plan.has_color or scale_approximated) else "ok") if verified else "failed"
        msg = (
            (
                f"GitHub Copilot desktop preset '{preset.name}' verified (preset-approximated; custom Seed Color palette unsupported); rendering untested"
                if plan.has_color and preset is not None
                else "GitHub Copilot desktop font scale verified; rendering untested"
            )
            if verified
            else f"GitHub Copilot app_state mismatch ({', '.join(mismatches)}); rendering untested"
        )
        return AdapterResult(
            self.target,
            status,
            False,
            verified,
            msg,
            requires_user_action=False,
            version=GITHUB_COPILOT_SCHEMA_V1,
            metadata=self._metadata(
                plan,
                "verified" if verified else "failed",
                target_instance=instance,
                matched_preset=preset.name if preset is not None else None,
                preset_score=score,
            ),
        )

    def _load_rollback_state(self, backup_dir: Path, metadata: Mapping[str, Any] | None) -> tuple[dict[str, Any] | None, Path | None, str]:
        state_path = backup_dir / "github-copilot-state.json"
        if not state_path.is_file():
            return None, None, "GitHub Copilot backup state not found"
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            return None, None, f"GitHub Copilot backup state unreadable: {error}"
        if (
            not isinstance(state, dict)
            or state.get("schema") not in (GITHUB_COPILOT_SCHEMA_V1, "github-copilot-app-state-v6")
            or not isinstance(state.get("theme_settings"), dict)
            or not isinstance(state.get("first_paint"), dict)
        ):
            return None, None, "GitHub Copilot backup state is invalid"
        legacy = state["schema"] == "github-copilot-app-state-v6"
        expected_version = 6 if legacy else THEME_SETTINGS_VERSION
        if state.get("schema_version", 6 if legacy else None) != expected_version:
            return None, None, "GitHub Copilot rollback snapshot theme schema version is unsupported"
        state["schema_version"] = expected_version
        theme_snap = state["theme_settings"]
        if not isinstance(theme_snap.get("managed_fields"), dict):
            return None, None, "GitHub Copilot backup state is missing managed_fields"
        for key in _MANAGED_STATE_KEYS:
            entry = theme_snap["managed_fields"].get(key)
            if not isinstance(entry, dict) or (entry.get("present") and "value" not in entry):
                return None, None, f"GitHub Copilot backup state is invalid for {key}"
        if theme_snap.get("present") and not isinstance(theme_snap.get("raw_value"), str):
            return None, None, "GitHub Copilot backup state is missing raw_value for theme_settings"
        fp_snap = state["first_paint"]
        if fp_snap.get("present") and not isinstance(fp_snap.get("raw_value"), str):
            return None, None, "GitHub Copilot backup state is missing raw_value for first_paint"

        raw_snap = state.get("data_db_path")
        if not isinstance(raw_snap, str) or not raw_snap or not Path(raw_snap).is_absolute():
            return None, None, f"GitHub Copilot snapshot data_db_path must be absolute: {raw_snap!r}"
        frozen_path = Path(raw_snap)
        ok_path, resolved, path_err = verify_unredirected_path(frozen_path, "GitHub Copilot data.db", require_file=True)
        if not ok_path or resolved is None:
            return None, None, f"GitHub Copilot rollback aborted: {path_err}"

        expected_norm = _norm_path(frozen_path)
        if self.data_db_path is not None:
            if not self.data_db_path.is_absolute():
                return None, None, f"GitHub Copilot adapter data_db_path must be absolute for rollback: {self.data_db_path}"
            if _norm_path(self.data_db_path) != expected_norm:
                return None, None, f"GitHub Copilot rollback aborted: adapter path {self.data_db_path} does not match snapshot path {frozen_path}"
        if isinstance(metadata, Mapping) and isinstance(metadata.get("target_instance"), Mapping):
            meta_path = metadata["target_instance"].get("data_db_path")
            if isinstance(meta_path, str) and meta_path and Path(meta_path).is_absolute() and _norm_path(meta_path) != expected_norm:
                return None, None, f"GitHub Copilot rollback aborted: transaction metadata path {meta_path} does not match snapshot path {frozen_path}"
        return state, frozen_path, ""

    def rollback(self, backup_dir: Path, metadata: Mapping[str, Any] | None = None) -> AdapterResult:
        state, frozen_path, state_err = self._load_rollback_state(backup_dir, metadata)
        if state is None or frozen_path is None:
            return self._fail(state_err)
        expected_version = state["schema_version"]
        ok_load, _, _, _, load_err = _read_and_validate_db(frozen_path, expected_version=expected_version)
        if not ok_load:
            return self._fail(f"GitHub Copilot rollback aborted (data.db invalid): {load_err}")
        blocked, block_reason, _ = self._ensure_process_stopped()
        if blocked:
            return self._fail(block_reason)

        theme_snap = state["theme_settings"]
        app_state_snap = state.get("theme_app_state") if isinstance(state.get("theme_app_state"), dict) else None
        fp_snap = state["first_paint"]
        managed_path = backup_dir / "github-copilot-managed.json"
        if managed_path.is_file():
            managed_info = json.loads(managed_path.read_text(encoding="utf-8"))
        elif self._last_managed is not None:
            managed_info = dict(self._last_managed)
        else:
            managed_info = {"color": True, "scale_keys": []}
        restore_color = bool(managed_info.get("color", True))
        scale_keys = tuple(k for k in managed_info.get("scale_keys", ()) if k in _SCALE_STATE_KEYS)
        restore_theme_keys = (*(_MANAGED_STATE_KEYS if restore_color else ()), *scale_keys)

        committed = False
        try:
            with contextlib.closing(sqlite3.connect(str(frozen_path), timeout=1.0, isolation_level=None)) as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    ok_path, _, path_err = verify_unredirected_path(frozen_path, "GitHub Copilot data.db", require_file=True)
                    if not ok_path:
                        raise _WriteTargetRedirectedError(path_err)
                    blocked_now, block_now_reason = self._is_process_blocked()
                    if blocked_now:
                        raise _LiveProcessBlockedError(block_now_reason)
                    ok_rows, has_updated_at, current_rows, row_err = _read_app_state_snapshot(conn, expected_version=expected_version)
                    if not ok_rows:
                        raise _WriteTargetRedirectedError(row_err)
                    current_theme = current_rows[THEME_SETTINGS_KEY]
                    if restore_color and not current_theme["present"] and _installed_theme_schema() != expected_version:
                        raise _WriteTargetRedirectedError("GitHub Copilot rollback aborted: theme schema cannot be confirmed")

                    if restore_color or (scale_keys and theme_snap.get("present")):
                        if not theme_snap.get("present"):
                            if restore_color:
                                conn.execute("DELETE FROM app_state WHERE key = ?", (THEME_SETTINGS_KEY,))
                        else:
                            if current_theme["present"]:
                                restored_obj = copy.deepcopy(current_theme["parsed"])
                                restored_state = restored_obj["state"]
                                for key in restore_theme_keys:
                                    snap_entry = theme_snap["managed_fields"].get(key)
                                    if snap_entry is None:
                                        continue
                                    if snap_entry.get("present"):
                                        restored_state[key] = copy.deepcopy(snap_entry["value"])
                                    else:
                                        restored_state.pop(key, None)
                                raw_theme = json.dumps(restored_obj, ensure_ascii=False, separators=(",", ":"))
                                theme_updated_at = theme_snap.get("updated_at")
                            else:
                                raw_theme = str(theme_snap["raw_value"])
                                theme_updated_at = theme_snap.get("updated_at")
                            _upsert_app_state(
                                conn,
                                has_updated_at=has_updated_at,
                                key=THEME_SETTINGS_KEY,
                                raw_value=raw_theme,
                                updated_at=theme_updated_at,
                            )

                    if scale_keys and app_state_snap and app_state_snap.get("present"):
                        current_as = current_rows[THEME_APP_STATE_KEY]
                        if current_as["present"]:
                            restored_as = copy.deepcopy(current_as["parsed"])
                            for key in scale_keys:
                                snap_entry = (app_state_snap.get("managed_fields") or {}).get(key)
                                if snap_entry is None:
                                    continue
                                if snap_entry.get("present"):
                                    restored_as["state"][key] = copy.deepcopy(snap_entry["value"])
                                else:
                                    restored_as["state"].pop(key, None)
                            raw_as = json.dumps(restored_as, ensure_ascii=False, separators=(",", ":"))
                        else:
                            raw_as = str(app_state_snap["raw_value"])
                        _upsert_app_state(
                            conn,
                            has_updated_at=has_updated_at,
                            key=THEME_APP_STATE_KEY,
                            raw_value=raw_as,
                            updated_at=app_state_snap.get("updated_at"),
                        )

                    if restore_color:
                        if not fp_snap.get("present"):
                            conn.execute("DELETE FROM app_state WHERE key = ?", (FIRST_PAINT_KEY,))
                        else:
                            _upsert_app_state(
                                conn,
                                has_updated_at=has_updated_at,
                                key=FIRST_PAINT_KEY,
                                raw_value=str(fp_snap["raw_value"]),
                                updated_at=fp_snap.get("updated_at"),
                            )

                    blocked_commit, block_commit_reason = self._is_process_blocked()
                    if blocked_commit:
                        raise _LiveProcessBlockedError(block_commit_reason)
                    conn.execute("COMMIT")
                    committed = True
                except Exception:
                    with contextlib.suppress(sqlite3.Error):
                        conn.execute("ROLLBACK")
                    raise
        except (_LiveProcessBlockedError, _WriteTargetRedirectedError) as error:
            return self._fail(str(error))
        except (sqlite3.Error, OSError, ValueError) as error:
            return self._fail(
                f"GitHub Copilot rollback failed after commit: {error}" if committed else f"GitHub Copilot rollback failed: {error}",
                changed=committed,
            )

        ok_verify, _, _, verify_rows, _ = _read_and_validate_db(frozen_path, expected_version=expected_version)
        restored = False
        if ok_verify:
            theme_ok = True
            if restore_color or (scale_keys and theme_snap.get("present")):
                verified_theme = verify_rows[THEME_SETTINGS_KEY]
                if not theme_snap.get("present"):
                    theme_ok = not verified_theme["present"]
                elif verified_theme["present"]:
                    v_state = verified_theme["parsed"]["state"]
                    theme_ok = all(
                        (key in v_state and v_state[key] == theme_snap["managed_fields"][key]["value"] and type(v_state[key]) is type(theme_snap["managed_fields"][key]["value"]))
                        if theme_snap["managed_fields"][key].get("present")
                        else (key not in v_state)
                        for key in restore_theme_keys
                        if key in theme_snap["managed_fields"]
                    )
                else:
                    theme_ok = False
            as_ok = True
            if scale_keys and app_state_snap and app_state_snap.get("present"):
                verified_as = verify_rows[THEME_APP_STATE_KEY]
                if verified_as["present"]:
                    v_as = verified_as["parsed"]["state"]
                    as_ok = all(
                        (key in v_as and v_as[key] == app_state_snap["managed_fields"][key]["value"] and type(v_as[key]) is type(app_state_snap["managed_fields"][key]["value"]))
                        if app_state_snap["managed_fields"][key].get("present")
                        else (key not in v_as)
                        for key in scale_keys
                        if key in app_state_snap["managed_fields"]
                    )
                else:
                    as_ok = False
            fp_ok = True
            if restore_color:
                verified_fp = verify_rows[FIRST_PAINT_KEY]
                if not fp_snap.get("present"):
                    fp_ok = not verified_fp["present"]
                else:
                    fp_ok = verified_fp["present"] and verified_fp["raw_value"] == fp_snap["raw_value"]
            restored = theme_ok and as_ok and fp_ok

        return AdapterResult(
            self.target,
            "ok" if restored else "failed",
            True,
            restored,
            "GitHub Copilot managed app_state restored (field-level)" if restored else "GitHub Copilot field-level restore verification failed",
            version=GITHUB_COPILOT_SCHEMA_V1,
        )
