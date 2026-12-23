from __future__ import annotations

import contextlib
import copy
import hashlib
import json
import os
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
)

if TYPE_CHECKING:
    from ..plan import Plan

GITHUB_COPILOT_SCHEMA_V1 = "github-copilot-user-settings-v1"
_LEGACY_SCHEMAS: tuple[str, ...] = ("github-copilot-app-state-v7", "github-copilot-app-state-v6")
_LEGACY_THEME_SETTINGS_KEY = "theme-settings-v2"
_LEGACY_MANAGED_STATE_KEYS: tuple[str, ...] = ("themeName", "mode", "terminalMode")
USER_SETTINGS_KIND = "settings"
THEME_APP_STATE_KEY = "theme-app-state-v1"
FIRST_PAINT_KEY = "native-first-paint-theme-v1"
_COLOR_USER_SETTING_NAMES: tuple[str, ...] = (
    "appearance.theme.name",
    "appearance.theme.mode",
    "appearance.terminal.mode",
)
_FONT_USER_SETTING_NAMES: tuple[str, ...] = ("terminal.fontFamily",)
_ALL_USER_SETTING_NAMES: tuple[str, ...] = (*_COLOR_USER_SETTING_NAMES, *_FONT_USER_SETTING_NAMES)
_SCALE_STATE_KEYS: tuple[str, ...] = ("uiFontScale", "codeFontScale")
_DEFAULT_APP_STATE: dict[str, Any] = {
    "recentThemes": [],
    "codeFontScale": 100,
    "uiFontScale": 100,
}

__all__ = [
    "FIRST_PAINT_KEY",
    "GITHUB_COPILOT_CATALOG_VERSION",
    "GITHUB_COPILOT_PRESETS",
    "GITHUB_COPILOT_PRESETS_BY_NAME",
    "GITHUB_COPILOT_SCHEMA_V1",
    "GitHubCopilotAdapter",
    "GitHubCopilotPreset",
    "THEME_APP_STATE_KEY",
    "THEME_SETTINGS_VERSION",
    "USER_SETTINGS_KIND",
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
    assert plan.seed_color is not None
    return match_github_copilot_preset(plan.seed_color, palettes=plan.palettes)


def _generated_values(plan: Plan) -> dict[str, Any]:
    values: dict[str, Any] = {}
    if plan.has_color:
        preset, _ = _preset_for_plan(plan)
        values.update({
            "user_settings.appearance.theme.name": preset.name,
            "user_settings.appearance.theme.mode": "system",
            "user_settings.appearance.terminal.mode": "system",
            "app_state.native-first-paint-theme-v1": {
                "mode": "system",
                "light_color": _first_paint_rgba(preset.light_bg),
                "dark_color": _first_paint_rgba(preset.dark_bg),
            },
        })
    if plan.has_typography:
        if plan.typography.get("mono_font"):
            values["user_settings.terminal.fontFamily"] = str(plan.typography["mono_font"])
        ui_scale, code_scale, _ = effective_copilot_scales(plan.typography)
        if ui_scale is not None:
            values["app_state.theme-app-state-v1.state.uiFontScale"] = ui_scale
        if code_scale is not None:
            values["app_state.theme-app-state-v1.state.codeFontScale"] = code_scale
    return values


def _read_db_snapshot(conn: sqlite3.Connection) -> tuple[bool, bool, dict[str, dict[str, Any]], dict[str, dict[str, Any]], str]:
    """Validate v1.8.0 user_settings and app_state tables and read managed rows."""
    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('app_state', 'user_settings')").fetchall()
    }
    if "user_settings" not in tables:
        return False, False, {}, {}, "GitHub Copilot data.db is missing v1.8.0 user_settings table"
    if "app_state" not in tables:
        return False, False, {}, {}, "GitHub Copilot data.db is missing app_state table"

    us_cols = {row[1] for row in conn.execute('PRAGMA table_info("user_settings")').fetchall()}
    required_us_cols = {"kind", "name", "value", "revision", "updated_at", "deleted"}
    if not required_us_cols <= us_cols:
        return False, False, {}, {}, "GitHub Copilot user_settings table has unexpected columns"

    as_cols = [row[1] for row in conn.execute('PRAGMA table_info("app_state")').fetchall()]
    if "key" not in as_cols or "value" not in as_cols:
        return False, False, {}, {}, "GitHub Copilot app_state table has unexpected columns"
    has_as_updated_at = "updated_at" in as_cols

    user_rows: dict[str, dict[str, Any]] = {}
    for name in _ALL_USER_SETTING_NAMES:
        row = conn.execute(
            "SELECT value, revision, updated_at, deleted FROM user_settings WHERE kind = ? AND name = ?",
            (USER_SETTINGS_KIND, name),
        ).fetchone()
        if row is None:
            user_rows[name] = {"present": False, "raw_value": None, "parsed": None, "revision": 0, "updated_at": None, "deleted": 0}
            continue
        raw_value, revision, updated_at, deleted = row
        if not isinstance(raw_value, str):
            return False, has_as_updated_at, {}, {}, f"GitHub Copilot user_settings['{name}'] value must be JSON text"
        try:
            parsed = json.loads(raw_value)
        except json.JSONDecodeError as error:
            return False, has_as_updated_at, {}, {}, f"GitHub Copilot user_settings['{name}'] has invalid JSON: {error}"
        user_rows[name] = {
            "present": True,
            "raw_value": raw_value,
            "parsed": parsed,
            "revision": int(revision) if _is_strict_int(revision) else 0,
            "updated_at": updated_at if isinstance(updated_at, str) else None,
            "deleted": int(deleted) if _is_strict_int(deleted) else 0,
        }

    select_cols = "key, value, updated_at" if has_as_updated_at else "key, value, NULL"
    app_rows: dict[str, dict[str, Any]] = {}
    for key in (THEME_APP_STATE_KEY, FIRST_PAINT_KEY):
        row = conn.execute(f"SELECT {select_cols} FROM app_state WHERE key = ?", (key,)).fetchone()
        if row is None:
            app_rows[key] = {"present": False, "raw_value": None, "updated_at": None, "parsed": None}
            continue
        raw_value = row[1]
        if not isinstance(raw_value, str):
            return False, has_as_updated_at, {}, {}, f"GitHub Copilot app_state['{key}'] value must be JSON text"
        try:
            parsed = json.loads(raw_value)
        except json.JSONDecodeError as error:
            return False, has_as_updated_at, {}, {}, f"GitHub Copilot app_state['{key}'] has invalid JSON: {error}"
        if not isinstance(parsed, dict):
            return False, has_as_updated_at, {}, {}, f"GitHub Copilot app_state['{key}'] must be a JSON object"
        if key == THEME_APP_STATE_KEY:
            version = parsed.get("version")
            if not _is_strict_int(version) or version != THEME_SETTINGS_VERSION:
                return False, has_as_updated_at, {}, {}, (
                    f"Unsupported GitHub Copilot {THEME_APP_STATE_KEY} version: {version!r} (expected {THEME_SETTINGS_VERSION})"
                )
            if not isinstance(parsed.get("state"), dict):
                return False, has_as_updated_at, {}, {}, f"GitHub Copilot {THEME_APP_STATE_KEY}.state must be a JSON object"
        app_rows[key] = {
            "present": True,
            "raw_value": raw_value,
            "updated_at": row[2] if isinstance(row[2], str) else None,
            "parsed": parsed,
        }
    return True, has_as_updated_at, user_rows, app_rows, "ok"


def _read_and_validate_db(path: Path) -> tuple[bool, Path | None, bool, dict[str, dict[str, Any]], dict[str, dict[str, Any]], str]:
    ok_path, resolved, path_err = verify_unredirected_path(path, "GitHub Copilot data.db", require_file=True)
    if not ok_path or resolved is None:
        return False, None, False, {}, {}, path_err
    try:
        with contextlib.closing(sqlite3.connect(f"{resolved.as_uri()}?mode=ro", uri=True)) as conn:
            ok_rows, has_updated_at, user_rows, app_rows, row_err = _read_db_snapshot(conn)
    except (sqlite3.Error, OSError, ValueError) as error:
        return False, resolved, False, {}, {}, f"GitHub Copilot data.db unreadable: {error}"
    if not ok_rows:
        return False, resolved, has_updated_at, {}, {}, row_err
    return True, resolved, has_updated_at, user_rows, app_rows, "ok"


def _read_legacy_app_state_snapshot(
    conn: sqlite3.Connection, *, expected_version: int
) -> tuple[bool, bool, dict[str, dict[str, Any]], str]:
    """Validate app_state table and read legacy v6/v7 theme-settings-v2 + first-paint rows."""
    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='app_state'").fetchall()
    }
    if "app_state" not in tables:
        return False, False, {}, "GitHub Copilot data.db is missing app_state table"
    as_cols = [row[1] for row in conn.execute('PRAGMA table_info("app_state")').fetchall()]
    if "key" not in as_cols or "value" not in as_cols:
        return False, False, {}, "GitHub Copilot app_state table has unexpected columns"
    has_updated_at = "updated_at" in as_cols
    select_cols = "key, value, updated_at" if has_updated_at else "key, value, NULL"
    rows: dict[str, dict[str, Any]] = {}
    for key in (_LEGACY_THEME_SETTINGS_KEY, FIRST_PAINT_KEY):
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
        if key == _LEGACY_THEME_SETTINGS_KEY:
            version = parsed.get("version")
            if not _is_strict_int(version) or version != expected_version:
                return False, has_updated_at, {}, (
                    f"Unsupported GitHub Copilot {_LEGACY_THEME_SETTINGS_KEY} version: {version!r} (expected {expected_version})"
                )
            if not isinstance(parsed.get("state"), dict):
                return False, has_updated_at, {}, f"GitHub Copilot {_LEGACY_THEME_SETTINGS_KEY}.state must be a JSON object"
        rows[key] = {
            "present": True,
            "raw_value": raw_value,
            "updated_at": row[2] if isinstance(row[2], str) else None,
            "parsed": parsed,
        }
    return True, has_updated_at, rows, "ok"


def _read_and_validate_legacy_db(
    path: Path, *, expected_version: int
) -> tuple[bool, Path | None, bool, dict[str, dict[str, Any]], str]:
    ok_path, resolved, path_err = verify_unredirected_path(path, "GitHub Copilot data.db", require_file=True)
    if not ok_path or resolved is None:
        return False, None, False, {}, path_err
    try:
        with contextlib.closing(sqlite3.connect(f"{resolved.as_uri()}?mode=ro", uri=True)) as conn:
            ok_rows, has_updated_at, rows, row_err = _read_legacy_app_state_snapshot(conn, expected_version=expected_version)
    except (sqlite3.Error, OSError, ValueError) as error:
        return False, resolved, False, {}, f"GitHub Copilot data.db unreadable: {error}"
    if not ok_rows:
        return False, resolved, has_updated_at, {}, row_err
    return True, resolved, has_updated_at, rows, "ok"


def _legacy_state_digest(rows: Mapping[str, Mapping[str, Any]]) -> str:
    canonical = {
        key: {
            "present": bool(rows[key]["present"]),
            "raw_value": rows[key]["raw_value"],
            "updated_at": rows[key]["updated_at"],
        }
        for key in (_LEGACY_THEME_SETTINGS_KEY, FIRST_PAINT_KEY)
        if key in rows
    }
    encoded = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _state_digest(user_rows: Mapping[str, Mapping[str, Any]], app_rows: Mapping[str, Mapping[str, Any]]) -> str:
    canonical = {
        "user_settings": {
            name: {
                "present": bool(user_rows[name]["present"]),
                "raw_value": user_rows[name]["raw_value"],
                "revision": user_rows[name]["revision"],
                "deleted": user_rows[name]["deleted"],
            }
            for name in _ALL_USER_SETTING_NAMES
            if name in user_rows
        },
        "app_state": {
            key: {
                "present": bool(app_rows[key]["present"]),
                "raw_value": app_rows[key]["raw_value"],
                "updated_at": app_rows[key]["updated_at"],
            }
            for key in (THEME_APP_STATE_KEY, FIRST_PAINT_KEY)
            if key in app_rows
        },
    }
    encoded = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def discover_github_copilot_instance(
    userprofile: Path | None = None,
    *,
    explicit_data_db: Path | None = None,
) -> dict[str, Any]:
    """Discover and validate the local GitHub Copilot v1.8.0+ desktop SQLite store."""
    env_db = os.environ.get("ONE_TONE_GITHUB_COPILOT_DATA_DB")
    copilot_home = os.environ.get("COPILOT_HOME")
    if explicit_data_db is not None:
        candidate, source = _abs_unexpanded_path(explicit_data_db), "explicit"
    elif env_db:
        candidate, source = _abs_unexpanded_path(Path(env_db)), "env"
    elif copilot_home:
        raw_candidate = _abs_unexpanded_path(Path(copilot_home) / "data.db")
        # Resolve Scoop's current -> persist junction at discovery time while preserving symlink guards on data.db itself.
        if raw_candidate.is_file() and not raw_candidate.is_symlink():
            candidate = Path(os.path.realpath(str(raw_candidate)))
        else:
            candidate = raw_candidate
        source = "copilot_home"
    else:
        home = userprofile if userprofile is not None else Path(os.environ.get("USERPROFILE", Path.home()))
        candidate, source = _abs_unexpanded_path(home / ".copilot" / "data.db"), "default"

    ok, _, _, _, app_rows, reason = _read_and_validate_db(candidate)
    if not ok:
        return {"status": "skipped", "reason": reason}
    return {
        "status": "ok",
        "data_db_path": str(candidate),
        "schema_version": THEME_SETTINGS_VERSION,
        "has_theme_app_state": bool(app_rows[THEME_APP_STATE_KEY]["present"]),
        "source": source,
    }


def _upsert_user_setting(
    conn: sqlite3.Connection,
    *,
    name: str,
    raw_value: str,
    updated_at: str | None = None,
) -> None:
    timestamp = updated_at if updated_at is not None else _utc_now_iso()
    conn.execute(
        "INSERT INTO user_settings (kind, name, value, revision, updated_at, deleted) "
        "VALUES (?, ?, ?, 1, ?, 0) "
        "ON CONFLICT(kind, name) DO UPDATE SET "
        "value = excluded.value, revision = user_settings.revision + 1, updated_at = excluded.updated_at, deleted = 0",
        (USER_SETTINGS_KIND, name, raw_value, timestamp),
    )


def _restore_user_setting(conn: sqlite3.Connection, name: str, saved: Mapping[str, Any]) -> None:
    if saved.get("present"):
        conn.execute(
            "INSERT INTO user_settings (kind, name, value, revision, updated_at, deleted) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(kind, name) DO UPDATE SET "
            "value = excluded.value, revision = excluded.revision, updated_at = excluded.updated_at, deleted = excluded.deleted",
            (
                USER_SETTINGS_KIND,
                name,
                str(saved["raw_value"]),
                int(saved.get("revision", 1)),
                str(saved.get("updated_at") or _utc_now_iso()),
                int(saved.get("deleted", 0)),
            ),
        )
    else:
        conn.execute("DELETE FROM user_settings WHERE kind = ? AND name = ?", (USER_SETTINGS_KIND, name))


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

    def _load_checked(self) -> tuple[bool, Path | None, dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, Any], str]:
        instance = self._resolve_instance()
        if instance.get("status") != "ok" or not instance.get("data_db_path"):
            return False, None, {}, {}, instance, str(instance.get("reason") or "GitHub Copilot data.db not found")
        path = Path(str(instance["data_db_path"]))
        ok, _, _, user_rows, app_rows, reason = _read_and_validate_db(path)
        if not ok:
            return False, path, {}, {}, instance, reason
        return True, path, user_rows, app_rows, instance, "ok"

    def detect(self) -> AdapterResult:
        ok, path, _, _, instance, reason = self._load_checked()
        if not ok or path is None:
            return self._skip(reason)
        return AdapterResult(
            self.target,
            "ok",
            False,
            True,
            f"verified GitHub Copilot v1.8.0+ user_settings store ({path}); closest preset + terminal font + font scales; rendering untested",
            version=GITHUB_COPILOT_SCHEMA_V1,
            metadata=self._metadata(target_instance=instance),
        )

    def snapshot(self, backup_dir: Path) -> AdapterResult:
        ok, path, user_rows, app_rows, instance, reason = self._load_checked()
        if not ok or path is None:
            return self._skip(reason)
        blocked, block_reason, was_closed = self._ensure_process_stopped()
        if blocked:
            return self._skip(block_reason, instance=instance)
        if was_closed:
            ok, path, user_rows, app_rows, instance, reason = self._load_checked()
            if not ok or path is None:
                return self._skip(reason)

        try:
            app_state_row = app_rows[THEME_APP_STATE_KEY]
            if app_state_row["present"]:
                as_obj = app_state_row["parsed"]["state"]
                scale_fields = {
                    key: ({"present": True, "value": copy.deepcopy(as_obj[key])} if key in as_obj else {"present": False})
                    for key in _SCALE_STATE_KEYS
                }
            else:
                scale_fields = {key: {"present": False} for key in _SCALE_STATE_KEYS}

            first_paint_row = app_rows[FIRST_PAINT_KEY]
            state_payload = {
                "schema": GITHUB_COPILOT_SCHEMA_V1,
                "schema_version": THEME_SETTINGS_VERSION,
                "data_db_path": str(path),
                "snapshot_state_sha256": _state_digest(user_rows, app_rows),
                "user_settings": {
                    name: {
                        "present": bool(user_rows[name]["present"]),
                        "raw_value": user_rows[name]["raw_value"],
                        "revision": user_rows[name]["revision"],
                        "updated_at": user_rows[name]["updated_at"],
                        "deleted": user_rows[name]["deleted"],
                    }
                    for name in _ALL_USER_SETTING_NAMES
                },
                "theme_app_state": {
                    "present": bool(app_state_row["present"]),
                    "updated_at": app_state_row["updated_at"],
                    "raw_value": app_state_row["raw_value"],
                    "managed_fields": scale_fields,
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
                "GitHub Copilot v1.8.0 user_settings and app_state snapshot saved",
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
        if not isinstance(state, dict) or state.get("schema") != GITHUB_COPILOT_SCHEMA_V1 or state.get("schema_version") != THEME_SETTINGS_VERSION:
            return False, None, "GitHub Copilot snapshot schema version is invalid"
        snap_path, snap_sha = state.get("data_db_path"), state.get("snapshot_state_sha256")
        if not isinstance(snap_path, str) or not snap_path or not Path(snap_path).is_absolute():
            return False, None, f"GitHub Copilot snapshot data_db_path is invalid: {snap_path!r}"
        if not isinstance(snap_sha, str) or len(snap_sha) != 64:
            return False, None, "GitHub Copilot snapshot state is missing snapshot_state_sha256"
        return True, (_norm_path(snap_path), snap_sha), "ok"

    def apply_with_backup(self, plan: Plan, backup_dir: Path) -> AdapterResult:
        return self.apply(plan, backup_dir=backup_dir)

    def apply(self, plan: Plan, *, backup_dir: Path | None = None) -> AdapterResult:
        expected_snapshot: tuple[str, str] | None = None
        if backup_dir is not None:
            ok_guard, expected_snapshot, guard_err = self._read_snapshot_guard(backup_dir)
            if not ok_guard or expected_snapshot is None:
                return self._fail(f"GitHub Copilot apply aborted before write: {guard_err}", aborted_before_write=True)

        ok, path, user_rows, app_rows, instance, reason = self._load_checked()
        if not ok or path is None:
            if expected_snapshot is not None:
                return self._fail(
                    f"GitHub Copilot apply aborted before write (data.db invalid since snapshot): {reason}",
                    aborted_before_write=True,
                )
            return self._skip(reason)

        mono_font = str(plan.typography["mono_font"]) if plan.has_typography and plan.typography.get("mono_font") else None
        ui_scale, code_scale, scale_approximated = effective_copilot_scales(plan.typography)
        want_scales = ui_scale is not None or code_scale is not None
        want_color = plan.has_color
        if not want_color and mono_font is None and not want_scales:
            return self._skip("GitHub Copilot has no applicable fields for this Plan", instance=instance)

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
            ok, path, user_rows, app_rows, instance, reason = self._load_checked()
            if not ok or path is None:
                if expected_snapshot is not None:
                    return self._fail(
                        f"GitHub Copilot apply aborted before write (data.db invalid after closing app): {reason}",
                        aborted_before_write=True,
                    )
                return self._skip(reason)

        if expected_snapshot is not None and (_norm_path(path), _state_digest(user_rows, app_rows)) != expected_snapshot:
            return self._fail(f"GitHub Copilot state changed since snapshot: {path}", aborted_before_write=True)

        committed = False
        try:
            ok_path, resolved, path_err = verify_unredirected_path(path, "GitHub Copilot data.db", require_file=True)
            if not ok_path or resolved is None:
                raise _WriteTargetRedirectedError(path_err)
            blocked_now, block_msg = self._is_process_blocked()
            if blocked_now:
                raise _LiveProcessBlockedError(block_msg)

            managed_user_keys: list[str] = []
            managed_scale_keys: list[str] = []
            if want_color:
                managed_user_keys.extend(_COLOR_USER_SETTING_NAMES)
            if mono_font is not None:
                managed_user_keys.append("terminal.fontFamily")
            if ui_scale is not None:
                managed_scale_keys.append("uiFontScale")
            if code_scale is not None:
                managed_scale_keys.append("codeFontScale")

            managed_manifest = {
                "user_settings": managed_user_keys,
                "scale_keys": managed_scale_keys,
                "first_paint": want_color,
            }
            self._last_managed = managed_manifest
            if backup_dir is not None:
                atomic_write_text(backup_dir / "github-copilot-managed.json", json.dumps(managed_manifest, sort_keys=True))

            with contextlib.closing(sqlite3.connect(str(resolved), isolation_level=None)) as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    ok_cur, has_updated_at, cur_user, cur_app, cur_err = _read_db_snapshot(conn)
                    if not ok_cur:
                        raise _WriteTargetRedirectedError(f"GitHub Copilot data.db invalid before commit: {cur_err}")
                    if _state_digest(cur_user, cur_app) != _state_digest(user_rows, app_rows):
                        raise _WriteTargetRedirectedError(f"GitHub Copilot state changed concurrently before commit: {path}")
                    blocked_commit, commit_block_msg = self._is_process_blocked()
                    if blocked_commit:
                        raise _LiveProcessBlockedError(commit_block_msg)
                    ok_final, _, final_path_err = verify_unredirected_path(path, "GitHub Copilot data.db", require_file=True)
                    if not ok_final:
                        raise _WriteTargetRedirectedError(final_path_err)

                    now = _utc_now_iso()
                    if want_color and preset is not None:
                        _upsert_user_setting(conn, name="appearance.theme.name", raw_value=json.dumps(preset.name), updated_at=now)
                        _upsert_user_setting(conn, name="appearance.theme.mode", raw_value=json.dumps("system"), updated_at=now)
                        _upsert_user_setting(conn, name="appearance.terminal.mode", raw_value=json.dumps("system"), updated_at=now)
                        tone = self._effective_tone()
                        bg_hex = preset.light_bg if tone == "light" else preset.dark_bg
                        fp_payload = {"mode": "system", "tone": tone, "color": _first_paint_rgba(bg_hex)}
                        _upsert_app_state(
                            conn,
                            has_updated_at=has_updated_at,
                            key=FIRST_PAINT_KEY,
                            raw_value=json.dumps(fp_payload, ensure_ascii=False, separators=(",", ":")),
                            updated_at=now,
                        )

                    if mono_font is not None:
                        _upsert_user_setting(conn, name="terminal.fontFamily", raw_value=json.dumps(mono_font), updated_at=now)

                    if want_scales:
                        as_row = cur_app[THEME_APP_STATE_KEY]
                        if as_row["present"]:
                            as_payload = copy.deepcopy(as_row["parsed"])
                        else:
                            as_payload = {"state": copy.deepcopy(_DEFAULT_APP_STATE), "version": THEME_SETTINGS_VERSION}
                        if ui_scale is not None:
                            as_payload["state"]["uiFontScale"] = ui_scale
                        if code_scale is not None:
                            as_payload["state"]["codeFontScale"] = code_scale
                        _upsert_app_state(
                            conn,
                            has_updated_at=has_updated_at,
                            key=THEME_APP_STATE_KEY,
                            raw_value=json.dumps(as_payload, ensure_ascii=False, separators=(",", ":")),
                            updated_at=now,
                        )

                    conn.execute("COMMIT")
                    committed = True
                except BaseException:
                    if conn.in_transaction:
                        conn.execute("ROLLBACK")
                    raise

            parts: list[str] = []
            if want_color and preset is not None and score is not None:
                parts.append(f"preset {preset.name!r} (OKLab distance {score:.3f}, approximate)")
            if mono_font is not None:
                parts.append(f"terminal.fontFamily={mono_font!r}")
            if want_scales:
                scale_desc = ", ".join(
                    f"{k}={v}%" for k, v in (("uiFontScale", ui_scale), ("codeFontScale", code_scale)) if v is not None
                )
                parts.append(scale_desc + (" (derived from px)" if scale_approximated else ""))
            is_partial = bool(want_color or scale_approximated)
            return AdapterResult(
                self.target,
                "partial" if is_partial else "ok",
                True,
                False,
                f"GitHub Copilot updated ({'; '.join(parts)}); rendering untested",
                version=GITHUB_COPILOT_SCHEMA_V1,
                metadata=self._metadata(plan, "applied", target_instance=instance, matched_preset=preset.name if preset else None, preset_score=score),
            )
        except _LiveProcessBlockedError as error:
            return self._skip(str(error), instance=instance)
        except (_WriteTargetRedirectedError, sqlite3.Error, OSError, ValueError) as error:
            return self._fail(
                f"GitHub Copilot apply failed after commit: {error}" if committed else f"GitHub Copilot apply failed: {error}",
                changed=committed,
                aborted_before_write=not committed,
            )

    def verify(self, plan: Plan) -> AdapterResult:
        instance = self._resolve_instance()
        if instance.get("status") != "ok" or not instance.get("data_db_path"):
            return self._skip(str(instance.get("reason") or "GitHub Copilot data.db not found"))

        mono_font = str(plan.typography["mono_font"]) if plan.has_typography and plan.typography.get("mono_font") else None
        ui_scale, code_scale, scale_approximated = effective_copilot_scales(plan.typography)
        want_scales = ui_scale is not None or code_scale is not None
        want_color = plan.has_color
        if not want_color and mono_font is None and not want_scales:
            return self._skip("GitHub Copilot has no applicable fields for this Plan", instance=instance)

        ok, path, user_rows, app_rows, instance, reason = self._load_checked()
        if not ok or path is None:
            return self._fail(
                f"GitHub Copilot verify failed: {reason}",
                metadata=self._metadata(plan, "failed", target_instance={"status": "skipped", "reason": reason}),
            )

        preset: GitHubCopilotPreset | None = None
        score: float | None = None
        mismatches: list[str] = []

        if want_color:
            try:
                preset, score = _preset_for_plan(plan, instance if self._frozen_instance is not None else None)
            except ValueError as error:
                return self._fail(f"GitHub Copilot verify failed: {error}")
            for name, expected in (
                ("appearance.theme.name", preset.name),
                ("appearance.theme.mode", "system"),
                ("appearance.terminal.mode", "system"),
            ):
                row = user_rows[name]
                if not row["present"] or row["deleted"] != 0 or row["parsed"] != expected:
                    mismatches.append(f"user_settings.{name}")
            fp_row = app_rows[FIRST_PAINT_KEY]
            if not fp_row["present"] or not isinstance(fp_row["parsed"], dict):
                mismatches.append(FIRST_PAINT_KEY)
            else:
                fp = fp_row["parsed"]
                allowed_colors = (_first_paint_rgba(preset.light_bg), _first_paint_rgba(preset.dark_bg))
                if fp.get("mode") != "system" or fp.get("tone") not in {"light", "dark"} or fp.get("color") not in allowed_colors:
                    mismatches.append(FIRST_PAINT_KEY)

        if mono_font is not None:
            row = user_rows["terminal.fontFamily"]
            if not row["present"] or row["deleted"] != 0 or row["parsed"] != mono_font:
                mismatches.append("user_settings.terminal.fontFamily")

        if want_scales:
            as_row = app_rows[THEME_APP_STATE_KEY]
            if not as_row["present"] or not isinstance(as_row["parsed"], dict):
                mismatches.append(THEME_APP_STATE_KEY)
            else:
                as_state = as_row["parsed"]["state"]
                if ui_scale is not None and (not _is_strict_int(as_state.get("uiFontScale")) or as_state.get("uiFontScale") != ui_scale):
                    mismatches.append("uiFontScale")
                if code_scale is not None and (not _is_strict_int(as_state.get("codeFontScale")) or as_state.get("codeFontScale") != code_scale):
                    mismatches.append("codeFontScale")

        verified = not mismatches
        is_partial = bool(want_color or scale_approximated)
        status = ("partial" if is_partial else "ok") if verified else "failed"
        return AdapterResult(
            self.target,
            status,
            False,
            verified,
            f"GitHub Copilot settings verified ({preset.name!r} approximate); rendering untested"
            if verified and preset is not None
            else "GitHub Copilot typography settings verified; rendering untested"
            if verified
            else f"GitHub Copilot mismatch ({', '.join(mismatches)}); rendering untested",
            version=GITHUB_COPILOT_SCHEMA_V1,
            metadata=self._metadata(
                plan,
                "verified" if verified else "failed",
                target_instance=instance,
                matched_preset=preset.name if preset else None,
                preset_score=score,
            ),
        )

    def _load_rollback_state(self, backup_dir: Path, metadata: Mapping[str, Any] | None) -> tuple[dict[str, Any] | None, Path | None, str]:
        state_path = backup_dir / "github-copilot-state.json"
        if not state_path.is_file():
            return None, None, "GitHub Copilot backup state not found"
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            return None, None, f"GitHub Copilot backup state unreadable: {error}"
        if not isinstance(state, dict):
            return None, None, "GitHub Copilot backup state is invalid"
        schema = state.get("schema")
        if schema == GITHUB_COPILOT_SCHEMA_V1:
            if (
                state.get("schema_version") != THEME_SETTINGS_VERSION
                or not isinstance(state.get("user_settings"), dict)
                or not isinstance(state.get("theme_app_state"), dict)
                or not isinstance(state.get("first_paint"), dict)
            ):
                return None, None, "GitHub Copilot backup state is invalid"
        elif schema in _LEGACY_SCHEMAS:
            expected_legacy_version = 6 if schema == "github-copilot-app-state-v6" else 7
            if state.get("schema_version", 6 if schema == "github-copilot-app-state-v6" else None) != expected_legacy_version:
                return None, None, "GitHub Copilot rollback snapshot theme schema version is unsupported"
            theme_snap = state.get("theme_settings")
            fp_snap = state.get("first_paint")
            if not isinstance(theme_snap, dict) or not isinstance(fp_snap, dict):
                return None, None, "GitHub Copilot backup state is invalid"
            if not isinstance(theme_snap.get("managed_fields"), dict):
                return None, None, "GitHub Copilot backup state is missing managed_fields"
            for key in _LEGACY_MANAGED_STATE_KEYS:
                entry = theme_snap["managed_fields"].get(key)
                if not isinstance(entry, dict) or (entry.get("present") and "value" not in entry):
                    return None, None, f"GitHub Copilot backup state is invalid for {key}"
            if theme_snap.get("present") and not isinstance(theme_snap.get("raw_value"), str):
                return None, None, "GitHub Copilot backup state is missing raw_value for theme_settings"
            if fp_snap.get("present") and not isinstance(fp_snap.get("raw_value"), str):
                return None, None, "GitHub Copilot backup state is missing raw_value for first_paint"
            state["schema_version"] = expected_legacy_version
        else:
            return None, None, "GitHub Copilot backup state is invalid"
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

    def _rollback_legacy(self, state: Mapping[str, Any], frozen_path: Path) -> AdapterResult:
        expected_version = int(state["schema_version"])
        theme_snap = state["theme_settings"]
        fp_snap = state["first_paint"]

        ok_load, _, _, cur_rows, load_err = _read_and_validate_legacy_db(frozen_path, expected_version=expected_version)
        if not ok_load:
            return self._fail(f"GitHub Copilot rollback aborted (data.db invalid): {load_err}")

        blocked, block_reason, was_closed = self._ensure_process_stopped()
        if blocked:
            return self._fail(block_reason)
        if was_closed:
            ok_load, _, _, cur_rows, load_err = _read_and_validate_legacy_db(frozen_path, expected_version=expected_version)
            if not ok_load:
                return self._fail(f"GitHub Copilot rollback aborted (data.db invalid after shutdown): {load_err}")

        committed = False
        try:
            ok_path, resolved, path_err = verify_unredirected_path(frozen_path, "GitHub Copilot data.db", require_file=True)
            if not ok_path or resolved is None:
                raise _WriteTargetRedirectedError(path_err)
            blocked_now, block_msg = self._is_process_blocked()
            if blocked_now:
                raise _LiveProcessBlockedError(block_msg)

            with contextlib.closing(sqlite3.connect(str(resolved), isolation_level=None)) as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    ok_cur, has_updated_at, cur_rows_tx, cur_err = _read_legacy_app_state_snapshot(
                        conn, expected_version=expected_version
                    )
                    if not ok_cur:
                        raise _WriteTargetRedirectedError(f"GitHub Copilot data.db invalid before rollback commit: {cur_err}")
                    if _legacy_state_digest(cur_rows_tx) != _legacy_state_digest(cur_rows):
                        raise _WriteTargetRedirectedError(f"GitHub Copilot state changed concurrently before rollback commit: {frozen_path}")
                    blocked_commit, commit_block_msg = self._is_process_blocked()
                    if blocked_commit:
                        raise _LiveProcessBlockedError(commit_block_msg)
                    ok_final, _, final_path_err = verify_unredirected_path(frozen_path, "GitHub Copilot data.db", require_file=True)
                    if not ok_final:
                        raise _WriteTargetRedirectedError(final_path_err)

                    current_theme = cur_rows_tx[_LEGACY_THEME_SETTINGS_KEY]
                    if not theme_snap.get("present"):
                        conn.execute("DELETE FROM app_state WHERE key = ?", (_LEGACY_THEME_SETTINGS_KEY,))
                    else:
                        if current_theme["present"]:
                            restored_obj = copy.deepcopy(current_theme["parsed"])
                            restored_state = restored_obj["state"]
                            for key in _LEGACY_MANAGED_STATE_KEYS:
                                snap_entry = theme_snap["managed_fields"][key]
                                if snap_entry.get("present"):
                                    restored_state[key] = copy.deepcopy(snap_entry["value"])
                                else:
                                    restored_state.pop(key, None)
                            raw_theme = json.dumps(restored_obj, ensure_ascii=False, separators=(",", ":"))
                        else:
                            raw_theme = str(theme_snap["raw_value"])
                        _upsert_app_state(
                            conn,
                            has_updated_at=has_updated_at,
                            key=_LEGACY_THEME_SETTINGS_KEY,
                            raw_value=raw_theme,
                            updated_at=theme_snap.get("updated_at"),
                        )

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

                    conn.execute("COMMIT")
                    committed = True
                except BaseException:
                    if conn.in_transaction:
                        conn.execute("ROLLBACK")
                    raise
        except (_LiveProcessBlockedError, _WriteTargetRedirectedError) as error:
            return self._fail(str(error))
        except (sqlite3.Error, OSError, ValueError) as error:
            return self._fail(
                f"GitHub Copilot rollback failed after commit: {error}" if committed else f"GitHub Copilot rollback failed: {error}",
                changed=committed,
            )

        ok_verify, _, _, verify_rows, _ = _read_and_validate_legacy_db(frozen_path, expected_version=expected_version)
        restored = False
        if ok_verify:
            verified_theme = verify_rows[_LEGACY_THEME_SETTINGS_KEY]
            if not theme_snap.get("present"):
                theme_ok = not verified_theme["present"]
            elif verified_theme["present"]:
                v_state = verified_theme["parsed"]["state"]
                theme_ok = all(
                    (
                        key in v_state
                        and v_state[key] == theme_snap["managed_fields"][key]["value"]
                        and type(v_state[key]) is type(theme_snap["managed_fields"][key]["value"])
                    )
                    if theme_snap["managed_fields"][key].get("present")
                    else (key not in v_state)
                    for key in _LEGACY_MANAGED_STATE_KEYS
                )
            else:
                theme_ok = False
            verified_fp = verify_rows[FIRST_PAINT_KEY]
            if not fp_snap.get("present"):
                fp_ok = not verified_fp["present"]
            else:
                fp_ok = verified_fp["present"] and verified_fp["raw_value"] == fp_snap["raw_value"]
            restored = theme_ok and fp_ok

        return AdapterResult(
            self.target,
            "ok" if restored else "failed",
            True,
            restored,
            "GitHub Copilot legacy app_state restored (field-level)"
            if restored
            else "GitHub Copilot legacy field-level restore verification failed",
            version=str(state["schema"]),
        )

    def rollback(self, backup_dir: Path, metadata: Mapping[str, Any] | None = None) -> AdapterResult:
        state, frozen_path, state_err = self._load_rollback_state(backup_dir, metadata)
        if state is None or frozen_path is None:
            return self._fail(state_err)
        if state.get("schema") in _LEGACY_SCHEMAS:
            return self._rollback_legacy(state, frozen_path)

        ok_load, _, _, cur_user, cur_app, load_err = _read_and_validate_db(frozen_path)
        if not ok_load:
            return self._fail(f"GitHub Copilot rollback aborted (data.db invalid): {load_err}")

        blocked, block_reason, was_closed = self._ensure_process_stopped()
        if blocked:
            return self._fail(block_reason)
        if was_closed:
            ok_load, _, _, cur_user, cur_app, load_err = _read_and_validate_db(frozen_path)
            if not ok_load:
                return self._fail(f"GitHub Copilot rollback aborted (data.db invalid after shutdown): {load_err}")

        managed_manifest: dict[str, Any] | None = None
        managed_path = backup_dir / "github-copilot-managed.json"
        if managed_path.is_file():
            try:
                loaded = json.loads(managed_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    managed_manifest = loaded
            except (OSError, json.JSONDecodeError):
                managed_manifest = None
        elif self._last_managed is not None:
            managed_manifest = dict(self._last_managed)

        restore_user_keys = (
            [str(k) for k in managed_manifest.get("user_settings", []) if str(k) in _ALL_USER_SETTING_NAMES]
            if managed_manifest is not None
            else list(_ALL_USER_SETTING_NAMES)
        )
        restore_scale_keys = (
            [str(k) for k in managed_manifest.get("scale_keys", []) if str(k) in _SCALE_STATE_KEYS]
            if managed_manifest is not None
            else list(_SCALE_STATE_KEYS)
        )
        restore_first_paint = bool(managed_manifest.get("first_paint", True)) if managed_manifest is not None else True

        committed = False
        try:
            ok_path, resolved, path_err = verify_unredirected_path(frozen_path, "GitHub Copilot data.db", require_file=True)
            if not ok_path or resolved is None:
                raise _WriteTargetRedirectedError(path_err)
            blocked_now, block_msg = self._is_process_blocked()
            if blocked_now:
                raise _LiveProcessBlockedError(block_msg)

            saved_user = state["user_settings"]
            saved_app_state = state["theme_app_state"]
            saved_fp = state["first_paint"]

            with contextlib.closing(sqlite3.connect(str(resolved), isolation_level=None)) as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    ok_cur, has_updated_at, cur_user_tx, cur_app_tx, cur_err = _read_db_snapshot(conn)
                    if not ok_cur:
                        raise _WriteTargetRedirectedError(f"GitHub Copilot data.db invalid before rollback commit: {cur_err}")
                    if _state_digest(cur_user_tx, cur_app_tx) != _state_digest(cur_user, cur_app):
                        raise _WriteTargetRedirectedError(f"GitHub Copilot state changed concurrently before rollback commit: {frozen_path}")
                    blocked_commit, commit_block_msg = self._is_process_blocked()
                    if blocked_commit:
                        raise _LiveProcessBlockedError(commit_block_msg)
                    ok_final, _, final_path_err = verify_unredirected_path(frozen_path, "GitHub Copilot data.db", require_file=True)
                    if not ok_final:
                        raise _WriteTargetRedirectedError(final_path_err)

                    for name in restore_user_keys:
                        if name in saved_user:
                            _restore_user_setting(conn, name, saved_user[name])

                    if restore_scale_keys:
                        if saved_app_state.get("present"):
                            if cur_app_tx[THEME_APP_STATE_KEY]["present"]:
                                restored_as = copy.deepcopy(cur_app_tx[THEME_APP_STATE_KEY]["parsed"])
                            else:
                                restored_as = json.loads(saved_app_state["raw_value"])
                            as_fields = saved_app_state.get("managed_fields") or {}
                            for key in restore_scale_keys:
                                fstate = as_fields.get(key)
                                if isinstance(fstate, dict) and fstate.get("present"):
                                    restored_as["state"][key] = copy.deepcopy(fstate["value"])
                                else:
                                    restored_as["state"].pop(key, None)
                            _upsert_app_state(
                                conn,
                                has_updated_at=has_updated_at,
                                key=THEME_APP_STATE_KEY,
                                raw_value=json.dumps(restored_as, ensure_ascii=False, separators=(",", ":")),
                                updated_at=saved_app_state.get("updated_at"),
                            )
                        else:
                            conn.execute("DELETE FROM app_state WHERE key = ?", (THEME_APP_STATE_KEY,))

                    if restore_first_paint:
                        if saved_fp.get("present"):
                            _upsert_app_state(
                                conn,
                                has_updated_at=has_updated_at,
                                key=FIRST_PAINT_KEY,
                                raw_value=str(saved_fp["raw_value"]),
                                updated_at=saved_fp.get("updated_at"),
                            )
                        else:
                            conn.execute("DELETE FROM app_state WHERE key = ?", (FIRST_PAINT_KEY,))

                    conn.execute("COMMIT")
                    committed = True
                except BaseException:
                    if conn.in_transaction:
                        conn.execute("ROLLBACK")
                    raise

            ok_v, _, _, v_user, v_app, _ = _read_and_validate_db(frozen_path)
            restored_ok = ok_v
            if restored_ok:
                for name in restore_user_keys:
                    if name not in saved_user:
                        continue
                    exp = saved_user[name]
                    act = v_user[name]
                    if exp.get("present"):
                        restored_ok = restored_ok and act["present"] and act["raw_value"] == exp["raw_value"] and act["deleted"] == exp.get("deleted", 0)
                    else:
                        restored_ok = restored_ok and not act["present"]
                if restore_scale_keys:
                    if saved_app_state.get("present"):
                        restored_ok = restored_ok and v_app[THEME_APP_STATE_KEY]["present"]
                        if restored_ok:
                            st = v_app[THEME_APP_STATE_KEY]["parsed"]["state"]
                            as_fields = saved_app_state.get("managed_fields") or {}
                            for key in restore_scale_keys:
                                fstate = as_fields.get(key)
                                if isinstance(fstate, dict) and fstate.get("present"):
                                    restored_ok = restored_ok and st.get(key) == fstate["value"]
                                else:
                                    restored_ok = restored_ok and key not in st
                    else:
                        restored_ok = restored_ok and not v_app[THEME_APP_STATE_KEY]["present"]
                if restore_first_paint:
                    if saved_fp.get("present"):
                        restored_ok = restored_ok and v_app[FIRST_PAINT_KEY]["present"] and v_app[FIRST_PAINT_KEY]["raw_value"] == saved_fp["raw_value"]
                    else:
                        restored_ok = restored_ok and not v_app[FIRST_PAINT_KEY]["present"]

            return AdapterResult(
                self.target,
                "ok" if restored_ok else "failed",
                True,
                restored_ok,
                "GitHub Copilot v1.8.0 user_settings and app_state restored (field-level)"
                if restored_ok
                else "GitHub Copilot rollback verification failed",
                version=GITHUB_COPILOT_SCHEMA_V1,
            )
        except (_LiveProcessBlockedError, _WriteTargetRedirectedError) as error:
            return self._fail(str(error))
        except (sqlite3.Error, OSError, ValueError) as error:
            return self._fail(
                f"GitHub Copilot rollback failed after commit: {error}" if committed else f"GitHub Copilot rollback failed: {error}",
                changed=committed,
            )
