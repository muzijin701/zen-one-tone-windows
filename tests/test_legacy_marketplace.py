import json
from pathlib import Path


def test_legacy_marketplace_points_to_plugin():
    payload = json.loads(Path(".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    assert payload["name"] == "zen-computer-marketplace"
    (entry,) = payload["plugins"]
    assert entry["name"] == "zen-one-tone-windows"
    assert entry["source"] == "./plugin"

    for filename in ("README.md", "README.en.md"):
        instructions = Path(filename).read_text(encoding="utf-8")
        assert "https://github.com/muzijin701/agent-plugin-marketplace" in instructions
        assert f"{entry['name']}@agent-plugin-marketplace" in instructions
        assert f"{entry['name']}@{payload['name']}" in instructions
    assert ".claude-plugin/marketplace.json" in Path("README.md").read_text(encoding="utf-8")


def test_redundant_host_marketplaces_are_removed():
    for removed in (".agents", ".github/plugin", ".grok-plugin", ".cursor-plugin"):
        assert not Path(removed).exists(), removed
