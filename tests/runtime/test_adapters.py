from one_tone.adapters import AdapterResult, UnsupportedAdapter


def test_adapter_result_has_required_structured_fields():
    result = AdapterResult("chrome", "skipped", False, False, "not verified")
    assert result.target == "chrome"
    assert result.status == "skipped"


def test_adapter_result_stores_user_action_and_version():
    result = AdapterResult("chrome", "partial", False, False, "load theme", True, "Chrome 138")
    assert result.requires_user_action is True
    assert result.version == "Chrome 138"


def test_unsupported_adapter_never_claims_success():
    result = UnsupportedAdapter("chatgpt-app").detect()
    assert result.status == "skipped"
    assert result.changed is False


def test_unknown_target_is_explicitly_skipped_without_touching_files(tmp_path):
    from one_tone.cli import build_target_adapters

    adapter = build_target_adapters(("unknown-app",), tmp_path / "state")["unknown-app"]

    result = adapter.detect()

    assert isinstance(adapter, UnsupportedAdapter)
    assert result.status == "skipped"
    assert not (tmp_path / "state").exists()


def test_field_inventory_keeps_evidence_and_visual_region_details():
    from one_tone.inventory import inventory_groups

    groups = inventory_groups("chrome")

    assert "browser chrome" in groups
    field = groups["browser chrome"][0]
    assert field["technical_field"]
    assert field["official_source"] == "verified-chrome-preferences-v1"
    assert field["version_baseline"]
    assert field["inventory_version"] == "2026-12-23.v10"
    assert field["capability_status"] == "supported"

    terminal_groups = inventory_groups("terminal")
    assert terminal_groups["terminal"][0]["official_source"].startswith("https://")


def test_field_inventory_classifies_text_evidence_and_opacity_policy():
    from one_tone.inventory import field_inventory_for

    fields = {entry["technical_field"]: entry for entry in field_inventory_for("vscode")}

    assert fields["editor.foreground"]["text_class"] == "dense-primary"
    assert fields["editor.foreground"]["paired_background_role"].startswith("field:editor.background|")
    assert fields["editor.foreground"]["opacity_policy"] == "opaque"
    assert fields["editor.foreground"]["reference_theme"] == "VS Code Light Modern 1.140.0"

    assert fields["editor.placeholder.foreground"]["text_class"] == "secondary"
    assert fields["editorError.foreground"]["text_class"] == "state"
    for name in (
        "list.activeSelectionBackground",
        "list.activeSelectionForeground",
        "list.inactiveSelectionBackground",
        "list.inactiveSelectionForeground",
        "list.focusBackground",
        "list.focusForeground",
    ):
        assert fields[name]["visual_role"] == "selection"
        assert fields[name]["text_class"] == "state"
        assert fields[name]["paired_background_role"] in {"selection", "selection_background", "field:" + name.replace("Foreground", "Background")}


def test_field_inventory_keeps_git_and_prediction_text_semantic():
    from one_tone.inventory import field_inventory_for

    fields = {entry["technical_field"]: entry for entry in field_inventory_for("trae")}
    assert fields["gitDecoration.untrackedResourceForeground"]["visual_role"] == "success_text"
    assert fields["gitDecoration.modifiedResourceForeground"]["visual_role"] == "warning_text"
    assert fields["gitDecoration.ignoredResourceForeground"]["visual_role"] == "muted_foreground"
    assert fields["gitDecoration.untrackedResourceForeground"]["text_class"] == "semantic"

    terminal = {entry["technical_field"]: entry for entry in field_inventory_for("terminal")}
    assert terminal["InlinePrediction"]["visual_role"] == "prediction_foreground"
    assert terminal["ListPredictionSelected"]["paired_background_role"] == "selection"


def test_chatgpt_app_inventory_includes_theme_structure_and_chrome_settings():
    from one_tone.inventory import field_inventory_for

    fields = {entry["technical_field"]: entry for entry in field_inventory_for("chatgpt-app")}

    assert fields["appearanceLightChromeTheme.fonts"]["field_category"] == "theme_structure"
    assert fields["appearanceDarkChromeTheme.fonts"]["field_category"] == "theme_structure"
    assert fields["appearanceLightChromeTheme.opaqueWindows"]["field_category"] == "display_property"
    assert fields["appearanceDarkChromeTheme.contrast"]["field_category"] == "display_property"


def test_github_copilot_inventory_marks_custom_seed_unsupported_and_preserves_a11y():
    from one_tone.inventory import expected_capabilities, field_inventory_for

    fields = {entry["technical_field"]: entry for entry in field_inventory_for("github-copilot")}

    assert fields["user_settings.appearance.theme.name"]["capability_status"] == "supported"
    assert fields["user_settings.appearance.theme.mode"]["capability_status"] == "supported"
    assert fields["user_settings.appearance.terminal.mode"]["capability_status"] == "supported"
    assert fields["user_settings.terminal.fontFamily"]["capability_status"] == "supported"
    assert fields["app_state.native-first-paint-theme-v1"]["capability_status"] == "supported"
    assert fields["user_settings.appearance.theme.highContrast"]["capability_status"] == "not-applicable"
    assert fields["app_state.theme-app-state-v1.state.uiFontScale"]["capability_status"] == "supported"
    assert fields["app_state.theme-app-state-v1.state.codeFontScale"]["capability_status"] == "supported"
    assert fields["custom.seedPalette"]["capability_status"] == "unsupported"

    color_only = expected_capabilities(("github-copilot",), has_color=True, typography=None)["github-copilot"]
    assert color_only["user_settings.terminal.fontFamily"] == "not-applicable"
    assert color_only["app_state.theme-app-state-v1.state.uiFontScale"] == "not-applicable"
    assert color_only["app_state.theme-app-state-v1.state.codeFontScale"] == "not-applicable"


def test_all_default_targets_have_complete_inventory_metadata():
    from one_tone.cli import DEFAULT_TARGETS
    from one_tone.github_copilot_presets import GITHUB_COPILOT_CATALOG_VERSION, THEME_SETTINGS_VERSION
    from one_tone.inventory import (
        _BASELINES,
        _EVIDENCE_SOURCES,
        _REFERENCE_THEMES,
        _SOURCES,
        field_inventory_for,
    )

    for target in DEFAULT_TARGETS:
        assert target in _SOURCES, target
        assert target in _BASELINES, target
        assert target in _REFERENCE_THEMES, target
        assert target in _EVIDENCE_SOURCES, target
        entries = field_inventory_for(target)
        assert entries, target

    copilot_entry = field_inventory_for("github-copilot")[0]
    assert copilot_entry["official_source"] == f"verified-github-copilot-user-settings-v{THEME_SETTINGS_VERSION}"
    assert f"v{GITHUB_COPILOT_CATALOG_VERSION}" in copilot_entry["version_baseline"]
    assert f"v{THEME_SETTINGS_VERSION}" in copilot_entry["version_baseline"]
    assert f"v{GITHUB_COPILOT_CATALOG_VERSION}" in copilot_entry["evidence_source"]
    assert f"v{THEME_SETTINGS_VERSION}" in copilot_entry["evidence_source"]

    dsh_entry = field_inventory_for("deepseek-harness")[0]
    assert "DeepSeek Harness" in dsh_entry["reference_theme"]
    assert "DeepSeek Harness" in dsh_entry["evidence_source"]
