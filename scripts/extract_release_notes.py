"""Validate release metadata and assemble Chinese and English release notes."""

import argparse
import json
import re
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION_TAG = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+")
RELEASE_HEADING = re.compile(r"## (v[0-9]+\.[0-9]+\.[0-9]+) \([0-9]{4}-[0-9]{2}-[0-9]{2}\)")


def extract_version_notes(changelog: Path, tag: str) -> str:
    sections = re.split(r"^## ", changelog.read_text(encoding="utf-8"), flags=re.MULTILINE)
    matches = []
    for section in sections[1:]:
        heading, _, body = section.partition("\n")
        match = RELEASE_HEADING.fullmatch(f"## {heading}")
        if match and match[1] == tag:
            matches.append(body.strip())
    if len(matches) != 1 or not matches[0]:
        raise ValueError(f"{changelog.name} must contain one nonempty section for {tag}")
    return matches[0]


def build_release_notes(root: Path, tag: str) -> str:
    if not VERSION_TAG.fullmatch(tag):
        raise ValueError(f"Expected a version tag like v0.2.0, got {tag!r}")

    for path in ("plugin/plugin.json", "plugin/.claude-plugin/plugin.json"):
        manifest = json.loads((root / path).read_text(encoding="utf-8"))
        if manifest.get("version") != tag[1:]:
            raise ValueError(f"{path} version must match {tag}")
    for toml_path in ("pyproject.toml", "plugin/skills/zen-one-tone-windows/pyproject.toml"):
        with (root / toml_path).open("rb") as file:
            project = tomllib.load(file)
        if project["project"].get("version") != tag[1:]:
            raise ValueError(f"{toml_path} version must match {tag}")

    chinese = extract_version_notes(root / "CHANGELOG.md", tag)
    english = extract_version_notes(root / "CHANGELOG.en.md", tag)
    return f"## 简体中文\n\n{chinese}\n\n## English\n\n{english}\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="Existing tag in vMAJOR.MINOR.PATCH format")
    parser.add_argument("output", type=Path, help="Path to the generated Markdown")
    args = parser.parse_args()
    try:
        notes = build_release_notes(ROOT, args.tag)
        args.output.write_text(notes, encoding="utf-8", newline="\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
