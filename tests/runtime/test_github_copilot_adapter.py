import contextlib
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

import pytest

from one_tone.adapters.github_copilot import (
    FIRST_PAINT_KEY,
    GITHUB_COPILOT_PRESETS,
    GITHUB_COPILOT_PRESETS_BY_NAME,
    GITHUB_COPILOT_SCHEMA_V1,
    THEME_APP_STATE_KEY,
    USER_SETTINGS_KIND,
    GitHubCopilotAdapter,
    discover_github_copilot_instance,
    match_github_copilot_preset,
)
from one_tone.palette import parse_hex_color
from one_tone.plan import create_plan, load_plan, save_plan
from one_tone.transaction import TransactionStatus, TransactionStore, apply_plan


def _create_copilot_db(
    db_path: Path,
    *,
    user_settings_rows: dict[str, Any] | None = None,
    raw_user_setting: tuple[str, str] | None = None,
    app_state_row: dict | None = None,
    first_paint_row: dict | None = None,
    raw_app_state_text: str | None = None,
    include_user_settings: bool = True,
    include_app_state: bool = True,
    with_updated_at: bool = True,
) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        if include_user_settings:
            conn.execute(
                "CREATE TABLE user_settings ("
                "kind TEXT NOT NULL, name TEXT NOT NULL, value TEXT NOT NULL, "
                "revision INTEGER NOT NULL, updated_at TEXT NOT NULL, deleted INTEGER NOT NULL DEFAULT 0, "
                "PRIMARY KEY (kind, name))"
            )
        if include_app_state:
            if with_updated_at:
                conn.execute(
                    "CREATE TABLE app_state (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL)"
                )
            else:
                conn.execute("CREATE TABLE app_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("CREATE TABLE sessions (id TEXT PRIMARY KEY, title TEXT NOT NULL)")
        conn.execute("INSERT INTO sessions (id, title) VALUES ('sess-1', 'Initial Session')")
        if include_user_settings and user_settings_rows:
            for name, value in user_settings_rows.items():
                conn.execute(
                    "INSERT INTO user_settings (kind, name, value, revision, updated_at, deleted) "
                    "VALUES (?, ?, ?, 1, ?, 0)",
                    (USER_SETTINGS_KIND, name, json.dumps(value), "2026-12-23T09:00:00.000Z"),
                )
        if include_user_settings and raw_user_setting is not None:
            name, raw_text = raw_user_setting
            conn.execute(
                "INSERT INTO user_settings (kind, name, value, revision, updated_at, deleted) "
                "VALUES (?, ?, ?, 1, ?, 0)",
                (USER_SETTINGS_KIND, name, raw_text, "2026-12-23T09:00:00.000Z"),
            )
        if include_app_state and (raw_app_state_text is not None or app_state_row is not None):
            payload = raw_app_state_text if raw_app_state_text is not None else json.dumps(app_state_row)
            if with_updated_at:
                conn.execute(
                    "INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?)",
                    (THEME_APP_STATE_KEY, payload, "2026-12-23T09:00:00.000Z"),
                )
            else:
                conn.execute("INSERT INTO app_state (key, value) VALUES (?, ?)", (THEME_APP_STATE_KEY, payload))
        if include_app_state and first_paint_row is not None:
            payload = json.dumps(first_paint_row)
            if with_updated_at:
                conn.execute(
                    "INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?)",
                    (FIRST_PAINT_KEY, payload, "2026-12-23T09:00:00.000Z"),
                )
            else:
                conn.execute("INSERT INTO app_state (key, value) VALUES (?, ?)", (FIRST_PAINT_KEY, payload))
        conn.commit()
    return db_path


def _default_user_settings(**overrides: Any) -> dict[str, Any]:
    rows: dict[str, Any] = {
        "appearance.theme.name": "GitHub",
        "appearance.theme.mode": "dark",
        "appearance.terminal.mode": "dark",
        "appearance.theme.highContrast": True,
        "appearance.theme.colorMode": "high-contrast",
        "appearance.theme.colorVisionProfile": "deuteranopia",
        "sessions.permissionMode": "ask",
    }
    rows.update(overrides)
    return rows


def _default_app_state(**overrides: Any) -> dict[str, Any]:
    state = {
        "recentThemes": ["Nord Midnight"],
        "codeFontScale": 115,
        "uiFontScale": 110,
    }
    state.update(overrides)
    return {"state": state, "version": 1}


def _read_db_rows(db_path: Path) -> tuple[dict[str, Any], dict | None, dict | None, list[tuple[str, str]]]:
    with contextlib.closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as conn:
        us_rows = {
            name: json.loads(value)
            for name, value in conn.execute(
                "SELECT name, value FROM user_settings WHERE kind = ? AND deleted = 0",
                (USER_SETTINGS_KIND,),
            ).fetchall()
        }
        as_row = conn.execute("SELECT value FROM app_state WHERE key = ?", (THEME_APP_STATE_KEY,)).fetchone()
        fp_row = conn.execute("SELECT value FROM app_state WHERE key = ?", (FIRST_PAINT_KEY,)).fetchone()
        sessions = conn.execute("SELECT id, title FROM sessions ORDER BY id").fetchall()
    return (
        us_rows,
        json.loads(as_row[0]) if as_row else None,
        json.loads(fp_row[0]) if fp_row else None,
        sessions,
    )


def test_github_copilot_preset_catalog_integrity():
    assert len(GITHUB_COPILOT_PRESETS) == 59
    assert len(GITHUB_COPILOT_PRESETS_BY_NAME) == 59
    for preset in GITHUB_COPILOT_PRESETS:
        for hex_color in (preset.light_bg, preset.dark_bg, preset.light_accent, preset.dark_accent):
            parse_hex_color(hex_color)


def test_copilot_matching_scores_both_modes_and_avoids_forcing_warm_gray_to_orange():
    from one_tone.github_copilot_presets import preset_distances
    from one_tone.palette import generate_mode_palettes

    seed = "#8A7A6A"
    palettes = generate_mode_palettes(seed)
    best, score = match_github_copilot_preset(seed, palettes=palettes)
    assert (best, score) == match_github_copilot_preset(seed)
    assert best.name == "Tearout"
    distances = preset_distances(palettes, best)
    assert set(distances) == {"light_surface", "dark_surface", "light_accent", "dark_accent"}
    assert score == sum(distances.values()) / 4
    old_orange = GITHUB_COPILOT_PRESETS_BY_NAME["IC Orange PPL"]
    assert score < sum(preset_distances(palettes, old_orange).values()) / 4


def test_distant_copilot_preset_always_applies_closest_preset_automatically(tmp_path):
    db = _create_copilot_db(
        tmp_path / "data.db",
        user_settings_rows=_default_user_settings(),
        app_state_row=_default_app_state(),
    )
    adapter = GitHubCopilotAdapter(
        data_db_path=db,
        process_probe=lambda: ("stopped", "test"),
    )
    instance = {"github-copilot": adapter.target_instance()}
    plan = create_plan("#FF00FF", ["github-copilot"], target_instances=instance)
    details = plan.target_instances["github-copilot"]
    assert details["preset_outside_tolerance"] is True
    assert details["allow_distant_preset"] is True

    path = save_plan(plan, tmp_path)
    loaded = load_plan(path.stem, tmp_path)
    assert loaded.target_instances["github-copilot"]["preset_name"] == details["preset_name"]

    store = TransactionStore(tmp_path / "transactions")
    result = apply_plan(loaded, {"github-copilot": adapter}, store, confirm=True)
    assert result.status == TransactionStatus.PARTIAL
    us_after, _, _, _ = _read_db_rows(db)
    assert us_after["appearance.theme.name"] == details["preset_name"]
    assert us_after["appearance.theme.mode"] == "system"
    assert us_after["appearance.terminal.mode"] == "system"


def test_discovery_precedence_and_fail_closed_validation(tmp_path, monkeypatch):
    missing = tmp_path / "missing.db"
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(missing))
    assert discover_github_copilot_instance(userprofile=tmp_path)["status"] == "skipped"

    # Legacy v1.6.0 database (missing user_settings table) is skipped fail-closed
    legacy_db = _create_copilot_db(
        tmp_path / "legacy-v16.db",
        include_user_settings=False,
        include_app_state=True,
        app_state_row={"state": {}, "version": 7},
    )
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(legacy_db))
    assert discover_github_copilot_instance()["status"] == "skipped"

    no_app_state = _create_copilot_db(tmp_path / "no-app-state.db", include_app_state=False)
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(no_app_state))
    assert discover_github_copilot_instance()["status"] == "skipped"

    bad_ver = _create_copilot_db(tmp_path / "bad-ver.db", app_state_row={"state": {}, "version": 2})
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(bad_ver))
    assert discover_github_copilot_instance()["status"] == "skipped"

    bad_app_json = _create_copilot_db(tmp_path / "bad-app-json.db", raw_app_state_text="{broken")
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(bad_app_json))
    assert discover_github_copilot_instance()["status"] == "skipped"

    bad_us_json = _create_copilot_db(
        tmp_path / "bad-us-json.db",
        raw_user_setting=("appearance.theme.name", "{broken"),
    )
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(bad_us_json))
    assert discover_github_copilot_instance()["status"] == "skipped"

    # Precedence: explicit > ONE_TONE_GITHUB_COPILOT_DATA_DB > COPILOT_HOME > USERPROFILE/.copilot
    home_db = _create_copilot_db(tmp_path / "home" / ".copilot" / "data.db", user_settings_rows=_default_user_settings())
    ch_db = _create_copilot_db(tmp_path / "copilot_home" / "data.db", user_settings_rows=_default_user_settings())
    env_db = _create_copilot_db(tmp_path / "env.db", user_settings_rows=_default_user_settings())
    exp_db = _create_copilot_db(tmp_path / "explicit.db", user_settings_rows=_default_user_settings())

    monkeypatch.setenv("COPILOT_HOME", str(ch_db.parent))
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(env_db))
    assert discover_github_copilot_instance(userprofile=tmp_path / "home", explicit_data_db=exp_db)["data_db_path"] == str(exp_db.resolve())
    assert discover_github_copilot_instance(userprofile=tmp_path / "home")["data_db_path"] == str(env_db.resolve())
    monkeypatch.delenv("ONE_TONE_GITHUB_COPILOT_DATA_DB")
    assert discover_github_copilot_instance(userprofile=tmp_path / "home")["data_db_path"] == str(ch_db.resolve())
    monkeypatch.delenv("COPILOT_HOME")
    assert discover_github_copilot_instance(userprofile=tmp_path / "home")["data_db_path"] == str(home_db.resolve())


def test_detect_snapshot_apply_verify_rollback_round_trip(tmp_path):
    db_path = _create_copilot_db(
        tmp_path / "data.db",
        user_settings_rows=_default_user_settings(),
        app_state_row=_default_app_state(),
        first_paint_row={"mode": "dark", "tone": "dark", "color": [13, 17, 23, 255]},
    )
    adapter = GitHubCopilotAdapter(
        data_db_path=db_path,
        app_mode="light",
        process_probe=lambda: ("stopped", "test"),
    )
    detected = adapter.detect()
    assert detected.status == "ok"
    assert detected.metadata["preset_approximated"] is True
    assert detected.metadata["rendering_verification"] == "untested"

    plan = create_plan(
        "#008000",
        ["github-copilot"],
        typography={"mono_font": "Maple Mono NF CN"},
        target_instances={"github-copilot": adapter.target_instance()},
    )
    matched_name = plan.target_instances["github-copilot"]["preset_name"]
    assert matched_name == match_github_copilot_preset("#008000")[0].name

    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.PARTIAL
    apply_op = next(op for op in record.results["github-copilot"] if op["operation"] == "apply")
    verify_op = next(op for op in record.results["github-copilot"] if op["operation"] == "verify")
    assert apply_op["status"] == "partial"
    assert verify_op["status"] == "partial"
    assert verify_op["verified"] is True
    assert verify_op["metadata"]["matched_preset"] == matched_name

    us_after, as_after, fp_after, sessions_after = _read_db_rows(db_path)
    assert us_after["appearance.theme.name"] == matched_name
    assert us_after["appearance.theme.mode"] == "system"
    assert us_after["appearance.terminal.mode"] == "system"
    assert us_after["terminal.fontFamily"] == "Maple Mono NF CN"
    # Preserved preferences & unrelated sessions table
    assert us_after["appearance.theme.highContrast"] is True
    assert us_after["appearance.theme.colorMode"] == "high-contrast"
    assert us_after["appearance.theme.colorVisionProfile"] == "deuteranopia"
    assert us_after["sessions.permissionMode"] == "ask"
    assert as_after["version"] == 1
    assert as_after["state"]["uiFontScale"] == 110
    assert as_after["state"]["codeFontScale"] == 115
    assert as_after["state"]["recentThemes"] == ["Nord Midnight"]
    assert fp_after == {"mode": "system", "tone": "light", "color": [*parse_hex_color(plan.target_instances["github-copilot"]["light_bg"]), 255]}
    assert sessions_after == [("sess-1", "Initial Session")]

    # Mode-switching invariance: Verify still passes when Windows app mode flips to dark
    dark_verifier = GitHubCopilotAdapter(
        target_instance=plan.target_instances["github-copilot"],
        app_mode="dark",
        process_probe=lambda: ("running", "verify must stay read-only"),
    )
    verified_dark = dark_verifier.verify(plan)
    assert verified_dark.status == "partial"
    assert verified_dark.verified is True

    # Simulate post-Apply user edits to preserved prefs and unrelated sessions table
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        as_after["state"]["uiFontScale"] = 125
        conn.execute("UPDATE app_state SET value = ? WHERE key = ?", (json.dumps(as_after), THEME_APP_STATE_KEY))
        conn.execute(
            "UPDATE user_settings SET value = ? WHERE kind = ? AND name = ?",
            (json.dumps(False), USER_SETTINGS_KIND, "appearance.theme.highContrast"),
        )
        conn.execute(
            "UPDATE user_settings SET value = ? WHERE kind = ? AND name = ?",
            (json.dumps("auto"), USER_SETTINGS_KIND, "sessions.permissionMode"),
        )
        conn.execute("INSERT INTO sessions (id, title) VALUES ('sess-2', 'Post-Apply Session')")
        conn.commit()

    rb_record = store.rollback(record.id, {"github-copilot": GitHubCopilotAdapter(data_db_path=db_path, process_probe=lambda: ("stopped", "test"))})
    assert rb_record.status == TransactionStatus.ROLLED_BACK

    us_rb, as_rb, fp_rb, sessions_rb = _read_db_rows(db_path)
    assert us_rb["appearance.theme.name"] == "GitHub"
    assert us_rb["appearance.theme.mode"] == "dark"
    assert us_rb["appearance.terminal.mode"] == "dark"
    assert "terminal.fontFamily" not in us_rb
    # Post-Apply edits and business rows preserved!
    assert us_rb["appearance.theme.highContrast"] is False
    assert us_rb["sessions.permissionMode"] == "auto"
    assert as_rb["state"]["uiFontScale"] == 125
    assert fp_rb == {"mode": "dark", "tone": "dark", "color": [13, 17, 23, 255]}
    assert sessions_rb == [("sess-1", "Initial Session"), ("sess-2", "Post-Apply Session")]


def test_missing_rows_inserted_on_apply_and_deleted_on_rollback(tmp_path):
    db_path = _create_copilot_db(
        tmp_path / "fresh.db",
        user_settings_rows=None,
        app_state_row=None,
        first_paint_row=None,
        with_updated_at=False,
    )
    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=lambda: ("stopped", "test"))
    plan = create_plan(
        "#0EA5E9",
        ["github-copilot"],
        typography={"mono_font": "Cascadia Mono", "copilot_ui_scale": 115, "copilot_code_scale": 105},
        target_instances={"github-copilot": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")

    record = apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.PARTIAL
    us_after, as_after, fp_after, _ = _read_db_rows(db_path)
    assert us_after["appearance.theme.name"] == plan.target_instances["github-copilot"]["preset_name"]
    assert us_after["appearance.theme.mode"] == "system"
    assert us_after["appearance.terminal.mode"] == "system"
    assert us_after["terminal.fontFamily"] == "Cascadia Mono"
    assert as_after["version"] == 1
    assert as_after["state"]["uiFontScale"] == 115
    assert as_after["state"]["codeFontScale"] == 105
    assert fp_after == {"mode": "system", "tone": "dark", "color": [*parse_hex_color(plan.target_instances["github-copilot"]["dark_bg"]), 255]}

    rb = store.rollback(record.id, {"github-copilot": adapter})
    assert rb.status == TransactionStatus.ROLLED_BACK
    us_rb, as_rb, fp_rb, sessions_rb = _read_db_rows(db_path)
    assert us_rb == {}
    assert as_rb is None
    assert fp_rb is None
    assert sessions_rb == [("sess-1", "Initial Session")]


def test_verify_detects_drift_and_post_plan_corruption(tmp_path):
    db_path = _create_copilot_db(
        tmp_path / "data.db",
        user_settings_rows=_default_user_settings(),
        app_state_row=_default_app_state(),
    )
    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=lambda: ("stopped", "test"))
    plan = create_plan("#008000", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
    store = TransactionStore(tmp_path / "transactions")
    apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)

    # Drift appearance.theme.name
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute(
            "UPDATE user_settings SET value = ? WHERE kind = ? AND name = ?",
            (json.dumps("GitHub"), USER_SETTINGS_KIND, "appearance.theme.name"),
        )
        conn.commit()
    drifted = GitHubCopilotAdapter(target_instance=plan.target_instances["github-copilot"]).verify(plan)
    assert drifted.status == "failed"
    assert drifted.verified is False
    assert "appearance.theme.name" in drifted.message

    # Corrupt JSON after Plan lock -> Verify must report failed, not skipped
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute(
            "UPDATE user_settings SET value = '{bad-json' WHERE kind = ? AND name = ?",
            (USER_SETTINGS_KIND, "appearance.theme.name"),
        )
        conn.commit()
    corrupted = GitHubCopilotAdapter(target_instance=plan.target_instances["github-copilot"]).verify(plan)
    assert corrupted.status == "failed"
    assert corrupted.verified is False


def test_managed_process_shutdown_and_fail_closed_guards(tmp_path):
    db_path = _create_copilot_db(
        tmp_path / "data.db",
        user_settings_rows=_default_user_settings(),
        app_state_row=_default_app_state(),
    )
    state = {"running": True}

    def probe():
        return ("running", "github.exe running") if state["running"] else ("stopped", "closed")

    def closer():
        state["running"] = False
        return True, "closed gracefully"

    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=probe, process_closer=closer)
    plan = create_plan("#008000", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.PARTIAL

    # Unknown process state blocks Snapshot/Apply as skipped (no auto_rollback) and blocks Rollback as failed
    unknown_adapter = GitHubCopilotAdapter(
        target_instance=plan.target_instances["github-copilot"],
        process_probe=lambda: ("unknown", "snapshot failed"),
    )
    blocked_apply = apply_plan(plan, {"github-copilot": unknown_adapter}, TransactionStore(tmp_path / "tx2"), confirm=True)
    snapshot_op = next(op for op in blocked_apply.results["github-copilot"] if op["operation"] == "snapshot")
    assert snapshot_op["status"] == "skipped"
    assert snapshot_op["changed"] is False
    assert all(op["operation"] != "auto_rollback" for op in blocked_apply.results["github-copilot"])

    # Also verify Apply itself blocks when process turns unknown after Snapshot
    phase = {"after_snapshot": False}

    def post_snap_probe():
        return ("unknown", "post-snapshot enum error") if phase["after_snapshot"] else ("stopped", "ok")

    racy_adapter = GitHubCopilotAdapter(
        target_instance=plan.target_instances["github-copilot"],
        process_probe=post_snap_probe,
    )
    tx3_backup = tmp_path / "tx3_backup"
    assert racy_adapter.snapshot(tx3_backup).status == "ok"
    phase["after_snapshot"] = True
    racy_apply = racy_adapter.apply_with_backup(plan, tx3_backup)
    assert racy_apply.status == "skipped"
    assert racy_apply.changed is False

    blocked_rb = store.rollback(record.id, {"github-copilot": unknown_adapter})
    assert blocked_rb.status == TransactionStatus.FAILED


def test_concurrent_snapshot_change_aborts_before_write(tmp_path):
    db_path = _create_copilot_db(
        tmp_path / "data.db",
        user_settings_rows=_default_user_settings(),
        app_state_row=_default_app_state(),
    )
    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=lambda: ("stopped", "test"))
    plan = create_plan("#008000", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
    backup_dir = tmp_path / "backup"
    assert adapter.snapshot(backup_dir).status == "ok"

    # Modify row concurrently between Snapshot and Apply
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute(
            "UPDATE user_settings SET value = ?, revision = revision + 1 WHERE kind = ? AND name = ?",
            (json.dumps("Tokyo Night"), USER_SETTINGS_KIND, "appearance.theme.name"),
        )
        conn.commit()

    aborted = adapter.apply_with_backup(plan, backup_dir)
    assert aborted.status == "failed"
    assert aborted.changed is False
    assert aborted.metadata["aborted_before_write"] is True
    us_now, _, _, _ = _read_db_rows(db_path)
    assert us_now["appearance.theme.name"] == "Tokyo Night"


def test_rollback_rejects_mismatched_adapter_path_or_symlink(tmp_path):
    db_path = _create_copilot_db(
        tmp_path / "data.db",
        user_settings_rows=_default_user_settings(),
        app_state_row=_default_app_state(),
    )
    other_db = _create_copilot_db(
        tmp_path / "other.db",
        user_settings_rows=_default_user_settings(),
        app_state_row=_default_app_state(),
    )
    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=lambda: ("stopped", "test"))
    plan = create_plan("#008000", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)

    wrong_adapter = GitHubCopilotAdapter(data_db_path=other_db, process_probe=lambda: ("stopped", "test"))
    rb_wrong = store.rollback(record.id, {"github-copilot": wrong_adapter})
    assert rb_wrong.status == TransactionStatus.FAILED

    if sys.platform == "win32":
        link_path = tmp_path / "symlink.db"
        try:
            link_path.symlink_to(db_path)
        except OSError:
            pytest.skip("symlink creation requires elevated privilege on this Windows host")
        assert discover_github_copilot_instance(explicit_data_db=link_path)["status"] == "skipped"


def test_copilot_rollback_blocks_migrated_app_state_schema_before_process_shutdown(tmp_path, monkeypatch):
    db_path = _create_copilot_db(
        tmp_path / "data.db",
        user_settings_rows=_default_user_settings(),
        app_state_row=_default_app_state(),
    )
    adapter = GitHubCopilotAdapter(data_db_path=db_path, process_probe=lambda: ("stopped", "test"))
    assert adapter.snapshot(tmp_path / "backup").status == "ok"
    snapshot = json.loads((tmp_path / "backup" / "github-copilot-state.json").read_text(encoding="utf-8"))
    assert snapshot["schema"] == GITHUB_COPILOT_SCHEMA_V1
    assert snapshot["schema_version"] == 1

    migrated = _default_app_state()
    migrated["version"] = 2
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        conn.execute("UPDATE app_state SET value = ? WHERE key = ?", (json.dumps(migrated), THEME_APP_STATE_KEY))
        conn.commit()

    monkeypatch.setattr(adapter, "_ensure_process_stopped", lambda: pytest.fail("Rollback should stop before closing the app"))
    assert adapter.rollback(tmp_path / "backup").status == "failed"
    assert _read_db_rows(db_path)[1] == migrated


def test_github_copilot_legacy_v7_snapshot_rolls_back_cleanly(tmp_path):
    # Legacy v1.6.0 database has ONLY app_state (no user_settings table)
    db_path = tmp_path / "legacy-data.db"
    original_theme_obj = {
        "version": 7,
        "state": {
            "themeName": "Default Dark+",
            "mode": "dark",
            "terminalMode": "dark",
            "reducedMotion": False,
        },
    }
    applied_theme_obj = {
        "version": 7,
        "state": {
            "themeName": "Gruvbox Material",
            "mode": "system",
            "terminalMode": "system",
            "reducedMotion": True,  # user edited post-apply; must be preserved
        },
    }
    original_fp_raw = json.dumps({"mode": "dark", "tone": "dark", "color": [30, 30, 30, 255]})
    applied_fp_raw = json.dumps({"mode": "system", "tone": "dark", "color": [40, 40, 40, 255]})

    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute("CREATE TABLE app_state (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT)")
        conn.execute(
            "INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?)",
            ("theme-settings-v2", json.dumps(applied_theme_obj), "2026-12-05T00:00:00Z"),
        )
        conn.execute(
            "INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?)",
            (FIRST_PAINT_KEY, applied_fp_raw, "2026-12-05T00:00:00Z"),
        )
        conn.commit()

    backup_dir = tmp_path / "legacy-backup"
    backup_dir.mkdir()
    legacy_snapshot = {
        "schema": "github-copilot-app-state-v7",
        "schema_version": 7,
        "data_db_path": str(db_path.resolve()),
        "theme_settings": {
            "present": True,
            "raw_value": json.dumps(original_theme_obj),
            "updated_at": "2026-12-01T00:00:00Z",
            "managed_fields": {
                "themeName": {"present": True, "value": "Default Dark+"},
                "mode": {"present": True, "value": "dark"},
                "terminalMode": {"present": True, "value": "dark"},
            },
        },
        "first_paint": {
            "present": True,
            "raw_value": original_fp_raw,
            "updated_at": "2026-12-01T00:00:00Z",
        },
    }
    (backup_dir / "github-copilot-state.json").write_text(json.dumps(legacy_snapshot), encoding="utf-8")

    adapter = GitHubCopilotAdapter(data_db_path=db_path.resolve(), process_probe=lambda: ("stopped", "test"))
    result = adapter.rollback(backup_dir)
    assert result.status == "ok"
    assert result.verified is True

    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        restored_theme = json.loads(
            conn.execute("SELECT value FROM app_state WHERE key = 'theme-settings-v2'").fetchone()[0]
        )
        restored_fp = conn.execute("SELECT value FROM app_state WHERE key = ?", (FIRST_PAINT_KEY,)).fetchone()[0]
    assert restored_theme["state"]["themeName"] == "Default Dark+"
    assert restored_theme["state"]["mode"] == "dark"
    assert restored_theme["state"]["terminalMode"] == "dark"
    assert restored_theme["state"]["reducedMotion"] is True  # post-apply edit preserved
    assert restored_fp == original_fp_raw

    # Also verify legacy snapshot where theme-settings-v2 and first_paint were originally absent
    absent_backup = tmp_path / "legacy-absent-backup"
    absent_backup.mkdir()
    absent_snapshot = {
        "schema": "github-copilot-app-state-v7",
        "schema_version": 7,
        "data_db_path": str(db_path.resolve()),
        "theme_settings": {
            "present": False,
            "raw_value": None,
            "updated_at": None,
            "managed_fields": {
                "themeName": {"present": False},
                "mode": {"present": False},
                "terminalMode": {"present": False},
            },
        },
        "first_paint": {"present": False, "raw_value": None, "updated_at": None},
    }
    (absent_backup / "github-copilot-state.json").write_text(json.dumps(absent_snapshot), encoding="utf-8")
    absent_res = adapter.rollback(absent_backup)
    assert absent_res.status == "ok"
    assert absent_res.verified is True
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        assert conn.execute("SELECT key FROM app_state").fetchall() == []


def test_copilot_first_scale_rollback_keeps_later_app_state(tmp_path):
    db = _create_copilot_db(tmp_path / "data.db")
    adapter = GitHubCopilotAdapter(data_db_path=db, process_probe=lambda: ("stopped", "test"))
    store = TransactionStore(tmp_path / "tx")
    adapters = {adapter.target: adapter}
    plan = create_plan(None, adapters, typography={"copilot_ui_scale": 125},
                       target_instances={adapter.target: adapter.target_instance()})
    record = apply_plan(plan, adapters, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    report = adapter.verify(plan).metadata
    assert report["preset_approximated"] is False
    assert report["field_capabilities"]["user_settings.appearance.theme.name"] == "not-applicable"
    assert report["field_capabilities"]["app_state.theme-app-state-v1.state.codeFontScale"] == "not-applicable"
    state = _read_db_rows(db)[1]
    assert state["state"] == {"uiFontScale": 125}
    state["state"].update(codeFontScale=135, recentThemes=["Nord"])
    with contextlib.closing(sqlite3.connect(db)) as conn:
        conn.execute("UPDATE app_state SET value=? WHERE key=?", (json.dumps(state), THEME_APP_STATE_KEY))
        conn.commit()
    assert store.rollback(record.id, adapters).status == TransactionStatus.ROLLED_BACK
    assert _read_db_rows(db)[1]["state"] == {"codeFontScale": 135, "recentThemes": ["Nord"]}


def test_verify_checks_first_paint_color_for_the_recorded_tone(tmp_path):
    db = _create_copilot_db(tmp_path / "data.db")
    adapter = GitHubCopilotAdapter(data_db_path=db, app_mode="light", process_probe=lambda: ("stopped", "test"))
    plan = create_plan("#008000", [adapter.target], target_instances={adapter.target: adapter.target_instance()})
    apply_plan(plan, {adapter.target: adapter}, TransactionStore(tmp_path / "tx"), confirm=True)
    fp = _read_db_rows(db)[2]
    assert fp["tone"] == "light"
    fp["tone"] = "dark"
    with contextlib.closing(sqlite3.connect(db)) as conn:
        conn.execute("UPDATE app_state SET value=? WHERE key=?", (json.dumps(fp), FIRST_PAINT_KEY))
        conn.commit()
    assert not adapter.verify(plan).verified
