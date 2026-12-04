import contextlib
import json
import sqlite3
import sys
from pathlib import Path

import pytest

from one_tone.adapters.github_copilot import (
    FIRST_PAINT_KEY,
    GITHUB_COPILOT_PRESETS,
    GITHUB_COPILOT_PRESETS_BY_NAME,
    GITHUB_COPILOT_SCHEMA_V1,
    THEME_SETTINGS_KEY,
    GitHubCopilotAdapter,
    discover_github_copilot_instance,
    match_github_copilot_preset,
)
from one_tone.palette import parse_hex_color
from one_tone.plan import create_plan
from one_tone.transaction import TransactionStatus, TransactionStore, apply_plan


def _create_copilot_db(
    db_path: Path,
    *,
    theme_row: dict | None = None,
    first_paint_row: dict | None = None,
    raw_theme_text: str | None = None,
    include_app_state: bool = True,
    with_updated_at: bool = True,
) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        if include_app_state:
            if with_updated_at:
                conn.execute(
                    "CREATE TABLE app_state (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL)"
                )
            else:
                conn.execute("CREATE TABLE app_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("CREATE TABLE sessions (id TEXT PRIMARY KEY, title TEXT NOT NULL)")
        conn.execute("INSERT INTO sessions (id, title) VALUES ('sess-1', 'Initial Session')")
        if include_app_state and (raw_theme_text is not None or theme_row is not None):
            payload = raw_theme_text if raw_theme_text is not None else json.dumps(theme_row)
            if with_updated_at:
                conn.execute(
                    "INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?)",
                    (THEME_SETTINGS_KEY, payload, "2026-11-29T09:00:00.000Z"),
                )
            else:
                conn.execute("INSERT INTO app_state (key, value) VALUES (?, ?)", (THEME_SETTINGS_KEY, payload))
        if include_app_state and first_paint_row is not None:
            payload = json.dumps(first_paint_row)
            if with_updated_at:
                conn.execute(
                    "INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?)",
                    (FIRST_PAINT_KEY, payload, "2026-11-29T09:00:00.000Z"),
                )
            else:
                conn.execute("INSERT INTO app_state (key, value) VALUES (?, ?)", (FIRST_PAINT_KEY, payload))
        conn.commit()
    return db_path


def _default_theme_row(**overrides) -> dict:
    state = {
        "themeName": "GitHub",
        "mode": "dark",
        "colorMode": "high-contrast",
        "highContrast": True,
        "colorVisionProfile": "deuteranopia",
        "recentThemes": ["Nord Midnight"],
        "codeFontScale": 115,
        "uiFontScale": 110,
        "showPointerOnHover": True,
        "terminalMode": "dark",
    }
    state.update(overrides)
    return {"state": state, "version": 7}


def _read_db_rows(db_path: Path) -> tuple[dict | None, dict | None, list[tuple[str, str]]]:
    with contextlib.closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as conn:
        t_row = conn.execute("SELECT value FROM app_state WHERE key = ?", (THEME_SETTINGS_KEY,)).fetchone()
        fp_row = conn.execute("SELECT value FROM app_state WHERE key = ?", (FIRST_PAINT_KEY,)).fetchone()
        sessions = conn.execute("SELECT id, title FROM sessions ORDER BY id").fetchall()
    return (
        json.loads(t_row[0]) if t_row else None,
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
    assert best.name == "Monochrome Stone"
    distances = preset_distances(palettes, best)
    assert set(distances) == {"light_surface", "dark_surface", "light_accent", "dark_accent"}
    assert score == sum(distances.values()) / 4
    old_orange = GITHUB_COPILOT_PRESETS_BY_NAME["IC Orange PPL"]
    assert score < sum(preset_distances(palettes, old_orange).values()) / 4


def test_distant_copilot_preset_does_not_snapshot_or_close_app_without_opt_in(tmp_path):
    from one_tone.plan import load_plan, save_plan

    db = _create_copilot_db(tmp_path / "data.db", theme_row=_default_theme_row())
    before = db.read_bytes()
    probe_calls = []
    adapter = GitHubCopilotAdapter(
        data_db_path=db, process_probe=lambda: (probe_calls.append("probe") or ("stopped", "test")),
    )
    instance = {"github-copilot": adapter.target_instance()}
    plan = create_plan("#FFFF00", ["github-copilot"], target_instances=instance)
    details = plan.target_instances["github-copilot"]
    assert details["preset_outside_tolerance"] is True
    assert details["allow_distant_preset"] is False
    store = TransactionStore(tmp_path / "transactions")
    result = apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)
    assert [op["operation"] for op in result.results["github-copilot"]] == ["detect"]
    assert result.results["github-copilot"][0]["status"] == "skipped"
    assert probe_calls == []
    assert db.read_bytes() == before

    opted_in = create_plan("#FFFF00", ["github-copilot"], target_instances=instance, allow_distant_copilot_preset=True)
    path = save_plan(opted_in, tmp_path)
    loaded = load_plan(path.stem, tmp_path)
    assert loaded.target_instances["github-copilot"]["allow_distant_preset"] is True
    assert loaded.target_instances["github-copilot"]["preset_name"] == details["preset_name"]
    result = apply_plan(loaded, {"github-copilot": adapter}, store, confirm=True)
    assert result.status == TransactionStatus.PARTIAL
    assert probe_calls
    assert _read_db_rows(db)[0]["state"]["themeName"] == details["preset_name"]


def test_discovery_precedence_and_fail_closed_validation(tmp_path, monkeypatch):
    missing = tmp_path / "missing.db"
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(missing))
    assert discover_github_copilot_instance(userprofile=tmp_path)["status"] == "skipped"

    no_table = _create_copilot_db(tmp_path / "no-table.db", include_app_state=False)
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(no_table))
    assert discover_github_copilot_instance()["status"] == "skipped"

    bad_ver = _create_copilot_db(tmp_path / "bad-ver.db", theme_row={"state": {}, "version": 6})
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(bad_ver))
    assert discover_github_copilot_instance()["status"] == "skipped"

    bad_json = _create_copilot_db(tmp_path / "bad-json.db", raw_theme_text="{broken")
    monkeypatch.setenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", str(bad_json))
    assert discover_github_copilot_instance()["status"] == "skipped"

    # Precedence: explicit > ONE_TONE_GITHUB_COPILOT_DATA_DB > COPILOT_HOME > USERPROFILE/.copilot
    home_db = _create_copilot_db(tmp_path / "home" / ".copilot" / "data.db", theme_row=_default_theme_row())
    ch_db = _create_copilot_db(tmp_path / "copilot_home" / "data.db", theme_row=_default_theme_row())
    env_db = _create_copilot_db(tmp_path / "env.db", theme_row=_default_theme_row())
    exp_db = _create_copilot_db(tmp_path / "explicit.db", theme_row=_default_theme_row())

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
        theme_row=_default_theme_row(imageTheme={"source": "fixture-wallpaper"}),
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

    plan = create_plan("#22C55E", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
    matched_name = plan.target_instances["github-copilot"]["preset_name"]
    assert matched_name == match_github_copilot_preset("#22C55E")[0].name

    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.PARTIAL
    apply_op = next(op for op in record.results["github-copilot"] if op["operation"] == "apply")
    verify_op = next(op for op in record.results["github-copilot"] if op["operation"] == "verify")
    assert apply_op["status"] == "partial"
    assert verify_op["status"] == "partial"
    assert verify_op["verified"] is True
    assert verify_op["metadata"]["matched_preset"] == matched_name

    theme_after, fp_after, sessions_after = _read_db_rows(db_path)
    assert theme_after["version"] == 7
    assert theme_after["state"]["themeName"] == matched_name
    assert theme_after["state"]["mode"] == "system"
    assert theme_after["state"]["terminalMode"] == "system"
    # Preserved preferences & unrelated sessions table
    assert theme_after["state"]["imageTheme"] == {"source": "fixture-wallpaper"}
    assert theme_after["state"]["highContrast"] is True
    assert theme_after["state"]["colorMode"] == "high-contrast"
    assert theme_after["state"]["colorVisionProfile"] == "deuteranopia"
    assert theme_after["state"]["uiFontScale"] == 110
    assert theme_after["state"]["codeFontScale"] == 115
    assert theme_after["state"]["showPointerOnHover"] is True
    assert theme_after["state"]["recentThemes"] == ["Nord Midnight"]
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
        theme_after["state"]["uiFontScale"] = 125
        theme_after["state"]["highContrast"] = False
        conn.execute("UPDATE app_state SET value = ? WHERE key = ?", (json.dumps(theme_after), THEME_SETTINGS_KEY))
        conn.execute("INSERT INTO sessions (id, title) VALUES ('sess-2', 'Post-Apply Session')")
        conn.commit()

    rb_record = store.rollback(record.id, {"github-copilot": GitHubCopilotAdapter(data_db_path=db_path, process_probe=lambda: ("stopped", "test"))})
    assert rb_record.status == TransactionStatus.ROLLED_BACK

    theme_rb, fp_rb, sessions_rb = _read_db_rows(db_path)
    assert theme_rb["state"]["themeName"] == "GitHub"
    assert theme_rb["state"]["mode"] == "dark"
    assert theme_rb["state"]["terminalMode"] == "dark"
    # Post-Apply edits and business rows preserved!
    assert theme_rb["state"]["uiFontScale"] == 125
    assert theme_rb["state"]["highContrast"] is False
    assert fp_rb == {"mode": "dark", "tone": "dark", "color": [13, 17, 23, 255]}
    assert sessions_rb == [("sess-1", "Initial Session"), ("sess-2", "Post-Apply Session")]


def test_missing_theme_row_is_inserted_on_apply_and_deleted_on_rollback(tmp_path, monkeypatch):
    monkeypatch.setattr("one_tone.adapters.github_copilot._installed_theme_schema", lambda: 7)
    db_path = _create_copilot_db(tmp_path / "fresh.db", theme_row=None, first_paint_row=None, with_updated_at=False)
    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=lambda: ("stopped", "test"))
    plan = create_plan("#0EA5E9", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
    store = TransactionStore(tmp_path / "transactions")

    record = apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.PARTIAL
    theme_after, fp_after, _ = _read_db_rows(db_path)
    assert theme_after["version"] == 7
    assert theme_after["state"]["themeName"] == plan.target_instances["github-copilot"]["preset_name"]
    assert theme_after["state"]["mode"] == "system"
    assert fp_after == {"mode": "system", "tone": "dark", "color": [*parse_hex_color(plan.target_instances["github-copilot"]["dark_bg"]), 255]}

    rb = store.rollback(record.id, {"github-copilot": adapter})
    assert rb.status == TransactionStatus.ROLLED_BACK
    theme_rb, fp_rb, sessions_rb = _read_db_rows(db_path)
    assert theme_rb is None
    assert fp_rb is None
    assert sessions_rb == [("sess-1", "Initial Session")]


def test_verify_detects_drift_and_post_plan_corruption(tmp_path):
    db_path = _create_copilot_db(tmp_path / "data.db", theme_row=_default_theme_row())
    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=lambda: ("stopped", "test"))
    plan = create_plan("#22C55E", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
    store = TransactionStore(tmp_path / "transactions")
    apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)

    # Drift themeName
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        row = json.loads(conn.execute("SELECT value FROM app_state WHERE key = ?", (THEME_SETTINGS_KEY,)).fetchone()[0])
        row["state"]["themeName"] = "GitHub"
        conn.execute("UPDATE app_state SET value = ? WHERE key = ?", (json.dumps(row), THEME_SETTINGS_KEY))
        conn.commit()
    drifted = GitHubCopilotAdapter(target_instance=plan.target_instances["github-copilot"]).verify(plan)
    assert drifted.status == "failed"
    assert drifted.verified is False
    assert "themeName" in drifted.message

    # Corrupt JSON after Plan lock -> Verify must report failed, not skipped
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute("UPDATE app_state SET value = '{bad-json' WHERE key = ?", (THEME_SETTINGS_KEY,))
        conn.commit()
    corrupted = GitHubCopilotAdapter(target_instance=plan.target_instances["github-copilot"]).verify(plan)
    assert corrupted.status == "failed"
    assert corrupted.verified is False


def test_managed_process_shutdown_and_fail_closed_guards(tmp_path):
    db_path = _create_copilot_db(tmp_path / "data.db", theme_row=_default_theme_row())
    state = {"running": True}

    def probe():
        return ("running", "github.exe running") if state["running"] else ("stopped", "closed")

    def closer():
        state["running"] = False
        return True, "closed gracefully"

    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=probe, process_closer=closer)
    plan = create_plan("#22C55E", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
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
    db_path = _create_copilot_db(tmp_path / "data.db", theme_row=_default_theme_row())
    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=lambda: ("stopped", "test"))
    plan = create_plan("#22C55E", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
    backup_dir = tmp_path / "backup"
    assert adapter.snapshot(backup_dir).status == "ok"

    # Modify row concurrently between Snapshot and Apply
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        modified = _default_theme_row(themeName="Tokyo Night")
        conn.execute("UPDATE app_state SET value = ? WHERE key = ?", (json.dumps(modified), THEME_SETTINGS_KEY))
        conn.commit()

    aborted = adapter.apply_with_backup(plan, backup_dir)
    assert aborted.status == "failed"
    assert aborted.changed is False
    assert aborted.metadata["aborted_before_write"] is True
    theme_now, _, _ = _read_db_rows(db_path)
    assert theme_now["state"]["themeName"] == "Tokyo Night"


def test_rollback_rejects_mismatched_adapter_path_or_symlink(tmp_path):
    db_path = _create_copilot_db(tmp_path / "data.db", theme_row=_default_theme_row())
    other_db = _create_copilot_db(tmp_path / "other.db", theme_row=_default_theme_row())
    adapter = GitHubCopilotAdapter(data_db_path=db_path, app_mode="dark", process_probe=lambda: ("stopped", "test"))
    plan = create_plan("#22C55E", ["github-copilot"], target_instances={"github-copilot": adapter.target_instance()})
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


def test_missing_copilot_theme_row_requires_confirmed_schema(tmp_path, monkeypatch):
    db_path = _create_copilot_db(tmp_path / "fresh.db")
    monkeypatch.setattr("one_tone.adapters.github_copilot._installed_theme_schema", lambda: None, raising=False)
    instance = discover_github_copilot_instance(explicit_data_db=db_path)
    assert instance["status"] == "skipped"
    assert "schema version" in instance["reason"]


def test_copilot_rollback_blocks_migrated_schema_before_process_shutdown(tmp_path, monkeypatch):
    db_path = _create_copilot_db(tmp_path / "data.db", theme_row=_default_theme_row())
    adapter = GitHubCopilotAdapter(data_db_path=db_path, process_probe=lambda: ("stopped", "test"))
    assert adapter.snapshot(tmp_path / "backup").status == "ok"
    snapshot = json.loads((tmp_path / "backup" / "github-copilot-state.json").read_text(encoding="utf-8"))
    assert snapshot["schema_version"] == 7

    migrated = _default_theme_row()
    migrated["version"] = 8
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        conn.execute("UPDATE app_state SET value = ? WHERE key = ?", (json.dumps(migrated), THEME_SETTINGS_KEY))
        conn.commit()

    monkeypatch.setattr(adapter, "_ensure_process_stopped", lambda: pytest.fail("Rollback should stop before closing the app"))
    assert adapter.rollback(tmp_path / "backup").status == "failed"
    assert _read_db_rows(db_path)[0] == migrated


def test_historical_v6_snapshot_can_restore_only_a_v6_database(tmp_path):
    original = _default_theme_row()
    original["version"] = 6
    updated = _default_theme_row(themeName="Blue Dolphin")
    updated["version"] = 6
    path = _create_copilot_db(tmp_path / "data.db", theme_row=updated)
    snapshot = tmp_path / "backup"
    snapshot.mkdir()
    (snapshot / "github-copilot-state.json").write_text(
        json.dumps({
            "schema": "github-copilot-app-state-v6",
            "data_db_path": str(path),
            "theme_settings": {
                "present": True,
                "raw_value": json.dumps(original),
                "updated_at": None,
                "managed_fields": {
                    key: {"present": True, "value": original["state"][key]}
                    for key in ("themeName", "mode", "terminalMode")
                },
            },
            "first_paint": {"present": False},
        }),
        encoding="utf-8",
    )
    adapter = GitHubCopilotAdapter(data_db_path=path, process_probe=lambda: ("stopped", "test"))
    assert adapter.detect().status == "skipped"
    assert adapter.rollback(snapshot).verified
    assert _read_db_rows(path)[0] == original

    with contextlib.closing(sqlite3.connect(path)) as conn:
        source = _default_theme_row(themeName="Blue Dolphin")
        conn.execute("UPDATE app_state SET value = ? WHERE key = ?", (json.dumps(source), THEME_SETTINGS_KEY))
        conn.commit()
    assert adapter.rollback(snapshot).status == "failed"
    assert _read_db_rows(path)[0] == source
