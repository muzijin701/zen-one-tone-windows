import importlib.util
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]

BILINGUAL_PAIRS = (
    ("README.md", "README.en.md"),
    ("CHANGELOG.md", "CHANGELOG.en.md"),
    ("GLOSSARY.md", "GLOSSARY.en.md"),
    ("plugin/README.md", "plugin/README.en.md"),
    ("docs/README.md", "docs/README.en.md"),
    ("docs/supported-apps.md", "docs/supported-apps.en.md"),
    ("docs/architecture.md", "docs/architecture.en.md"),
    ("docs/testing.md", "docs/testing.en.md"),
    ("docs/theme-field-coverage-evidence.md", "docs/theme-field-coverage-evidence.en.md"),
    ("docs/adr/README.md", "docs/adr/README.en.md"),
    ("docs/adr/0028-decoupled-typography-and-non-admin-scaling.md", "docs/adr/0028-decoupled-typography-and-non-admin-scaling.en.md"),
    ("docs/adr/0029-oklch-tonal-ramp-dual-mode-palette.md", "docs/adr/0029-oklch-tonal-ramp-dual-mode-palette.en.md"),
    ("docs/specs/2026-12-23-typography-and-display-scaling.md", "docs/specs/2026-12-23-typography-and-display-scaling.en.md"),
    ("docs/agents/domain.md", "docs/agents/domain.en.md"),
    ("docs/agents/issue-tracker.md", "docs/agents/issue-tracker.en.md"),
    ("docs/agents/triage-labels.md", "docs/agents/triage-labels.en.md"),
    ("tests/README.md", "tests/README.en.md"),
)

MARKDOWN_LINK = re.compile(r"!?\[[^\]]+\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCED_BLOCK = re.compile(r"(^|\n)(`{3,}|~{3,})[^\n]*\n.*?\n\2[ \t]*(?=\n|$)", re.DOTALL)


def _load_release_notes_module():
    script = ROOT / "scripts/extract_release_notes.py"
    spec = importlib.util.spec_from_file_location("extract_release_notes", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_bilingual_docs_exist_and_cross_link():
    for zh_rel, en_rel in BILINGUAL_PAIRS:
        zh = ROOT / zh_rel
        en = ROOT / en_rel
        assert zh.is_file(), zh_rel
        assert en.is_file(), en_rel
        zh_head = "\n".join(zh.read_text(encoding="utf-8").splitlines()[:6])
        en_head = "\n".join(en.read_text(encoding="utf-8").splitlines()[:6])
        assert f"({en.name})" in zh_head, f"{zh_rel} missing link to {en.name}"
        assert f"({zh.name})" in en_head, f"{en_rel} missing link to {zh.name}"


def test_no_legacy_context_md_remains():
    assert not (ROOT / "CONTEXT.md").exists()
    this_file = Path(__file__).resolve()
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.resolve() == this_file:
            continue
        if any(part in {".git", ".venv", ".pytest_cache", "__pycache__"} for part in path.parts):
            continue
        if path.suffix.lower() not in {".md", ".py", ".yml", ".yaml", ".json", ".toml"}:
            continue
        text = path.read_text(encoding="utf-8")
        assert "CONTEXT.md" not in text, f"Stale CONTEXT.md reference in {path.relative_to(ROOT)}"


def test_core_docs_have_no_broken_relative_links():
    docs_to_check = [ROOT / "AGENTS.md"]
    for zh_rel, en_rel in BILINGUAL_PAIRS:
        docs_to_check.extend((ROOT / zh_rel, ROOT / en_rel))

    for doc in docs_to_check:
        text = FENCED_BLOCK.sub("\n", doc.read_text(encoding="utf-8"))
        for match in MARKDOWN_LINK.finditer(text):
            target = match.group(1)
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            rel_path = target.split("#", 1)[0]
            if not rel_path:
                continue
            resolved = (doc.parent / rel_path).resolve()
            assert resolved.exists(), f"Broken link {target!r} in {doc.relative_to(ROOT)}"


def test_changelog_matches_plugin_and_skill_versions():
    assert (ROOT / "LICENSE").is_file()
    manifest = json.loads((ROOT / "plugin/plugin.json").read_text(encoding="utf-8"))
    claude = json.loads((ROOT / "plugin/.claude-plugin/plugin.json").read_text(encoding="utf-8"))
    root_project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    runtime = tomllib.loads((ROOT / "plugin/skills/zen-one-tone-windows/pyproject.toml").read_text(encoding="utf-8"))
    version = manifest["version"]
    assert claude["version"] == version
    assert root_project["project"]["version"] == version
    assert runtime["project"]["version"] == version

    heading_pattern = re.compile(rf"^## v{re.escape(version)} \(\d{{4}}-\d{{2}}-\d{{2}}\)$", re.MULTILINE)
    for changelog in (ROOT / "CHANGELOG.md", ROOT / "CHANGELOG.en.md"):
        assert changelog.is_file()
        assert heading_pattern.search(changelog.read_text(encoding="utf-8")), (
            f"{changelog.name} missing heading for v{version}"
        )


def test_extract_release_notes_script_succeeds_for_current_version(tmp_path):
    module = _load_release_notes_module()
    manifest = json.loads((ROOT / "plugin/plugin.json").read_text(encoding="utf-8"))
    tag = f"v{manifest['version']}"

    notes = module.build_release_notes(ROOT, tag)
    assert notes.startswith("## 简体中文\n\n")
    assert "\n\n## English\n\n" in notes
    assert notes.index("## 简体中文") < notes.index("## English")

    output_file = tmp_path / "release-notes.md"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/extract_release_notes.py"), tag, str(output_file)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert output_file.read_text(encoding="utf-8") == notes


def test_extract_release_notes_rejects_invalid_and_mismatched_tags(tmp_path):
    module = _load_release_notes_module()

    with pytest.raises(ValueError, match="Expected a version tag"):
        module.build_release_notes(ROOT, "0.2.0")

    with pytest.raises(ValueError, match="version must match"):
        module.build_release_notes(ROOT, "v9.9.9")

    empty_changelog = tmp_path / "CHANGELOG.md"
    empty_changelog.write_text("# Changelog\n\n## [Unreleased]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="must contain one nonempty section"):
        module.extract_version_notes(empty_changelog, "v0.2.0")


def test_target_docs_and_evidence_match_runtime_metadata():
    from one_tone.cli import DEFAULT_TARGETS
    from one_tone.github_copilot_presets import GITHUB_COPILOT_CATALOG_VERSION, THEME_SETTINGS_VERSION
    from one_tone.inventory import _INVENTORY_VERSION
    from one_tone.plan import APPEARANCE_POLICY

    targets_doc = (ROOT / "plugin/skills/zen-one-tone-windows/references/targets.md").read_text(encoding="utf-8")
    assert f"`{_INVENTORY_VERSION}`" in targets_doc

    skill_doc = (ROOT / "plugin/skills/zen-one-tone-windows/SKILL.md").read_text(encoding="utf-8")
    assert "cursor" not in DEFAULT_TARGETS
    for target in DEFAULT_TARGETS:
        assert f"`{target}`" in skill_doc, f"SKILL.md missing default target {target}"
        assert f"`{target}`" in targets_doc, f"targets.md missing default target {target}"

    expected_policy = APPEARANCE_POLICY["revision"]
    expected_copilot_version = f"v{GITHUB_COPILOT_CATALOG_VERSION}"
    expected_copilot_schema = f"verified-github-copilot-user-settings-v{THEME_SETTINGS_VERSION}"
    for rel in ("docs/theme-field-coverage-evidence.md", "docs/theme-field-coverage-evidence.en.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert expected_policy in text, f"{rel} missing policy {expected_policy}"
        assert _INVENTORY_VERSION in text, f"{rel} missing inventory {_INVENTORY_VERSION}"
        assert expected_copilot_version in text, f"{rel} missing Copilot {expected_copilot_version}"
        assert expected_copilot_schema in text, f"{rel} missing Copilot schema {expected_copilot_schema}"
        assert "DeepSeek Harness" in text, f"{rel} missing DeepSeek Harness"
