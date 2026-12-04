import json

from one_tone.adapters.antigravity import (
    ANTIGRAVITY_CONFIG_SCHEMA_V1,
    AntigravityAdapter,
)
from one_tone.palette import mode_independent_surface
from one_tone.plan import create_plan
from one_tone.transaction import TransactionStatus, TransactionStore, apply_plan


def test_antigravity_adapter_applies_verifies_and_restores_preserving_fields(tmp_path):
    config_path = tmp_path / "config.json"
    storage_path = tmp_path / "app_storage.json"
    config_path.write_text(
        json.dumps(
            {
                "userSettings": {
                    "themeMode": "THEME_MODE_DARK",
                    "customThemeSeedsDark": {"extra": "keep"},
                    "unrelated": "keep",
                },
                "topLevel": 1,
            }
        ),
        encoding="utf-8",
    )
    storage_path.write_text(
        json.dumps({"hubSurfaceBackgroundColor": "#000000", "windowBounds": {"width": 1200}}),
        encoding="utf-8",
    )
    original_config = config_path.read_bytes()
    original_storage = storage_path.read_bytes()

    adapter = AntigravityAdapter(config_path=config_path, storage_path=storage_path)
    plan = create_plan("#22C55E", ["antigravity"], plan_id="plan-antigravity-001")

    detected = adapter.detect()
    assert detected.status == "ok"
    assert detected.version == ANTIGRAVITY_CONFIG_SCHEMA_V1

    assert adapter.snapshot(tmp_path / "backup").status == "ok"
    assert adapter.apply(plan).status == "ok"

    updated_config = json.loads(config_path.read_text(encoding="utf-8"))
    updated_storage = json.loads(storage_path.read_text(encoding="utf-8"))
    assert updated_config["topLevel"] == 1
    assert updated_config["userSettings"]["unrelated"] == "keep"
    assert updated_config["userSettings"]["themeMode"] == "THEME_MODE_INHERIT"
    assert updated_config["userSettings"]["customThemeSeedsDark"]["extra"] == "keep"

    for table, mode in (("customThemeSeedsLight", "light"), ("customThemeSeedsDark", "dark")):
        palette = plan.palette_for(mode)
        seeds = updated_config["userSettings"][table]
        assert seeds["background"] == palette["surface"]
        assert seeds["primary"] == palette["accent"]
        assert seeds["foregroundOverride"] == palette["foreground"]
        assert seeds["primaryForegroundOverride"] == palette["accent_foreground"]
        assert seeds["codeForegroundOverride"] == palette["accent_text"]

    assert updated_storage["hubSurfaceBackgroundColor"] == mode_independent_surface(plan.seed_color)
    assert updated_storage["windowBounds"] == {"width": 1200}

    assert adapter.verify(plan).verified is True
    # User adds unrelated config and storage fields after Apply -> field-level rollback preserves them
    post_cfg = json.loads(config_path.read_text(encoding="utf-8"))
    post_cfg["userSettings"]["postApply"] = "keep-me"
    config_path.write_text(json.dumps(post_cfg), encoding="utf-8")
    post_st = json.loads(storage_path.read_text(encoding="utf-8"))
    post_st["postStorage"] = 123
    for mode in ("light", "dark"):
        post_st["hubSurfaceBackgroundColor"] = plan.palette_for(mode)["surface"]
        storage_path.write_text(json.dumps(post_st), encoding="utf-8")
        assert adapter.verify(plan).status == "ok"
        assert json.loads(storage_path.read_text(encoding="utf-8")) == post_st

    post_st["hubSurfaceBackgroundColor"] = "#000000"
    storage_path.write_text(json.dumps(post_st), encoding="utf-8")
    assert adapter.verify(plan).status == "failed"

    post_st["hubSurfaceBackgroundColor"] = plan.palette_for("dark")["surface"]
    storage_path.write_text(json.dumps(post_st), encoding="utf-8")
    post_cfg["userSettings"]["customThemeSeedsLight"]["primary"] = "#000000"
    config_path.write_text(json.dumps(post_cfg), encoding="utf-8")
    assert adapter.verify(plan).status == "failed"

    assert adapter.rollback(tmp_path / "backup").verified is True
    expected_cfg = json.loads(original_config.decode("utf-8"))
    expected_cfg["userSettings"]["postApply"] = "keep-me"
    expected_st = json.loads(original_storage.decode("utf-8"))
    expected_st["postStorage"] = 123
    assert json.loads(config_path.read_text(encoding="utf-8")) == expected_cfg
    assert json.loads(storage_path.read_text(encoding="utf-8")) == expected_st


def test_antigravity_adapter_skips_when_both_files_missing(tmp_path):
    adapter = AntigravityAdapter(config_path=tmp_path / "missing-config.json", storage_path=tmp_path / "missing-storage.json")
    assert adapter.detect().status == "skipped"


def test_antigravity_hub_startup_fallback_is_mode_independent(tmp_path):
    config_path = tmp_path / "config.json"
    storage_path = tmp_path / "app_storage.json"
    config_path.write_text(json.dumps({"userSettings": {}}), encoding="utf-8")
    storage_path.write_text(json.dumps({"hubSurfaceBackgroundColor": "#000000"}), encoding="utf-8")

    adapter = AntigravityAdapter(config_path=config_path, storage_path=storage_path)
    assert "app_mode" not in adapter.target_instance()

    expected_hub = mode_independent_surface("#22C55E")
    outputs = {}
    for mode in ("light", "dark"):
        plan = create_plan(
            "#22C55E",
            ["antigravity"],
            plan_id=f"plan-antigravity-mode-independent-{mode}",
            mode=mode,
            target_instances={"antigravity": adapter.target_instance()},
        )
        assert adapter.apply(plan).status == "ok"
        updated_storage = json.loads(storage_path.read_text(encoding="utf-8"))
        outputs[mode] = updated_storage["hubSurfaceBackgroundColor"]
        assert updated_storage["hubSurfaceBackgroundColor"] == expected_hub
        assert adapter.verify(plan).verified is True

    assert outputs["light"] == outputs["dark"] == expected_hub


def test_antigravity_runtime_hub_update_before_verify_keeps_apply(tmp_path):
    class AntigravityWithHubRefresh(AntigravityAdapter):
        def apply(self, plan):
            result = super().apply(plan)
            storage = json.loads(self.storage_path.read_text(encoding="utf-8"))
            storage["hubSurfaceBackgroundColor"] = plan.palette_for("light")["surface"]
            self.storage_path.write_text(json.dumps(storage), encoding="utf-8")
            return result

    config_path = tmp_path / "config.json"
    storage_path = tmp_path / "app_storage.json"
    config_path.write_text('{"userSettings": {}}', encoding="utf-8")
    storage_path.write_text('{"hubSurfaceBackgroundColor": "#000000"}', encoding="utf-8")
    adapter = AntigravityWithHubRefresh(config_path=config_path, storage_path=storage_path)
    plan = create_plan("#4A7C59", ["antigravity"])

    record = apply_plan(
        plan, {"antigravity": adapter}, TransactionStore(tmp_path / "transactions"), confirm=True
    )

    assert record.status == TransactionStatus.APPLIED
    assert [(result["operation"], result["status"]) for result in record.results["antigravity"]] == [
        ("detect", "ok"),
        ("snapshot", "ok"),
        ("apply", "ok"),
        ("verify", "ok"),
    ]


def test_antigravity_rollback_validates_both_files_before_writing(tmp_path):
    config_path = tmp_path / "config.json"
    storage_path = tmp_path / "app_storage.json"
    config_path.write_text(json.dumps({"userSettings": {"themeMode": "THEME_MODE_DARK"}}), encoding="utf-8")
    storage_path.write_text(json.dumps({"hubSurfaceBackgroundColor": "#000000"}), encoding="utf-8")

    adapter = AntigravityAdapter(config_path=config_path, storage_path=storage_path)
    plan = create_plan("#22C55E", ["antigravity"], plan_id="plan-ag-corrupt-rb-001")
    backup_dir = tmp_path / "backup"
    assert adapter.snapshot(backup_dir).status == "ok"
    assert adapter.apply(plan).status == "ok"

    before_config = config_path.read_bytes()
    storage_path.write_text("{corrupt json", encoding="utf-8")
    rb = adapter.rollback(backup_dir)
    assert rb.status == "failed"
    assert rb.changed is False
    assert config_path.read_bytes() == before_config
