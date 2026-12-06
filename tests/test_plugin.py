import json
from pathlib import Path


def test_plugin_scaffold_is_present():
    root = Path("plugin")
    manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert manifest["name"] == "zen-one-tone-windows"
    assert manifest["homepage"] == "https://github.com/muzijin701/zen-one-tone-windows"
    assert manifest["repository"] == "https://github.com/muzijin701/zen-one-tone-windows"
    assert manifest["license"] == "MIT"
    assert manifest["author"] == {"name": "muzijin701", "url": "https://github.com/muzijin701"}
    assert isinstance(manifest["keywords"], list) and manifest["keywords"]
    interface = manifest["extensions"]["com.openai"]["interface"]
    assert interface["displayName"] == "统一 Windows 主题"
    assert interface["websiteURL"] == manifest["homepage"]
    assert interface["capabilities"] == ["Write", "Automation"]
    assert interface["brandColor"].startswith("#") and len(interface["brandColor"]) == 7
    assert isinstance(interface["defaultPrompt"], list) and len(interface["defaultPrompt"]) >= 2
    assert all(isinstance(prompt, str) and prompt.strip() for prompt in interface["defaultPrompt"])
    claude_manifest = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert claude_manifest["name"] == manifest["name"]
    assert claude_manifest["version"] == manifest["version"]
    assert claude_manifest["author"] == manifest["author"]
    for removed in (".cursor-plugin", ".grok-plugin", ".codex-plugin"):
        assert not (root / removed).exists(), removed
    assert [path.name for path in (root / "skills").iterdir() if path.is_dir()] == [manifest["name"]]
    assert not (root / "pyproject.toml").exists()
    assert not (root / "src").exists()
    assert (root / "skills/zen-one-tone-windows/SKILL.md").is_file()
    assert (root / "skills/zen-one-tone-windows/agents/openai.yaml").is_file()
    assert (root / "skills/zen-one-tone-windows/references/targets.md").is_file()
    assert (root / "skills/zen-one-tone-windows/examples/preview-request.md").is_file()
    assert not (root / "examples").exists()
    assert not (root / "skills/zen-one-tone-windows/references/workflow.md").exists()
    assert not (root / "skills/zen-one-tone-windows/references/target-matrix.md").exists()
    assert (root / "skills/zen-one-tone-windows/scripts/run_one_tone.py").is_file()
    assert not list((root / "skills/zen-one-tone-windows/scripts").glob("*.ps1"))


def test_skill_package_does_not_include_repository_tests_or_archive():
    plugin = Path("plugin")
    skill = plugin / "skills/zen-one-tone-windows"
    for root in (plugin, skill):
        assert not (root / "tests").exists()
        assert not (root / "docs").exists()


def test_generated_runtime_directories_are_ignored():
    ignore = Path(".gitignore")
    assert ignore.is_file()
    text = ignore.read_text(encoding="utf-8")
    assert ".one-tone/" in text
    assert "__pycache__/" in text
    assert ".pytest_cache/" in text

def test_plugin_declares_bundled_logo_variants():
    root = Path("plugin")
    portable = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    interface = portable["extensions"]["com.openai"]["interface"]
    claude = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))

    assert interface["composerIcon"] == interface["logo"] == claude["icon"] == "./assets/logo.png"
    assert interface["logoDark"] == "./assets/logo-dark.png"
    for relative in (interface["logo"], interface["logoDark"]):
        with (root / relative).open("rb") as asset:
            assert asset.read(8) == b"\x89PNG\r\n\x1a\n"


def test_repository_test_layout_is_documented():
    root_readme = Path("README.md").read_text(encoding="utf-8")
    root_readme_en = Path("README.en.md").read_text(encoding="utf-8")
    plugin_readme = Path("plugin/README.md").read_text(encoding="utf-8")
    plugin_readme_en = Path("plugin/README.en.md").read_text(encoding="utf-8")
    assert "(docs/README.md)" in root_readme
    assert "(docs/README.en.md)" in root_readme_en
    assert "独立 Skill" in plugin_readme
    assert "(skills/zen-one-tone-windows/SKILL.md)" in plugin_readme
    assert "DeepSeek Harness" in plugin_readme
    assert "DeepSeek Harness" in plugin_readme_en
    assert Path("tests/README.md").is_file()
    assert Path("tests/README.en.md").is_file()
    assert Path("tests/test_docs_layout.py").is_file()
    assert Path("docs/README.md").is_file()
    assert Path("docs/README.en.md").is_file()
    assert Path("tests/runtime/test_palette.py").is_file()


def test_repository_uses_public_marketplace():
    for removed in (".claude-plugin/marketplace.json", ".agents", ".github/plugin", ".grok-plugin", ".cursor-plugin"):
        assert not Path(removed).exists(), removed

    for filename in ("README.md", "README.en.md"):
        instructions = Path(filename).read_text(encoding="utf-8")
        assert "https://github.com/muzijin701/agent-plugin-marketplace" in instructions
        assert instructions.index("skills add ") < instructions.index("agent-plugin-marketplace")
        assert "skills update zen-one-tone-windows -g" in instructions
        for cli, action, suffix in (
            ("codex", "add", "@agent-plugin-marketplace"),
            ("claude", "install", "@agent-plugin-marketplace"),
            ("copilot", "install", "@agent-plugin-marketplace"),
            ("grok", "install", ""),
        ):
            assert f"`{cli} plugin marketplace add muzijin701/agent-plugin-marketplace`" in instructions
            assert f"`{cli} plugin {action} zen-one-tone-windows{suffix}`" in instructions
        assert "https://github.com/muzijin701/zen-one-tone-windows.git" in instructions
        assert "https://github.com/muzijin701/zen-computer-marketplace" not in instructions
        assert "agy plugin install https://github.com/muzijin701/zen-one-tone-windows" in instructions
