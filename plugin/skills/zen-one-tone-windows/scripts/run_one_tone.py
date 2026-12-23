from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

_VERBOSE_META_KEYS = frozenset({"field_inventory", "field_groups", "field_capabilities", "generated_values"})
_VERBOSE_TOP_KEYS = frozenset({"field_inventory", "field_capabilities"})


def _compact_metadata(metadata: Any) -> Any:
    if not isinstance(metadata, dict):
        return metadata
    return {key: value for key, value in metadata.items() if key not in _VERBOSE_META_KEYS}


def _compact_payload(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload
    compact = {key: value for key, value in payload.items() if key not in _VERBOSE_TOP_KEYS}
    for list_key in ("targets", "verify_targets"):
        items = compact.get(list_key)
        if isinstance(items, list):
            compact[list_key] = [
                {**item, "metadata": _compact_metadata(item.get("metadata"))}
                if isinstance(item, dict) and "metadata" in item
                else item
                for item in items
            ]
    return compact


def main(argv: list[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    verbose = "--verbose" in raw_args
    args = [arg for arg in raw_args if arg != "--verbose"]
    if "--output" not in args:
        args.extend(["--output", "json"])
    skill_root = Path(__file__).resolve().parents[1]
    cmd = ["uv", "run", "--project", str(skill_root), "one-tone", *args]
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    if verbose or ("--output" in args and args[args.index("--output") + 1 : args.index("--output") + 2] == ["human"]):
        return subprocess.run(cmd, env=env, check=False).returncode

    completed = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    if completed.stdout:
        try:
            payload = json.loads(completed.stdout)
            sys.stdout.write(json.dumps(_compact_payload(payload), ensure_ascii=False, indent=2) + "\n")
        except json.JSONDecodeError:
            sys.stdout.write(completed.stdout)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
