from __future__ import annotations

import contextlib
import io
import json
import os
import sqlite3
import subprocess
import tarfile
import tomllib
import zipfile
from pathlib import Path

import pytest

from one_tone.adapters.antigravity import AntigravityAdapter
from one_tone.adapters.chrome import ChromeAdapter
from one_tone.adapters.codex import CodexAdapter
from one_tone.adapters.deepseek_harness import DeepSeekHarnessAdapter
from one_tone.adapters.github_copilot import (
    GitHubCopilotAdapter,
    discover_github_copilot_instance,
)
from one_tone.adapters.matlab import MatlabAdapter
from one_tone.adapters.terminal import TerminalAdapter
from one_tone.adapters.vscode_family import EditorSpec, VSCodeFamilyAdapter
from one_tone.adapters.windows import (
    InMemoryDesktopBackend,
    InMemoryRegistryBackend,
    WindowsAdapter,
    WindowsConfig,
)
from one_tone.cli import main
from one_tone.dsh_theme import DSH_BUNDLE
from one_tone.plan import PlanIntegrityError, compute_plan_hash, create_plan, load_plan, save_plan
from one_tone.transaction import TransactionStatus, TransactionStore, apply_plan
from one_tone.typography import (
    effective_copilot_scales,
    normalize_typography,
    parse_display_scale_args,
    px_to_pt_int,
    px_to_pt_terminal,
    target_has_typography_work,
)


def _stopped_probe() -> tuple[str, str]:
    return ("stopped", "fixture")


# ---------------------------------------------------------------------------
# 1. Core typography normalization, parsing, Plan & CLI decoupled dimensions
# ---------------------------------------------------------------------------


def test_typography_normalization_validation_and_copilot_scale_derivation():
    normalized = normalize_typography({
        "sans_font": "  Microsoft YaHei  ",
        "mono_font": "Cascadia Mono",
        "serif_font": "Georgia",
        "ui_font_size": 16,
        "code_font_size": 14,
        "windows_text_scale": 125,
        "display_scales": {"*": 125},
        "antigravity_font": "google-sans",
        "copilot_ui_scale": 115,
    })
    assert normalized == {
        "sans_font": "Microsoft YaHei",
        "mono_font": "Cascadia Mono",
        "serif_font": "Georgia",
        "ui_font_size": 16,
        "code_font_size": 14,
        "windows_text_scale": 125,
        "display_scales": {"*": 125},
        "antigravity_font": "google-sans",
        "copilot_ui_scale": 115,
    }
    # Explicit copilot_ui_scale wins; code_font_size=14 derives round(14/16*100)=88
    assert effective_copilot_scales(normalized) == (115, 88, True)
    # Derived clamping at 50..200
    assert effective_copilot_scales({"ui_font_size": 8, "code_font_size": 48}) == (50, 200, True)

    assert parse_display_scale_args(["125"]) == {"*": 125}
    assert parse_display_scale_args(["Monitor-1=150", "Monitor-2=125"]) == {"Monitor-1": 150, "Monitor-2": 125}

    with pytest.raises(ValueError, match="between 8 and 72"):
        normalize_typography({"ui_font_size": 7})
    with pytest.raises(ValueError, match="between 100 and 225"):
        normalize_typography({"windows_text_scale": 90})
    with pytest.raises(ValueError, match="antigravity_font"):
        normalize_typography({"antigravity_font": "comic-sans"})
    with pytest.raises(ValueError, match="valid font family"):
        normalize_typography({"sans_font": "Bad\nFont"})
    with pytest.raises(ValueError, match="scale"):
        parse_display_scale_args(["Monitor-1=abc"])

    assert target_has_typography_work("windows", {"sans_font": "Inter"}) is False
    assert target_has_typography_work("windows", {"windows_text_scale": 125}) is True
    assert target_has_typography_work("antigravity", {"sans_font": "Inter"}) is False
    assert target_has_typography_work("antigravity", {"antigravity_font": "system"}) is True
    assert target_has_typography_work("antigravity", {"ui_font_size": 16}) is True
    assert target_has_typography_work("vscode", {"sans_font": "Inter"}) is True
    assert target_has_typography_work("matlab", {"sans_font": "Inter"}) is True
    assert target_has_typography_work("github-copilot", {"mono_font": "Cascadia Mono"}) is True
    assert px_to_pt_terminal(16) == 12
    assert px_to_pt_terminal(14) == 10.5
    assert px_to_pt_terminal(15) == 11
    assert px_to_pt_terminal(18) == 13.5
    assert px_to_pt_int(16) == 12
    assert px_to_pt_int(15) == 11
    assert px_to_pt_int(14) == 10


def test_plan_and_cli_support_typography_only_and_reject_empty_requests(tmp_path, capsys):
    with pytest.raises(ValueError, match="At least one"):
        create_plan(None, ["windows"])

    typo_plan = create_plan(
        None,
        ["windows", "chrome"],
        typography={"sans_font": "Noto Sans SC", "ui_font_size": 16, "windows_text_scale": 125},
        target_instances={"chrome": {"status": "ok", "preferences_path": str((tmp_path / "Preferences").resolve()), "profile": "Default"}},
    )
    assert typo_plan.has_color is False
    assert typo_plan.has_typography is True
    assert typo_plan.seed_color is None
    assert typo_plan.palettes == {}

    saved = save_plan(typo_plan, tmp_path / "plans")
    loaded = load_plan(typo_plan.id, tmp_path / "plans")
    assert loaded.hash == typo_plan.hash
    assert loaded.typography == typo_plan.typography

    # Tampering typography invalidates Plan Hash
    payload = json.loads(saved.read_text(encoding="utf-8"))
    payload["typography"]["ui_font_size"] = 20
    saved.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(PlanIntegrityError, match="Hash mismatch"):
        load_plan(typo_plan.id, tmp_path / "plans")

    # Resigning with valid hash but neither color nor typography is rejected
    payload["typography"] = {}
    payload["hash"] = compute_plan_hash(payload)
    saved.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(PlanIntegrityError, match="seed_color or typography"):
        load_plan(typo_plan.id, tmp_path / "plans")

    # CLI rejects empty preview / sync (no --seed-color and no typography flags)
    assert main(["preview", "--targets", "windows", "--plans-dir", str(tmp_path / "cli-plans"), "--output", "json"]) == 1
    err = json.loads(capsys.readouterr().err)
    assert "seed-color" in err["error"].lower() or "appearance" in err["error"].lower()


# ---------------------------------------------------------------------------
# 2. Windows non-admin TextScaleFactor + per-monitor DPI scaling
# ---------------------------------------------------------------------------


def test_windows_text_scale_and_display_scaling_apply_verify_rollback_and_fail_closed(tmp_path):
    registry = InMemoryRegistryBackend({
        "CurrentBuild": "26200",
        "AppsUseLightTheme": 1,
        "SystemUsesLightTheme": 0,
        "AccentColor": 0xFF112233,
        "TextScaleFactor": 100,
    })
    desktop = InMemoryDesktopBackend(
        wallpaper="C:\\wallpapers\\orig.png",
        displays=[
            {"id": "d-0", "name": "NE160QDM-NYJ", "current_scale": 125, "recommended_scale": 150, "allowed_scales": [100, 125, 150, 175, 200]},
            {"id": "d-1", "name": "DELL-U2723QE", "current_scale": 150, "recommended_scale": 150, "allowed_scales": [100, 125, 150, 175, 200]},
        ],
    )
    adapter = WindowsAdapter(WindowsConfig(tmp_path / "wallpapers"), registry, desktop)

    # Typography/scaling-only Plan must NOT touch AccentColor or wallpaper
    plan = create_plan(
        None,
        ["windows"],
        typography={
            "windows_text_scale": 115,
            "display_scales": {"NE160QDM-NYJ": 150, "DELL-U2723QE": 125},
        },
        target_instances={"windows": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"windows": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    assert registry.get_value("TextScaleFactor") == 115
    assert registry.get_value("AccentColor") == 0xFF112233
    assert desktop.wallpaper == "C:\\wallpapers\\orig.png"
    assert [d["current_scale"] for d in desktop.get_display_scales()] == [150, 125]
    assert adapter.verify(plan).verified is True

    # Simulate post-apply color edit; rollback must preserve color edit and restore scales
    registry.set_value("AccentColor", 0xFF445566)
    rb = store.rollback(record.id, {"windows": adapter})
    assert rb.status == TransactionStatus.ROLLED_BACK
    assert registry.get_value("TextScaleFactor") == 100
    assert [d["current_scale"] for d in desktop.get_display_scales()] == [125, 150]
    assert registry.get_value("AccentColor") == 0xFF445566

    # Monitor-unsupported scale (300% is valid globally but outside monitor's allowed_scales) fails closed before mutating
    bad_plan = create_plan(
        None,
        ["windows"],
        typography={"windows_text_scale": 120, "display_scales": {"*": 300}},
        target_instances={"windows": adapter.target_instance()},
    )
    failed = apply_plan(bad_plan, {"windows": adapter}, store, confirm=True)
    assert failed.status == TransactionStatus.FAILED
    assert registry.get_value("TextScaleFactor") == 100
    assert [d["current_scale"] for d in desktop.get_display_scales()] == [125, 150]


def test_windows_display_scale_rejects_monitor_without_snapshot_and_fails_missing_rollback_scale(tmp_path):
    class HotplugAdapter(WindowsAdapter):
        def snapshot(self, backup_dir):
            # d-1 is present at Preview and Apply, but disconnected during Snapshot.
            external = desktop.displays.pop()
            try:
                return super().snapshot(backup_dir)
            finally:
                desktop.displays.append(external)

    registry = InMemoryRegistryBackend({"CurrentBuild": "26200", "AppsUseLightTheme": 1, "SystemUsesLightTheme": 0})
    desktop = InMemoryDesktopBackend(
        wallpaper="C:\\wallpapers\\orig.png",
        displays=[
            {"id": "d-0", "name": "BuiltIn", "current_scale": 100, "recommended_scale": 100, "allowed_scales": [100, 125, 150]},
            {"id": "d-1", "name": "External", "current_scale": 100, "recommended_scale": 100, "allowed_scales": [100, 125, 150]},
        ],
    )
    adapter = HotplugAdapter(WindowsConfig(tmp_path / "wallpapers"), registry, desktop)
    plan = create_plan(
        None,
        ["windows"],
        typography={"display_scales": {"*": 125}},
        target_instances={"windows": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"windows": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.FAILED
    apply_op = [op for op in record.results["windows"] if op["operation"] == "apply"][0]
    assert apply_op["metadata"]["aborted_before_write"] is True
    assert "missing original scale for: d-1" in apply_op["message"]
    assert all(d["current_scale"] == 100 for d in desktop.displays)

    # Rollback must also fail verification if a managed display lacks a saved scale in windows.json
    manual_backup = tmp_path / "missing-scale-backup"
    manual_backup.mkdir()
    desktop.set_display_scale("d-0", 125)
    desktop.set_display_scale("d-1", 125)
    (manual_backup / "windows.json").write_text(
        json.dumps({"registry": {}, "wallpaper": "", "display_scales": {"d-0": 100}}),
        encoding="utf-8",
    )
    (manual_backup / "windows-managed.json").write_text(
        json.dumps({"color": False, "text_scale": False, "display_scales": ["d-0", "d-1"]}),
        encoding="utf-8",
    )
    rb = adapter.rollback(manual_backup)
    assert rb.status == "failed"
    assert rb.verified is False
    assert desktop.displays[0]["current_scale"] == 100
    assert desktop.displays[1]["current_scale"] == 125


# ---------------------------------------------------------------------------
# 3. Chrome typography (Zyyy + Hans) + local-only sync policy + account_values
# ---------------------------------------------------------------------------


def test_chrome_typography_writes_zyyy_and_hans_without_touching_sync_and_rolls_back(tmp_path):
    pref_path = tmp_path / "Default" / "Preferences"
    pref_path.parent.mkdir(parents=True)
    initial_sync = {"keep_everything_synced": True, "preferences": True, "themes": True}
    pref_path.write_text(
        json.dumps({
            "browser": {"theme": {"user_color2": -8635667}},
            "sync": initial_sync,
            "account_values": {"webkit": {"webprefs": {"default_font_size": 18}}},
        }),
        encoding="utf-8",
    )
    adapter = ChromeAdapter(preferences_path=pref_path, process_probe=_stopped_probe)
    plan = create_plan(
        None,
        ["chrome"],
        typography={
            "sans_font": "Microsoft YaHei",
            "serif_font": "SimSun",
            "mono_font": "Cascadia Mono",
            "ui_font_size": 16,
            "code_font_size": 14,
        },
        target_instances={"chrome": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"chrome": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED

    written = json.loads(pref_path.read_text(encoding="utf-8"))
    assert written["browser"]["theme"]["user_color2"] == -8635667  # color untouched
    assert written["sync"] == initial_sync  # cloud sync untouched
    webprefs = written["webkit"]["webprefs"]
    assert webprefs["default_font_size"] == 16
    assert webprefs["default_fixed_font_size"] == 14
    assert webprefs["fonts"]["standard"] == {"Zyyy": "Microsoft YaHei", "Hans": "Microsoft YaHei"}
    assert webprefs["fonts"]["sansserif"] == {"Zyyy": "Microsoft YaHei", "Hans": "Microsoft YaHei"}
    assert webprefs["fonts"]["serif"] == {"Zyyy": "SimSun", "Hans": "SimSun"}
    assert webprefs["fonts"]["fixed"] == {"Zyyy": "Cascadia Mono", "Hans": "Cascadia Mono"}

    verified = adapter.verify(plan)
    assert verified.verified is True
    assert verified.metadata["sync_caveat"] is True
    assert verified.metadata["field_capabilities"]["browser.theme.user_color2"] == "not-applicable"

    # Rollback removes newly created webkit containers and keeps post-apply color edits
    written["browser"]["theme"]["user_color2"] = -123456
    pref_path.write_text(json.dumps(written), encoding="utf-8")
    rb = store.rollback(record.id, {"chrome": adapter})
    assert rb.status == TransactionStatus.ROLLED_BACK
    restored = json.loads(pref_path.read_text(encoding="utf-8"))
    assert "webkit" not in restored
    assert restored["sync"] == initial_sync
    assert restored["browser"]["theme"]["user_color2"] == -123456


# ---------------------------------------------------------------------------
# 4. Windows Terminal typography + MSIX WindowsApps\wt.EXE version fallback
# ---------------------------------------------------------------------------


def test_terminal_typography_and_msix_appx_version_fallback(tmp_path):
    settings_path = tmp_path / "settings.json"
    settings_path.write_text(
        '// keep comment\n{\n  "profiles": {\n    "defaults": {"colorScheme": "One Half Dark"},\n    "list": [{"name": "pwsh", "font": {"face": "Custom Per Profile"}}]\n  }\n}\n',
        encoding="utf-8",
    )
    terminal_instance = {
        "status": "ok",
        "settings_path": str(settings_path),
        "native_correction": {"status": "supported", "version": "1.25.3131.0"},
        "windows_build": 26200,
    }
    adapter = TerminalAdapter(
        settings_path=settings_path,
        target_instance=terminal_instance,
        discover_shell=False,
    )
    plan = create_plan(
        None,
        ["terminal"],
        typography={"mono_font": "Cascadia Mono", "code_font_size": 14},
        target_instances={"terminal": terminal_instance},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"terminal": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    raw_text = settings_path.read_text(encoding="utf-8")
    assert "// keep comment" in raw_text
    assert '"face": "Cascadia Mono"' in raw_text
    assert '"size": 10.5' in raw_text
    assert '"Custom Per Profile"' in raw_text
    assert '"One Half Dark"' in raw_text
    assert adapter.verify(plan).verified is True

    rb = store.rollback(record.id, {"terminal": adapter})
    assert rb.status == TransactionStatus.ROLLED_BACK
    restored_text = settings_path.read_text(encoding="utf-8")
    assert "Cascadia Mono" not in restored_text
    assert '"Custom Per Profile"' in restored_text

    # Host bug fix #1: WindowsApps\wt.EXE returns empty FileVersion -> Get-AppxPackage fallback
    alias_wt = tmp_path / "Microsoft" / "WindowsApps" / "wt.EXE"
    alias_wt.parent.mkdir(parents=True)
    alias_wt.write_bytes(b"")
    commands_seen: list[str] = []

    def fake_runner(cmd, **kwargs):
        script = cmd[-1]
        commands_seen.append(script)
        if "Get-AppxPackage" in script:
            return subprocess.CompletedProcess(cmd, 0, "1.25.3131.0\n", "")
        return subprocess.CompletedProcess(cmd, 0, "\n", "")

    msix_adapter = TerminalAdapter(
        settings_path=settings_path,
        terminal_executable=alias_wt,
        command_runner=fake_runner,
        discover_shell=False,
    )
    inst = msix_adapter.target_instance()
    assert inst["native_correction"]["status"] == "supported"
    assert inst["native_correction"]["version"] == "1.25.3131.0"
    assert any("Get-AppxPackage" in cmd for cmd in commands_seen)


# ---------------------------------------------------------------------------
# 5. VS Code family (vscode / trae / antigravity-ide) typography-only & mirror
# ---------------------------------------------------------------------------


def test_vscode_family_typography_only_skips_vsix_syncs_mirror_and_rolls_back(tmp_path):
    exe = tmp_path / "code.cmd"
    exe.write_text("@echo off", encoding="utf-8")
    primary_settings = tmp_path / "primary" / "settings.json"
    primary_ext = tmp_path / "primary" / "extensions"
    mirror_settings = tmp_path / "mirror" / "settings.json"
    mirror_ext = tmp_path / "mirror" / "extensions"
    primary_settings.parent.mkdir(parents=True)
    mirror_settings.parent.mkdir(parents=True)
    primary_settings.write_text('{"workbench.colorTheme": "Keep My Theme"}\n', encoding="utf-8")
    mirror_settings.write_text('{"workbench.colorTheme": "Keep My Theme"}\n', encoding="utf-8")
    primary_ext.mkdir()
    mirror_ext.mkdir()

    spec = EditorSpec(
        "vscode", exe, primary_settings, primary_ext,
        color_baseline="1.140.0",
        mirror_targets=((mirror_settings, mirror_ext),),
    )
    adapter = VSCodeFamilyAdapter(spec)
    plan = create_plan(
        None,
        ["vscode"],
        typography={"sans_font": "LXGW WenKai Screen", "mono_font": "JetBrains Mono", "code_font_size": 15, "ui_font_size": 14},
        target_instances={"vscode": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"vscode": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    assert not list(primary_ext.iterdir())  # typography-only must NOT install VSIX
    assert not list(mirror_ext.iterdir())

    for settings_file in (primary_settings, mirror_settings):
        data = json.loads(settings_file.read_text(encoding="utf-8"))
        assert data["workbench.colorTheme"] == "Keep My Theme"
        assert data["editor.fontFamily"] == "JetBrains Mono"
        assert data["terminal.integrated.fontFamily"] == "JetBrains Mono"
        assert data["debug.console.fontFamily"] == "JetBrains Mono"
        assert data["chat.editor.fontFamily"] == "JetBrains Mono"
        assert data["notebook.output.fontFamily"] == "JetBrains Mono"
        assert data["editor.inlayHints.fontFamily"] == "JetBrains Mono"
        assert data["editor.inlineSuggest.fontFamily"] == "JetBrains Mono"
        assert data["markdown.preview.fontFamily"] == "LXGW WenKai Screen"
        assert data["scm.inputFontFamily"] == "LXGW WenKai Screen"
        assert data["chat.fontFamily"] == "LXGW WenKai Screen"
        assert data["notebook.markup.fontFamily"] == "LXGW WenKai Screen"
        assert data["editor.fontSize"] == 15
        assert data["terminal.integrated.fontSize"] == 15
        assert data["debug.console.fontSize"] == 15
        assert data["chat.editor.fontSize"] == 15
        assert data["notebook.output.fontSize"] == 15
        assert data["markdown.preview.fontSize"] == 14
        assert data["scm.inputFontSize"] == 14
        assert data["chat.fontSize"] == 14
        assert data["notebook.markup.fontSize"] == 14

    assert adapter.verify(plan).verified is True

    # Edit colorTheme after apply; rollback restores only font keys
    edited = json.loads(primary_settings.read_text(encoding="utf-8"))
    edited["workbench.colorTheme"] = "Post Apply Theme"
    primary_settings.write_text(json.dumps(edited), encoding="utf-8")

    rb = store.rollback(record.id, {"vscode": adapter})
    assert rb.status == TransactionStatus.ROLLED_BACK
    restored = json.loads(primary_settings.read_text(encoding="utf-8"))
    assert restored == {"workbench.colorTheme": "Post Apply Theme"}
    assert json.loads(mirror_settings.read_text(encoding="utf-8")) == {"workbench.colorTheme": "Keep My Theme"}


# ---------------------------------------------------------------------------
# 6. ChatGPT App (Codex) typography & size clamping
# ---------------------------------------------------------------------------


def test_chatgpt_app_typography_clamps_sizes_preserves_colors_and_rolls_back(tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text(
        '[desktop]\nappearanceTheme = "dark"\n\n'
        '[desktop.appearanceLightChromeTheme]\naccent = "#123456"\n\n'
        '[desktop.appearanceDarkChromeTheme]\naccent = "#654321"\n',
        encoding="utf-8",
    )
    adapter = CodexAdapter(cfg)
    plan = create_plan(
        None,
        ["chatgpt-app"],
        typography={"sans_font": "Microsoft YaHei", "mono_font": "Cascadia Mono", "ui_font_size": 30, "code_font_size": 10},
        target_instances={"chatgpt-app": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"chatgpt-app": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED

    written = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert written["desktop"]["appearanceTheme"] == "dark"
    assert written["desktop"]["appearanceLightChromeTheme"]["accent"] == "#123456"
    assert written["desktop"]["sansFontSize"] == 24  # clamped from 30 -> 24
    assert written["desktop"]["pagesFontSize"] == 24
    assert written["desktop"]["codeFontSize"] == 11  # clamped from 10 -> 11
    for table in ("appearanceLightChromeTheme", "appearanceDarkChromeTheme"):
        assert written["desktop"][table]["fonts"]["ui"] == "Microsoft YaHei"
        assert written["desktop"][table]["fonts"]["code"] == "Cascadia Mono"

    assert adapter.verify(plan).verified is True
    assert store.rollback(record.id, {"chatgpt-app": adapter}).status == TransactionStatus.ROLLED_BACK
    restored = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert "sansFontSize" not in restored["desktop"]
    assert "codeFontSize" not in restored["desktop"]
    assert restored["desktop"]["appearanceLightChromeTheme"]["accent"] == "#123456"


# ---------------------------------------------------------------------------
# 7. Antigravity App discrete font preset + synchronized fontSize
# ---------------------------------------------------------------------------


def test_antigravity_app_discrete_typeface_and_dual_font_size_sync(tmp_path):
    config_path = tmp_path / "config.json"
    storage_path = tmp_path / "app_storage.json"
    config_path.write_text(json.dumps({"userSettings": {"themeMode": "THEME_MODE_DARK", "fontSize": 15}}), encoding="utf-8")
    storage_path.write_text(json.dumps({"jetski.typeface": "google-sans", "jetski.fontSize": "15", "hubSurfaceBackgroundColor": "#111111"}), encoding="utf-8")

    adapter = AntigravityAdapter(config_path=config_path, storage_path=storage_path)
    plan = create_plan(
        None,
        ["antigravity"],
        typography={"antigravity_font": "system", "ui_font_size": 17},
        target_instances={"antigravity": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"antigravity": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    assert json.loads(config_path.read_text(encoding="utf-8"))["userSettings"]["fontSize"] == 17
    assert json.loads(config_path.read_text(encoding="utf-8"))["userSettings"]["themeMode"] == "THEME_MODE_DARK"
    storage = json.loads(storage_path.read_text(encoding="utf-8"))
    assert storage["jetski.typeface"] == "system"
    assert storage["jetski.fontSize"] == "17"
    assert adapter.verify(plan).verified is True

    # Rollback restores prior font settings and preserves post-apply themeMode edit
    cfg_after = json.loads(config_path.read_text(encoding="utf-8"))
    cfg_after["userSettings"]["themeMode"] = "THEME_MODE_LIGHT"
    config_path.write_text(json.dumps(cfg_after), encoding="utf-8")
    assert store.rollback(record.id, {"antigravity": adapter}).status == TransactionStatus.ROLLED_BACK
    assert json.loads(config_path.read_text(encoding="utf-8"))["userSettings"]["fontSize"] == 15
    assert json.loads(config_path.read_text(encoding="utf-8"))["userSettings"]["themeMode"] == "THEME_MODE_LIGHT"
    assert json.loads(storage_path.read_text(encoding="utf-8"))["jetski.typeface"] == "google-sans"
    assert json.loads(storage_path.read_text(encoding="utf-8"))["jetski.fontSize"] == "15"

    # Passing sans_font + ui_font_size without antigravity_font reports partial (discrete typeface not overridden)
    partial_plan = create_plan(
        None,
        ["antigravity"],
        typography={"sans_font": "Microsoft YaHei", "ui_font_size": 16},
        target_instances={"antigravity": adapter.target_instance()},
    )
    partial_record = apply_plan(partial_plan, {"antigravity": adapter}, store, confirm=True)
    assert partial_record.status == TransactionStatus.PARTIAL
    v = adapter.verify(partial_plan)
    assert v.status == "partial"
    assert v.metadata["field_capabilities"]["jetski.typeface"] == "unsupported"
    assert v.verified is True
    assert json.loads(storage_path.read_text(encoding="utf-8"))["jetski.typeface"] == "google-sans"


# ---------------------------------------------------------------------------
# 8. MATLAB R2026a codefont Name + Size (preserving Style)
# ---------------------------------------------------------------------------


def _make_matlab_archive(path: Path) -> Path:
    from one_tone.adapters.matlab import _MANIFEST_NS

    path.parent.mkdir(parents=True, exist_ok=True)
    codefont_group = {
        "attributes": {"groupName": "codefont", "readonly": False, "validationFcn": {}, "visible": True},
        "path": "/settingstree/matlab/fonts/codefont",
        "settings": [
            {
                "attributes": {"readonly": False, "runtimeDefaultFcn": {}, "settingValueValidator": {}, "validationFcn": {}, "visible": True},
                "hasValue": True, "isUserDefined": False, "isVector": False,
                "name": "Style", "value": json.dumps({"mwdata": [0], "mwsize": [1, 1], "mwtype": "int32"}),
            }
        ],
    }
    manifest = "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>',
        f'<fileEntries xmlns="{_MANIFEST_NS}" createdByEncoding="UTF-8" createdByPlatform="win64" version="2.0">',
        '  <fileEntry content="/fsroot/schema.json" name="/schema.json" type="File"/>',
        '  <fileEntry content="/fsroot/settingstree/matlab/fonts/codefont/settings.json" name="/settingstree/matlab/fonts/codefont/settings.json" type="File"/>',
        "</fileEntries>",
    ])
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("fsroot/schema.json", "com.mathworks/settings/jsonschema/1-1-0")
        zf.writestr("metadata/mwcorePropertiesReleaseInfo.xml", '<?xml version="1.0" encoding="UTF-8"?><MathWorks_version_info><version>26.1.0</version><release>R2026a</release></MathWorks_version_info>')
        zf.writestr("metadata/filesystemManifest.xml", manifest)
        zf.writestr("fsroot/settingstree/matlab/fonts/codefont/settings.json", json.dumps(codefont_group, separators=(",", ":")))
    return path


def test_matlab_codefont_apply_verify_and_rollback_preserves_style(tmp_path):
    archive = _make_matlab_archive(tmp_path / "R2026a" / "matlab.mlsettings")
    adapter = MatlabAdapter(settings_path=archive, is_running_fn=lambda: False)
    plan = create_plan(
        None,
        ["matlab"],
        typography={
            "sans_font": "LXGW WenKai Screen",
            "mono_font": "Cascadia Mono",
            "ui_font_size": 16,
            "code_font_size": 14,
        },
        target_instances={"matlab": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"matlab": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.PARTIAL
    assert record.results["matlab"][-1]["status"] == "ok"

    with zipfile.ZipFile(archive, "r") as zf:
        assert "fsroot/settingstree/matlab/colors/settings.json" not in zf.namelist()
        codefont = json.loads(zf.read("fsroot/settingstree/matlab/fonts/codefont/settings.json"))
        editor_code = json.loads(zf.read("fsroot/settingstree/matlab/fonts/editor/code/settings.json"))
        editor_normal = json.loads(zf.read("fsroot/settingstree/matlab/fonts/editor/normal/settings.json"))
    by_name = {entry["name"]: entry for entry in codefont["settings"]}
    assert json.loads(by_name["Name"]["value"]) == "Cascadia Mono"
    assert by_name["Name"]["isVector"] is False
    assert json.loads(by_name["Size"]["value"]) == {"mwdata": [10], "mwsize": [1, 1], "mwtype": "int32"}
    assert by_name["Size"]["isVector"] is False
    assert "Style" in by_name

    ec_by_name = {entry["name"]: entry for entry in editor_code["settings"]}
    assert json.loads(ec_by_name["Name"]["value"]) == "Cascadia Mono"
    assert ec_by_name["Size"]["value"] == "10"

    en_by_name = {entry["name"]: entry for entry in editor_normal["settings"]}
    assert json.loads(en_by_name["Name"]["value"]) == "LXGW WenKai Screen"
    assert en_by_name["Size"]["value"] == "12"

    assert adapter.verify(plan).verified is True

    assert store.rollback(record.id, {"matlab": adapter}).status == TransactionStatus.ROLLED_BACK
    with zipfile.ZipFile(archive, "r") as zf:
        restored = json.loads(zf.read("fsroot/settingstree/matlab/fonts/codefont/settings.json"))
        assert "fsroot/settingstree/matlab/fonts/editor/code/settings.json" not in zf.namelist()
        assert "fsroot/settingstree/matlab/fonts/editor/normal/settings.json" not in zf.namelist()
    assert [entry["name"] for entry in restored["settings"]] == ["Style"]


# ---------------------------------------------------------------------------
# 9. DeepSeek Harness 0.3.0-rc.4 support + typography CSS tokens
# ---------------------------------------------------------------------------


def test_deepseek_harness_030_rc4_and_typography_css_tokens(tmp_path):
    exe = tmp_path / "program" / "DeepSeek Harness.exe"
    exe.parent.mkdir()
    exe.touch()
    resources = exe.parent / "resources"
    runtime = resources / "runtime" / "primary-runtime" / "runtime.json"
    runtime.parent.mkdir(parents=True)
    runtime.write_text(json.dumps({"desktopVersion": "0.3.0-rc.4", "platform": "win32"}))
    (resources / "app.asar").touch()
    home = tmp_path / "home"
    profile = home / "profiles" / "desktop"
    profile.mkdir(parents=True)
    manifest = profile / "package.json"
    manifest.write_text(json.dumps({"dependencies": {}, "dsh": {"profile": {"bundles": ["@deepseek-ai/dsh-base"]}}}))
    patch = profile / "cordis.patch.yml"
    patch.write_text(json.dumps({"mode": "dark"}))

    def run(command, **kwargs):
        if command[1] == "-e":
            data = json.loads(json.loads(kwargs["input"])["profile"] or "{}")
            return subprocess.CompletedProcess(command, 0, json.dumps({"current": {"row": True, "config": True, "preference": data.get("mode")}, "text": json.dumps(data), "blocked": False, "overridden": False}).encode(), b"")
        _, _, _, action, argument, *_ = command[3:]
        package = profile / "node_modules" / DSH_BUNDLE
        state = json.loads(manifest.read_text())
        if action == "add":
            archive = Path(argument.removeprefix("file:"))
            package.mkdir(parents=True, exist_ok=True)
            with tarfile.open(fileobj=io.BytesIO(archive.read_bytes()), mode="r:gz") as tar:
                for entry in tar.getmembers():
                    (package / Path(entry.name).name).write_bytes(tar.extractfile(entry).read())
            state["dependencies"][DSH_BUNDLE] = argument
            state["dsh"]["profile"]["bundles"].append(DSH_BUNDLE)
        else:
            for item in package.iterdir():
                item.unlink()
            package.rmdir()
            state["dependencies"].pop(DSH_BUNDLE, None)
            state["dsh"]["profile"]["bundles"].remove(DSH_BUNDLE)
        manifest.write_text(json.dumps(state))
        return subprocess.CompletedProcess(command, 0, b"", b"")

    adapter = DeepSeekHarnessAdapter(home=home, executable=exe, runner=run, process_probe=_stopped_probe)
    assert adapter.detect().status == "ok"
    assert adapter.target_instance()["version"] == "0.3.0-rc.4"

    plan = create_plan(
        None,
        ["deepseek-harness"],
        typography={"sans_font": "Noto Sans SC", "mono_font": "Cascadia Mono", "ui_font_size": 16, "code_font_size": 14},
        target_instances={"deepseek-harness": adapter.target_instance()},
    )
    store = TransactionStore(tmp_path / "transactions")
    bound = DeepSeekHarnessAdapter(home=home, executable=exe, target_instance=adapter.target_instance(), runner=run, process_probe=_stopped_probe)
    record = apply_plan(plan, {"deepseek-harness": bound}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    theme_json = json.loads((profile / "one-tone-theme.json").read_text(encoding="utf-8"))
    tokens = theme_json["tokens"]
    assert tokens["--dsw-font-family"]["light"] == "Noto Sans SC"
    assert tokens["--dsw-font-mono"]["dark"] == "Cascadia Mono"
    assert tokens["--ds-font-family-code"]["dark"] == "Cascadia Mono"
    assert tokens["--dsh-content-font-size"]["light"] == "16px"
    assert tokens["--dsh-content-font-size-secondary"]["light"] == "14px"
    assert tokens["--dsh-code-font-size"]["dark"] == "14px"
    assert bound.verify(plan).verified is True
    assert store.rollback(record.id, {"deepseek-harness": bound}).status == TransactionStatus.ROLLED_BACK
    assert not (profile / "node_modules" / DSH_BUNDLE).exists()


# ---------------------------------------------------------------------------
# 10. GitHub Copilot v1.8.0 (theme-app-state-v1) + Scoop junction canonicalization
# ---------------------------------------------------------------------------


def test_github_copilot_v180_theme_app_state_and_scoop_junction_canonicalization(tmp_path, monkeypatch):
    persist_dir = tmp_path / "scoop" / "persist" / "copilot-cli" / "data"
    persist_dir.mkdir(parents=True)
    db_path = persist_dir / "data.db"
    initial_v1 = {
        "state": {
            "recentThemes": [],
            "codeFontScale": 100,
            "uiFontScale": 100,
        },
        "version": 1,
    }
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute(
            "CREATE TABLE user_settings ("
            "kind TEXT NOT NULL, name TEXT NOT NULL, value TEXT NOT NULL, "
            "revision INTEGER NOT NULL, updated_at TEXT NOT NULL, deleted INTEGER NOT NULL DEFAULT 0, "
            "PRIMARY KEY (kind, name))"
        )
        conn.execute(
            "INSERT INTO user_settings (kind, name, value, revision, updated_at, deleted) "
            "VALUES ('settings', 'appearance.theme.name', '\"GitHub\"', 1, '2026-12-23T00:00:00.000Z', 0)"
        )
        conn.execute("CREATE TABLE app_state (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL)")
        conn.execute(
            "INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?)",
            ("theme-app-state-v1", json.dumps(initial_v1), "2026-12-23T00:00:00.000Z"),
        )
        conn.commit()

    # Host bug fix #3: COPILOT_HOME pointing through a Scoop junction resolves to real persisted path
    junction_parent = tmp_path / "scoop" / "apps" / "copilot-cli" / "current"
    junction_parent.mkdir(parents=True)
    junction_data = junction_parent / "data"
    subprocess.run(["cmd", "/c", "mklink", "/J", str(junction_data), str(persist_dir)], check=True, capture_output=True)

    monkeypatch.delenv("ONE_TONE_GITHUB_COPILOT_DATA_DB", raising=False)
    monkeypatch.setenv("COPILOT_HOME", str(junction_data))
    discovered = discover_github_copilot_instance()
    assert discovered["status"] == "ok"
    assert discovered["has_theme_app_state"] is True
    assert discovered["source"] == "copilot_home"
    assert os.path.normcase(discovered["data_db_path"]) == os.path.normcase(str(db_path.resolve()))

    adapter = GitHubCopilotAdapter(target_instance=discovered, process_probe=_stopped_probe)
    plan = create_plan(
        None,
        ["github-copilot"],
        typography={"mono_font": "Maple Mono NF CN", "ui_font_size": 18, "copilot_code_scale": 110},
        target_instances={"github-copilot": discovered},
    )
    store = TransactionStore(tmp_path / "transactions")
    record = apply_plan(plan, {"github-copilot": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.PARTIAL

    with contextlib.closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as conn:
        us = {
            name: json.loads(value)
            for name, value in conn.execute("SELECT name, value FROM user_settings WHERE kind = 'settings'").fetchall()
        }
        updated = json.loads(conn.execute("SELECT value FROM app_state WHERE key = 'theme-app-state-v1'").fetchone()[0])
    assert us["appearance.theme.name"] == "GitHub"  # color untouched
    assert us["terminal.fontFamily"] == "Maple Mono NF CN"
    assert updated["state"]["uiFontScale"] == 112  # derived round(18/16*100)
    assert updated["state"]["codeFontScale"] == 110  # explicit
    assert adapter.verify(plan).verified is True

    assert store.rollback(record.id, {"github-copilot": adapter}).status == TransactionStatus.ROLLED_BACK
    with contextlib.closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as conn:
        us_rb = {
            name: json.loads(value)
            for name, value in conn.execute("SELECT name, value FROM user_settings WHERE kind = 'settings'").fetchall()
        }
        restored = json.loads(conn.execute("SELECT value FROM app_state WHERE key = 'theme-app-state-v1'").fetchone()[0])
    assert us_rb == {"appearance.theme.name": "GitHub"}
    assert restored["state"]["uiFontScale"] == 100
    assert restored["state"]["codeFontScale"] == 100


def test_run_one_tone_launcher_compact_json_strips_verbose_inventory():
    import importlib.util

    script_path = Path(__file__).resolve().parents[2] / "plugin" / "skills" / "zen-one-tone-windows" / "scripts" / "run_one_tone.py"
    spec = importlib.util.spec_from_file_location("run_one_tone_launcher", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    raw = {
        "command": "preview",
        "plan_id": "plan-123",
        "field_inventory": {"vscode": [{"technical_field": "editor.background"}] * 100},
        "field_capabilities": {"vscode": {"editor.background": "supported"}},
        "targets": [
            {
                "target": "vscode",
                "status": "ok",
                "metadata": {
                    "target_instance": {"status": "ok"},
                    "field_inventory": [{"huge": True}],
                    "field_groups": {"editor": []},
                    "field_capabilities": {"a": "supported"},
                    "generated_values": {"a": "#112233"},
                },
            }
        ],
    }
    compact = module._compact_payload(raw)
    assert "field_inventory" not in compact
    assert "field_capabilities" not in compact
    assert compact["plan_id"] == "plan-123"
    meta = compact["targets"][0]["metadata"]
    assert meta == {"target_instance": {"status": "ok"}}



def test_terminal_font_only_preserves_nested_comments_and_later_edits(tmp_path):
    from one_tone.storage import loads_jsonc

    path = tmp_path / "settings.json"
    path.write_text("""{
      "profiles": {
        "defaults": {"font": {/* keep */ "weight": "bold"}},
        "list": [// my profile
          {"name": "pwsh", "font": {"face": "Custom"}}
        ]
      }
    }""")
    adapter = TerminalAdapter(path, discover_shell=False)
    plan = create_plan(None, ["terminal"], typography={"mono_font": "Consolas"},
                       target_instances={"terminal": adapter.target_instance()})
    store = TransactionStore(tmp_path / "tx")
    record = apply_plan(plan, {"terminal": adapter}, store, confirm=True)
    raw = path.read_text()
    assert "// my profile" in raw and "/* keep */" in raw
    assert loads_jsonc(raw)["profiles"]["defaults"]["font"]["face"] == "Consolas"
    fields = adapter.verify(plan).metadata["field_capabilities"]
    assert fields["profile.font.face"] == "verified"
    assert fields["profile.font.size"] == "not-applicable"
    assert fields["profile.colorScheme"] == plan.field_capabilities["terminal"]["profile.colorScheme"] != "verified"
    path.write_text(raw.replace('"profiles":', '"theme":"light", "profiles":')
                    .replace('"bold"', '"normal", "size": 15')
                    .replace('// my profile', '{"name":"added"}, // my profile'))
    restored = store.rollback(record.id, {"terminal": TerminalAdapter(path, discover_shell=False)})
    assert restored.status == TransactionStatus.ROLLED_BACK
    result = loads_jsonc(path.read_text())
    assert result["theme"] == "light"
    assert result["profiles"]["defaults"]["font"] == {"weight": "normal", "size": 15}
    assert result["profiles"]["list"][0]["name"] == "added"
    assert "// my profile" in path.read_text() and "/* keep */" in path.read_text()


def test_windows_frozen_monitors_across_preview_apply_verify(tmp_path):
    desktop = InMemoryDesktopBackend()
    adapter = WindowsAdapter(WindowsConfig(tmp_path), InMemoryRegistryBackend({"CurrentBuild": "26200"}), desktop)
    adapter.detect()
    plan = create_plan(None, ["windows"], typography={"display_scales": {"*": 125}},
                       target_instances={"windows": adapter.target_instance()})
    save_plan(plan, tmp_path)
    plan = load_plan(plan.id, tmp_path)
    desktop.displays.append({**desktop.displays[0], "id": "other"})
    record = apply_plan(plan, {"windows": adapter}, TransactionStore(tmp_path / "tx"), confirm=True)
    assert record.status == TransactionStatus.FAILED
    assert [d["current_scale"] for d in desktop.displays] == [100, 100]
    desktop.displays.pop(0)
    desktop.displays[0]["current_scale"] = 125
    assert not adapter.verify(plan).verified


@pytest.mark.parametrize("contrast", [True, None])
def test_high_contrast_allows_scaling_only(tmp_path, contrast):
    desktop = InMemoryDesktopBackend()
    desktop.get_high_contrast = lambda: contrast
    registry = InMemoryRegistryBackend({"CurrentBuild": "26200", "TextScaleFactor": 100})
    adapter = WindowsAdapter(WindowsConfig(tmp_path), registry, desktop)
    store = TransactionStore(tmp_path / "tx")
    plan = create_plan(None, ["windows"], typography={"windows_text_scale": 125})
    record = apply_plan(plan, {"windows": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    assert registry.get_value("TextScaleFactor") == 125
    assert store.rollback(record.id, {"windows": adapter}).status == TransactionStatus.ROLLED_BACK
    assert registry.get_value("TextScaleFactor") == 100
    assert adapter.detect().status == "skipped"


@pytest.mark.parametrize("damage", [None, "{", "{}", '{"color": true, "text_scale": false, "display_scales": []}'])
def test_rollback_rejects_lost_or_corrupt_scope(tmp_path, damage):
    registry = InMemoryRegistryBackend({"CurrentBuild": "26200", "TextScaleFactor": 100, "AccentColor": 1})
    desktop = InMemoryDesktopBackend()

    def adapters():
        return {"windows": WindowsAdapter(WindowsConfig(tmp_path), registry, desktop)}

    store = TransactionStore(tmp_path / "tx")
    plan = create_plan(None, ["windows"], typography={"windows_text_scale": 125})
    record = apply_plan(plan, adapters(), store, confirm=True)
    scope = store.backup_path_for(record.id, "windows") / "windows-managed.json"
    if damage is None:
        scope.unlink()
    else:
        scope.write_text(damage)
    registry.set_value("AccentColor", 2)
    assert store.rollback(record.id, adapters()).status == TransactionStatus.FAILED
    assert registry.get_value("AccentColor") == 2
    assert registry.get_value("TextScaleFactor") == 125


@pytest.mark.parametrize("webkit", [None, {"webprefs": None}, {"webprefs": {"fonts": {"fixed": None}}}])
def test_chrome_font_rollback_restores_null_containers(tmp_path, webkit):
    path = tmp_path / "Preferences"
    initial = {"webkit": webkit}
    path.write_text(json.dumps(initial))
    adapter = ChromeAdapter(preferences_path=path, process_probe=_stopped_probe)
    plan = create_plan(None, ["chrome"], typography={"mono_font": "Consolas"},
                       target_instances={"chrome": adapter.target_instance()})
    store = TransactionStore(tmp_path / "tx")
    record = apply_plan(plan, {"chrome": adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    assert store.rollback(record.id, {"chrome": adapter}).status == TransactionStatus.ROLLED_BACK
    assert json.loads(path.read_text()) == initial


@pytest.mark.parametrize("target", ["chrome", "matlab", "github-copilot", "terminal"])
@pytest.mark.parametrize("damage", ["truncated", "missing"])
def test_font_rollback_fails_closed_before_writing_with_damaged_scope(tmp_path, target, damage):
    if target == "chrome":
        path = tmp_path / "Preferences"
        path.write_text("{}")
        adapter = ChromeAdapter(preferences_path=path, process_probe=_stopped_probe)
    elif target == "matlab":
        path = _make_matlab_archive(tmp_path / "R2026a/matlab.mlsettings")
        adapter = MatlabAdapter(settings_path=path, is_running_fn=lambda: False)
    elif target == "github-copilot":
        path = tmp_path / "data.db"
        with contextlib.closing(sqlite3.connect(path)) as conn:
            conn.executescript("""
                CREATE TABLE user_settings(kind TEXT, name TEXT, value TEXT, revision INTEGER,
                    updated_at TEXT, deleted INTEGER, PRIMARY KEY(kind, name));
                CREATE TABLE app_state(key TEXT PRIMARY KEY, value TEXT);
            """)
        adapter = GitHubCopilotAdapter(data_db_path=path, process_probe=_stopped_probe)
    else:
        path = tmp_path / "settings.json"
        path.write_text('{"profiles":{"list":[{"name":"pwsh"}]}}')
        adapter = TerminalAdapter(path, discover_shell=False)
    adapters = {target: adapter}
    plan = create_plan(None, adapters, typography={"mono_font": "Consolas"},
                       target_instances={target: adapter.target_instance()})
    store = TransactionStore(tmp_path / "tx")
    record = apply_plan(plan, adapters, store, confirm=True)
    assert record.status in {TransactionStatus.APPLIED, TransactionStatus.PARTIAL}
    original = path.read_bytes()
    scope = store.backup_path_for(record.id, target) / f"{target}-managed.json"
    if damage == "truncated":
        scope.write_text("{")
    else:
        scope.unlink()
        scope.with_suffix(".sha256").unlink()
    assert store.rollback(record.id, adapters).status == TransactionStatus.FAILED
    assert path.read_bytes() == original


def test_windows_same_name_requires_display_id(tmp_path):
    desktop = InMemoryDesktopBackend(monitor_count=2)
    for d in desktop.displays:
        d["name"] = "DELL"
    adapter = WindowsAdapter(WindowsConfig(tmp_path), InMemoryRegistryBackend({"CurrentBuild": "26200"}), desktop)
    store = TransactionStore(tmp_path / "tx")
    for selector, status in [("DELL", TransactionStatus.FAILED), ("display-1", TransactionStatus.APPLIED)]:
        plan = create_plan(None, ["windows"], typography={"display_scales": {selector: 125}},
                           target_instances={"windows": adapter.target_instance()})
        assert apply_plan(plan, {"windows": adapter}, store, confirm=True).status == status
    assert [d["current_scale"] for d in desktop.displays] == [100, 125]
