def test_package_exposes_version():
    import json
    import tomllib
    from pathlib import Path

    import one_tone

    plugin = Path("plugin")
    manifest = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
    skill = plugin / "skills/zen-one-tone-windows"
    project = tomllib.loads((skill / "pyproject.toml").read_text(encoding="utf-8"))
    assert one_tone.__version__ == manifest["version"] == project["project"]["version"]


def test_terminal_diagnostic_emits_representative_output_without_files(tmp_path):
    import subprocess
    import sys
    from pathlib import Path

    script = Path("plugin/skills/zen-one-tone-windows/scripts/terminal_readability_sample.py").resolve()
    result = subprocess.run([sys.executable, str(script)], cwd=tmp_path, capture_output=True, text=True, check=True)
    for sequence in ("\x1b[39;40m", "\x1b[37;40m", "\x1b[38;5;", "\x1b[38;2;", "\x1b[2m", "\x1b[7m"):
        assert sequence in result.stdout
    assert "selection" in result.stdout
    assert not list(tmp_path.iterdir())


def test_readme_documents_full_adapter_boundaries():
    from pathlib import Path

    text = Path("README.md").read_text(encoding="utf-8")
    supported = Path("docs/supported-apps.md").read_text(encoding="utf-8")
    skill = Path("plugin/skills/zen-one-tone-windows/SKILL.md").read_text(encoding="utf-8")
    assert "Windows 10 22H2+" in text
    assert "Windows 11 22H2+" in text
    assert "rollback --latest" in text
    assert "壁纸" in text
    assert "(docs/supported-apps.md)" in text
    assert "八步" not in text
    for token in ("partial", "ok", "failed", "skipped", "DeepSeek Harness", "MATLAB", "GitHub Copilot"):
        assert token in supported
    for token in ("Preview", "Apply", "Verify", "Rollback", "Plan"):
        assert token in skill


def test_skill_package_contains_runtime_and_launcher():
    from pathlib import Path

    root = Path("plugin/skills/zen-one-tone-windows")
    assert "run_one_tone.py" in (root / "SKILL.md").read_text(encoding="utf-8")
    assert (root / "pyproject.toml").is_file()
    assert (root / "src/one_tone/cli.py").is_file()
    assert (root / "scripts/run_one_tone.py").is_file()
    assert (root / "examples/preview-request.md").is_file()


def test_distributable_skill_does_not_depend_on_plugin_root():
    from pathlib import Path

    script = (Path("plugin/skills/zen-one-tone-windows") / "scripts/run_one_tone.py").read_text(encoding="utf-8")
    assert "plugins/zen-one-tone-windows/src" not in script
    assert "Path(__file__).resolve().parents[1]" in script


def test_launcher_uses_skill_root_as_uv_project():
    from pathlib import Path

    script = (Path("plugin/skills/zen-one-tone-windows") / "scripts/run_one_tone.py").read_text(encoding="utf-8")
    assert "skill_root = Path(__file__).resolve().parents[1]" in script
    assert '"--project", str(skill_root)' in script


def test_agents_documents_current_scope():
    from pathlib import Path

    agents = Path("AGENTS.md").read_text(encoding="utf-8")
    assert "Preview → Apply → Verify → Rollback" in agents
    assert "GLOSSARY.md" in agents
    assert "docs/architecture.md" in agents
    assert "docs/testing.md" in agents
    assert "目标失败只补偿该目标" in agents
    assert "references/targets.md" in agents
    assert "docs/supported-apps.md" in agents


def test_root_project_is_test_only_and_skill_owns_cli():
    import tomllib
    from pathlib import Path

    root = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    skill = tomllib.loads(
        Path("plugin/skills/zen-one-tone-windows/pyproject.toml")
        .read_text(encoding="utf-8")
    )

    assert root["tool"]["uv"]["package"] is False
    assert "scripts" not in root["project"]
    assert root["tool"]["pytest"]["ini_options"]["pythonpath"] == [
        "plugin/skills/zen-one-tone-windows/src"
    ]
    assert skill["project"]["scripts"]["one-tone"] == "one_tone.cli:main"


def test_packaged_skill_preserves_explicit_invocation():
    from pathlib import Path

    skill = Path("plugin/skills/zen-one-tone-windows")
    assert "disable-model-invocation: true" in (skill / "SKILL.md").read_text(encoding="utf-8")
    metadata = (skill / "agents/openai.yaml").read_text(encoding="utf-8")
    assert "allow_implicit_invocation: false" in metadata
    assert "default_prompt:" in metadata

def test_readmes_document_root_and_skill_runtime_commands():
    from pathlib import Path

    root_readme = Path("README.md").read_text(encoding="utf-8")
    root_readme_en = Path("README.en.md").read_text(encoding="utf-8")
    plugin_readme = Path("plugin/README.md").read_text(encoding="utf-8")
    developer_docs = Path("docs/README.md").read_text(encoding="utf-8")
    assert "(docs/README.md)" in root_readme
    assert "(docs/README.en.md)" in root_readme_en
    assert "uv run --project plugin/skills/zen-one-tone-windows one-tone --help" in developer_docs
    assert "python .\\scripts\\run_one_tone.py preview" in developer_docs
    assert "(skills/zen-one-tone-windows/SKILL.md)" in plugin_readme
    assert "rollback --latest" in plugin_readme
