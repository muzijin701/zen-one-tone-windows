from __future__ import annotations

import gzip
import io
import json
import subprocess
import tarfile
from pathlib import Path

import pytest

from one_tone.adapters.deepseek_harness import DeepSeekHarnessAdapter, _ARCHIVE
from one_tone.cli import _build_parser, _target_names, build_target_adapters
from one_tone.dsh_theme import DSH_BUNDLE, DSH_VERSION, theme_tokens
from one_tone.palette import contrast_ratio
from one_tone.plan import create_plan, load_plan, save_plan
from one_tone.transaction import TransactionStatus, TransactionStore, apply_plan


@pytest.fixture
def harness(tmp_path):
    exe = tmp_path / "program" / "DeepSeek Harness.exe"
    exe.parent.mkdir()
    exe.touch()
    resources = exe.parent / "resources"
    runtime = resources / "runtime" / "primary-runtime" / "runtime.json"
    runtime.parent.mkdir(parents=True)
    runtime.write_text(json.dumps({"desktopVersion": DSH_VERSION, "platform": "win32"}))
    (resources / "app.asar").touch()
    home = tmp_path / "home"
    profile = home / "profiles" / "desktop"
    profile.mkdir(parents=True)
    manifest = profile / "package.json"
    initial_manifest = {"dependencies": {}, "dsh": {"profile": {"bundles": ["@deepseek-ai/dsh-base"]}}}
    manifest.write_text(json.dumps(initial_manifest))
    patch = profile / "cordis.patch.yml"
    patch.write_text(json.dumps({"mode": "dark", "fontSize": 18}))
    commands = []
    failures = set()

    def run(command, **kwargs):
        assert kwargs["env"]["DSH_HOME"] == str(home)
        assert kwargs["env"]["ELECTRON_RUN_AS_NODE"] == "1"
        if command[1] == "-e":
            input_data = json.loads(kwargs["input"])
            data = json.loads(input_data["profile"] or "{}")
            current = {"row": bool(data), "config": bool(data), "preference": data.get("mode")}
            if input_data["action"] == "apply":
                data["mode"] = "system"
            if input_data["action"] == "restore":
                old = input_data["original"]["preference"]
                if old is None:
                    data.pop("mode", None)
                else:
                    data["mode"] = old
            payload = {"current": current, "text": json.dumps(data), "blocked": False, "overridden": False}
            return subprocess.CompletedProcess(command, 0, json.dumps(payload).encode(), b"")
        verb, selector, profile_name, action, argument, *flags = command[3:]
        assert (verb, selector, profile_name) == ("plugin", "--profile", "desktop")
        assert {"--config.offline=true", "--config.ignore-scripts=true"} <= set(flags)
        commands.append(action)
        package = profile / "node_modules" / DSH_BUNDLE
        state = json.loads(manifest.read_text())
        if action == "add":
            archive = Path(argument.removeprefix("file:"))
            assert archive.parent == profile
            package.mkdir(parents=True)
            with tarfile.open(fileobj=io.BytesIO(archive.read_bytes()), mode="r:gz") as tar:
                for entry in tar.getmembers():
                    (package / Path(entry.name).name).write_bytes(tar.extractfile(entry).read())
            state["dependencies"][DSH_BUNDLE] = argument
            state["dsh"]["profile"]["bundles"].append(DSH_BUNDLE)
        else:
            assert action == "remove"
            assert argument == DSH_BUNDLE
            for path in package.iterdir():
                path.unlink()
            package.rmdir()
            state["dependencies"].pop(DSH_BUNDLE)
            state["dsh"]["profile"]["bundles"].remove(DSH_BUNDLE)
        manifest.write_text(json.dumps(state))
        failed = action in failures or (action == "add" and archive.name in failures)
        return subprocess.CompletedProcess(command, int(failed), b"", b"")

    def adapter(instance=None, process="stopped", process_closer=None):
        return DeepSeekHarnessAdapter(
            home=home, executable=exe, target_instance=instance, runner=run,
            process_probe=process if callable(process) else lambda: (process, "fixture"),
            process_closer=process_closer,
        )

    return adapter, patch, manifest, commands, failures


def _preview(factory, tmp_path, seed="#22C55E"):
    adapter = factory()
    result = adapter.detect()
    assert result.status == "ok"
    instance = adapter.target_instance()
    plan = create_plan(seed, [adapter.target], target_instances={adapter.target: instance})
    save_plan(plan, tmp_path)
    return load_plan(plan.id, tmp_path), instance


def test_first_apply_repeat_and_rollback_preserve_other_settings(harness, tmp_path):
    factory, patch, manifest, commands, _ = harness
    plan, instance = _preview(factory, tmp_path)
    store = TransactionStore(tmp_path / "transactions")
    target = "deepseek-harness"
    adapter = factory(instance)
    assert commands == []
    first = apply_plan(plan, {target: adapter}, store, confirm=True)
    assert first.status == TransactionStatus.APPLIED
    assert commands == ["add"]
    assert json.loads(patch.read_text()) == {"mode": "system", "fontSize": 18}
    assert adapter.verify(plan).metadata["rendering_verification"] == "untested"

    next_plan, next_instance = _preview(factory, tmp_path, "#FF4400")
    second = apply_plan(next_plan, {target: factory(next_instance)}, store, confirm=True)
    assert second.status == TransactionStatus.APPLIED
    assert commands == ["add"]
    assert store.rollback(second.id, {target: factory(next_instance)}).status == TransactionStatus.ROLLED_BACK
    assert adapter.verify(plan).verified
    patch.write_text(json.dumps({"mode": "system", "fontSize": 22}))
    assert store.rollback(first.id, {target: adapter}).status == TransactionStatus.ROLLED_BACK
    assert commands == ["add", "remove"]
    assert json.loads(patch.read_text()) == {"mode": "dark", "fontSize": 22}
    assert not json.loads(manifest.read_text())["dependencies"]
    assert not list(patch.parent.glob("one-tone-*"))


def test_failed_install_compensates_and_live_app_is_skipped(harness, tmp_path):
    factory, patch, manifest, commands, failures = harness
    plan, instance = _preview(factory, tmp_path)
    target = "deepseek-harness"
    store = TransactionStore(tmp_path / "transactions")
    live = apply_plan(plan, {target: factory(instance, "running")}, store, confirm=True)
    assert live.results[target][-1]["status"] == "skipped"
    assert commands == []
    failures.add("add")
    failed = apply_plan(plan, {target: factory(instance)}, store, confirm=True)
    assert failed.status == TransactionStatus.FAILED
    assert failed.results[target][-1]["operation"] == "auto_rollback"
    assert failed.results[target][-1]["verified"]
    assert commands == ["add", "remove"]
    assert json.loads(patch.read_text())["mode"] == "dark"
    assert not json.loads(manifest.read_text())["dependencies"]


def test_accepts_same_bundle_with_different_gzip_encoding(harness, tmp_path):
    factory, patch, _, commands, _ = harness
    plan, instance = _preview(factory, tmp_path)
    store = TransactionStore(tmp_path / "transactions")
    target = "deepseek-harness"
    assert apply_plan(plan, {target: factory(instance)}, store, confirm=True).status == TransactionStatus.APPLIED
    archive = patch.parent / _ARCHIVE
    original = archive.read_bytes()
    payload = gzip.decompress(original)
    repacked = gzip.compress(payload, compresslevel=1, mtime=1)
    assert repacked != original
    archive.write_bytes(repacked)

    updated_plan, updated_instance = _preview(factory, tmp_path, "#F97316")
    assert updated_instance["install_bundle"] is False
    adapter = factory(updated_instance)
    assert apply_plan(updated_plan, {target: adapter}, store, confirm=True).status == TransactionStatus.APPLIED
    assert adapter.verify(updated_plan).verified
    assert commands == ["add"]
    assert archive.read_bytes() == repacked
    archive.write_bytes(repacked[:-1])
    assert factory().detect().status == "skipped"
    archive.write_bytes(gzip.compress(payload + b"unexpected data", mtime=0))
    assert factory().detect().status == "skipped"


def test_detect_conflicts_and_requires_frozen_instance(harness, tmp_path):
    factory, _, manifest, commands, _ = harness
    state = json.loads(manifest.read_text())
    state["dsh"]["profile"]["bundles"].append("dsh-any-background")
    manifest.write_text(json.dumps(state))
    assert factory().detect().status == "skipped"
    assert commands == []
    adapter = build_target_adapters(["deepseek-harness"], tmp_path, {})["deepseek-harness"]
    assert adapter.detect().status == "skipped"


@pytest.mark.parametrize("command", ["preview", "sync"])
def test_deepseek_harness_is_included_by_default(command):
    args = _build_parser().parse_args([command, "--seed-color", "#22C55E"])
    assert "deepseek-harness" in _target_names(args.targets)


def test_managed_shutdown_runs_only_for_writes(harness, tmp_path):
    factory, _, _, commands, _ = harness
    store = TransactionStore(tmp_path / "transactions")
    plan, instance = _preview(factory, tmp_path)
    target = "deepseek-harness"
    process = "running"

    def shutdown():
        nonlocal process
        commands.append("shutdown")
        process = "stopped"
        return True, "fixture closed"

    adapter = factory(instance, lambda: (process, "fixture"), shutdown)
    assert adapter.detect().status == "ok"
    assert not adapter.verify(plan).verified
    assert commands == []
    record = apply_plan(plan, {target: adapter}, store, confirm=True)
    assert record.status == TransactionStatus.APPLIED
    assert commands == ["shutdown", "add"]
    assert record.target_metadata[target]["process_shutdown"] == "fixture closed"
    process = "running"
    assert adapter.verify(plan).verified
    assert commands == ["shutdown", "add"]
    assert store.rollback(record.id, {target: adapter}).status == TransactionStatus.ROLLED_BACK
    assert commands == ["shutdown", "add", "shutdown", "remove"]


def test_shutdown_rechecks_exit_before_writing(harness, tmp_path):
    factory, _, _, commands, _ = harness
    plan, instance = _preview(factory, tmp_path)
    target = "deepseek-harness"
    store = TransactionStore(tmp_path / "transactions")
    for process in ("unknown", "running"):
        requests = []

        def shutdown():
            requests.append(True)
            return True, "fixture reports closed, process is still running"

        record = apply_plan(plan, {target: factory(instance, process, shutdown)}, store, confirm=True)
        assert record.results[target][-1]["status"] == "skipped"
        assert bool(requests) == (process == "running")
        assert commands == []


@pytest.mark.parametrize("seed", ["#000000", "#FFFFFF", "#FF0000", "#22C55E", "#00FFFF"])
def test_dsh_palette_contrast(seed):
    tokens = theme_tokens(create_plan(seed, ["deepseek-harness"]))
    for mode in ("light", "dark"):
        for background in ("alias-bg-base", "alias-bg-layer-2", "specific-sidebar-fill"):
            color = tokens[f"--dsw-{background}"][mode]
            for field, threshold in (("alias-label-primary", 7), ("alias-label-secondary", 4.5),
                                     ("alias-state-warn-label", 4.5), ("focus-ring-color", 3)):
                assert contrast_ratio(tokens[f"--dsw-{field}"][mode], color) >= threshold
        assert tokens["--dsw-menu-backdrop-filter"][mode] == "none"
        button_text = tokens["--dsw-alias-label-primary-foreground"][mode]
        for field in ("alias-brand-primary", "alias-button-primary-hover"):
            assert contrast_ratio(button_text, tokens[f"--dsw-{field}"][mode]) >= 4.5


def test_color_only_apply_preserves_existing_typography_tokens_and_verifies(harness, tmp_path):
    factory, patch, _, _, _ = harness
    target = "deepseek-harness"
    store = TransactionStore(tmp_path / "transactions")

    # 1. Apply a typography-only Plan first
    typo_adapter = factory()
    assert typo_adapter.detect().status == "ok"
    typo_instance = typo_adapter.target_instance()
    typo_plan = create_plan(
        None,
        [target],
        typography={"mono_font": "Cascadia Mono", "ui_font_size": 16},
        target_instances={target: typo_instance},
    )
    first = apply_plan(typo_plan, {target: factory(typo_instance)}, store, confirm=True)
    assert first.status == TransactionStatus.APPLIED

    # 2. Apply a color-only Plan afterwards: existing typography tokens must be preserved
    color_plan, color_instance = _preview(factory, tmp_path, "#008000")
    color_adapter = factory(color_instance)
    second = apply_plan(color_plan, {target: color_adapter}, store, confirm=True)
    assert second.status == TransactionStatus.APPLIED

    palette_path = patch.parent / "one-tone-theme.json"
    original_bytes = palette_path.read_bytes()
    written = json.loads(original_bytes.decode("utf-8"))
    assert written["tokens"]["--ds-font-family-code"] == {"light": "Cascadia Mono", "dark": "Cascadia Mono"}
    assert written["tokens"]["--dsh-content-font-size"] == {"light": "16px", "dark": "16px"}
    assert "--dsw-alias-bg-base" in written["tokens"]
    assert color_adapter.verify(color_plan).verified is True

    # Tampering with an unexpected non-typography token still fails verify
    tampered = json.loads(original_bytes.decode("utf-8"))
    tampered["tokens"]["--dsw-unexpected-token"] = {"light": "#000000", "dark": "#FFFFFF"}
    palette_path.write_text(json.dumps(tampered), encoding="utf-8")
    assert color_adapter.verify(color_plan).verified is False

    # Restore exact post-apply bytes and roll back color-only transaction -> original typography-only palette restored
    palette_path.write_bytes(original_bytes)
    assert store.rollback(second.id, {target: factory(color_instance)}).status == TransactionStatus.ROLLED_BACK
    restored = json.loads(palette_path.read_text(encoding="utf-8"))
    assert restored["tokens"]["--ds-font-family-code"] == {"light": "Cascadia Mono", "dark": "Cascadia Mono"}
    assert "--dsw-alias-bg-base" not in restored["tokens"]


@pytest.mark.parametrize("seed", [None, "#008000"])
def test_host_injects_all_typography_tokens_and_rejects_invalid_values(tmp_path, seed):
    import shutil
    from one_tone.dsh_theme import DSH_TYPOGRAPHY_TOKENS, validate_theme_tokens

    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is required to run the bundled host")
    host = Path(__file__).resolve().parents[2] / "plugin/skills/zen-one-tone-windows/src/one_tone/dsh_bundle/host.js"
    plan = create_plan(seed, ["deepseek-harness"], typography={
        "mono_font": "Cascadia Mono", "sans_font": "Noto Sans SC", "ui_font_size": 16, "code_font_size": 14,
    })
    tokens = theme_tokens(plan)
    assert set(DSH_TYPOGRAPHY_TOKENS) <= tokens.keys()
    script = """
        import { apply } from '%s'
        const table = []
        apply({ profileContext: {name: 'desktop', dir: process.argv[1]},
                on: (name, cb) => cb(table) })
        console.log(JSON.stringify(table))
    """ % host.as_uri()

    def inject(values):
        (tmp_path / "one-tone-theme.json").write_text(json.dumps({"schema": 1, "tokens": values}))
        return json.loads(subprocess.check_output([node, "--input-type=module", "-e", script, str(tmp_path)]))

    assert inject(tokens) == [{"kind": "global", "name": "__ONE_TONE_DSH_PALETTE__", "value": tokens}]
    for name, value in (("--dsh-code-font-size", "huge"), ("--dsw-font-mono", "x; color:red"),
                        ("--dsw-unknown", "#ABCDEF"), ("--dsh-code-font-size", "99px")):
        invalid = {**tokens, name: {"light": value, "dark": value}}
        assert not inject(invalid)
        with pytest.raises(ValueError):
            validate_theme_tokens(invalid)


@pytest.mark.parametrize("fail_upgrade", [False, True])
def test_trusted_legacy_bundle_upgrade_and_rollback(harness, tmp_path, fail_upgrade):
    from one_tone.adapters.deepseek_harness import _FILES

    factory, patch, manifest, commands, failures = harness
    profile = patch.parent
    old_archive = profile / "one-tone-dsh-theme-0.1.0.tgz"
    fixture = Path(__file__).parent / "fixtures/harness-v0.1.0"
    package = profile / "node_modules" / DSH_BUNDLE
    package.mkdir(parents=True)
    with tarfile.open(old_archive, "w:gz", format=tarfile.USTAR_FORMAT) as tar:
        for name in ("package.json", "cordis.patch.yml", "host.js", "client.js"):
            source = fixture / name if (fixture / name).exists() else _FILES / name
            data = source.read_bytes()
            item = tarfile.TarInfo(f"package/{name}")
            item.size = len(data)
            tar.addfile(item, io.BytesIO(data))
            (package / name).write_bytes(data)
    state = json.loads(manifest.read_text())
    state["dependencies"][DSH_BUNDLE] = f"file:{old_archive.as_posix()}"
    state["dsh"]["profile"]["bundles"].append(DSH_BUNDLE)
    manifest.write_text(json.dumps(state))
    palette = profile / "one-tone-theme.json"
    palette.write_text('{"schema":1,"tokens":{"--dsw-alias-bg-base":{"light":"#FEFEFE","dark":"#020202"}}}')
    before = palette.read_bytes()
    plan, instance = _preview(factory, tmp_path)
    assert instance["upgrade_from_sha256"] and instance["install_bundle"]
    assert not commands
    store = TransactionStore(tmp_path / "tx")
    adapters = {"deepseek-harness": factory(instance)}
    if fail_upgrade:
        failures.add(_ARCHIVE)
    record = apply_plan(plan, adapters, store, confirm=True)
    if fail_upgrade:
        assert record.status == TransactionStatus.FAILED
        assert record.results["deepseek-harness"][-1]["operation"] == "auto_rollback"
        assert record.results["deepseek-harness"][-1]["verified"]
    else:
        assert record.status == TransactionStatus.APPLIED
        assert commands == ["remove", "add"]
        assert json.loads((package / "package.json").read_text())["version"] == "0.2.0"
        assert store.rollback(record.id, adapters).status == TransactionStatus.ROLLED_BACK
    assert commands == ["remove", "add", "remove", "add"]
    assert (package / "host.js").read_bytes() == (fixture / "host.js").read_bytes()
    assert palette.read_bytes() == before
    assert json.loads(manifest.read_text()) == state
    (package / "host.js").write_text("modified")
    assert factory().detect().status == "skipped"
