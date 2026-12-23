from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import zlib
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Mapping

from ..dsh_theme import (
    DSH_BUNDLE,
    DSH_BUNDLE_VERSION,
    DSH_COLORS,
    DSH_INSTALL,
    DSH_MODE,
    DSH_SOLID,
    DSH_SUPPORTED_VERSIONS,
    validate_theme_tokens,
    DSH_VERSION,
    theme_tokens,
)
from ..plan import Plan
from ..storage import atomic_write_bytes
from .base import AdapterResult, close_windows_process, plan_capabilities, probe_windows_process, verify_unredirected_path

_FILES = Path(__file__).resolve().parents[1] / "dsh_bundle"
_EXECUTABLE = "DeepSeek Harness.exe"
_ARCHIVE = f"{DSH_BUNDLE}-{DSH_BUNDLE_VERSION}.tgz"
_LEGACY_ARCHIVE = f"{DSH_BUNDLE}-0.1.0.tgz"
# Canonical uncompressed tar digests for the released and dual-engine 0.1.0 packages.
_LEGACY_TAR_DIGESTS = {
    "4f424c6ac1221c319d58901fe860fbec094271e87b219b9798fd1261aeb96314",
    "7cbfcfbc0789a90ad1e35bc19f008179661197c9c69367c9f055a82de9151d72",
}
_CONFLICTS = {"dsh-any-background", "@dshthemes/ui", "dsh-theme-vivid"}
_BUNDLE_FILES = ("package.json", "cordis.patch.yml", "host.js", "client.js")


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=True, indent=2) + "\n").encode()


def _digest(data: bytes | None) -> str | None:
    return hashlib.sha256(data).hexdigest() if data is not None else None


def _read(path: Path, *, optional: bool = False) -> bytes | None:
    if optional and not path.exists() and not path.is_symlink():
        return None
    valid, _, message = verify_unredirected_path(path, "DeepSeek Harness", require_file=True)
    if not valid:
        raise ValueError(message)
    return path.read_bytes()


def _bundle_tar_bytes(directory: Path = _FILES) -> bytes:
    tar_bytes = io.BytesIO()
    with tarfile.open(fileobj=tar_bytes, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for name in _BUNDLE_FILES:
            data = (directory / name).read_bytes()
            entry = tarfile.TarInfo(f"package/{name}")
            entry.size = len(data)
            entry.mode = 0o644
            tar.addfile(entry, io.BytesIO(data))
    return tar_bytes.getvalue()


def _bundle_bytes() -> bytes:
    return gzip.compress(_bundle_tar_bytes(), mtime=0)


def _archive_matches_bundle(archive: bytes | None, expected: bytes | None = None) -> bool:
    if archive is None:
        return False
    expected = expected or _bundle_tar_bytes()
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(archive), mode="rb") as stream:
            # Compare contents across gzip implementations and reject trailing payload.
            return stream.read(len(expected) + 1) == expected
    except (OSError, EOFError, zlib.error):
        return False


def _discover_executable() -> Path | None:
    if sys.platform != "win32":
        return None
    import winreg

    uninstall = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    found = set()
    for hive, key in (
        (winreg.HKEY_CURRENT_USER, uninstall),
        (winreg.HKEY_LOCAL_MACHINE, uninstall),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    ):
        try:
            with winreg.OpenKey(hive, key) as root:
                for index in range(winreg.QueryInfoKey(root)[0]):
                    try:
                        with winreg.OpenKey(root, winreg.EnumKey(root, index)) as entry:
                            if winreg.QueryValueEx(entry, "DisplayName")[0] == "DeepSeek Harness":
                                install = Path(winreg.QueryValueEx(entry, "InstallLocation")[0])
                                if install.is_absolute():
                                    found.add(install / _EXECUTABLE)
                    except OSError:
                        continue
        except OSError:
            continue
    return next(iter(found)) if len(found) == 1 else None


@contextmanager
def _profile_write_lock(profile: Path):
    if sys.platform != "win32":
        yield
        return
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.ReleaseMutex.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    name = "Local\\one-tone-deepseek-" + _digest(os.path.normcase(str(profile)).encode())
    handle = kernel.CreateMutexW(None, False, name)
    if not handle:
        raise OSError("Could not acquire the DeepSeek Harness profile lock")
    try:
        if kernel.WaitForSingleObject(handle, 0) not in {0, 0x80}:
            raise OSError("Another One-Tone operation is writing this DeepSeek Harness profile")
        try:
            yield
        finally:
            kernel.ReleaseMutex(handle)
    finally:
        kernel.CloseHandle(handle)


class DeepSeekHarnessAdapter:
    target = "deepseek-harness"

    def __init__(
        self,
        *,
        target_instance: Mapping[str, Any] | None = None,
        home: Path | None = None,
        executable: Path | None = None,
        runner=subprocess.run,
        process_probe=None,
        process_closer=None,
    ) -> None:
        self._frozen = dict(target_instance) if target_instance is not None else None
        if self._frozen and self._frozen.get("status") == "ok" and any(
            not isinstance(self._frozen.get(key), str) for key in ("home", "executable")
        ):
            self._frozen = {"status": "skipped", "reason": "Invalid frozen DeepSeek Harness instance"}
        self._instance = {}
        self._desktop_version: str = (
            str(self._frozen["version"])
            if self._frozen and self._frozen.get("status") == "ok" and isinstance(self._frozen.get("version"), str)
            else DSH_VERSION
        )
        self.home = Path(self._frozen["home"]) if self._frozen and self._frozen.get("status") == "ok" else home
        self.executable = (
            Path(self._frozen["executable"])
            if self._frozen and self._frozen.get("status") == "ok" else executable
        )
        self._run_command = runner
        self._process_probe = process_probe or (lambda: probe_windows_process(_EXECUTABLE))
        self._process_closer = process_closer
        if process_closer is None and process_probe is None and sys.platform == "win32":
            self._process_closer = lambda: close_windows_process(_EXECUTABLE, process_probe=self._process_probe)

    @property
    def profile(self) -> Path:
        return self.home / "profiles" / "desktop"

    @property
    def _asar_modules(self) -> Path:
        return self.executable.parent / "resources" / "app.asar" / "dsh" / "node_modules"

    def _runtime(self) -> None:
        if self.executable is None or self.home is None or self.executable.name.lower() != _EXECUTABLE.lower():
            raise ValueError("Official DeepSeek Harness Desktop installation was not found")
        for path, is_file in (
            (self.executable, True),
            (self.executable.parent / "resources" / "app.asar", True),
            (self.profile, False),
        ):
            valid, _, message = verify_unredirected_path(path, "DeepSeek Harness", require_file=is_file)
            if not valid:
                raise ValueError(message)
        version_file = self.executable.parent / "resources" / "runtime" / "primary-runtime" / "runtime.json"
        runtime = json.loads(_read(version_file))
        detected_version = runtime.get("desktopVersion")
        if detected_version not in DSH_SUPPORTED_VERSIONS or runtime.get("platform") != "win32":
            raise ValueError(f"DeepSeek Harness Desktop requires a supported Windows baseline ({', '.join(DSH_SUPPORTED_VERSIONS)})")
        self._desktop_version = str(detected_version)

    def _node(self, args: list[str], *, stdin: bytes = b"", timeout: int = 15) -> bytes:
        env = {key: value for key, value in os.environ.items()
               if key.upper() not in {"NODE_OPTIONS", "NODE_PATH", "DSH_HOME", "ELECTRON_RUN_AS_NODE"}}
        env.update(ELECTRON_RUN_AS_NODE="1", DSH_HOME=str(self.home))
        result = self._run_command(
            [str(self.executable), *args],
            input=stdin, capture_output=True, env=env, timeout=timeout, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or b"").decode("utf-8", errors="replace").strip()
            snippet = " | ".join(line.strip() for line in detail.splitlines() if line.strip())[:300]
            suffix = f": {snippet}" if snippet else ""
            raise ValueError(f"DeepSeek Harness runtime command failed with exit code {result.returncode}{suffix}")
        return result.stdout

    def _patch(self, profile: bytes | None, home: bytes | None, action="read", original=None) -> dict:
        payload = {
            "profile": (profile or b"").decode("utf-8-sig"),
            "home": (home or b"").decode("utf-8-sig"),
            "action": action,
            "original": original,
        }
        return json.loads(self._node(
            ["-e", (_FILES / "appearance.cjs").read_text(encoding="utf-8"), str(self._asar_modules / "yaml")],
            stdin=_json_bytes(payload),
        ))

    def _manager(self, verb: str, argument: str) -> None:
        self._guard()
        entry = self._asar_modules / "@deepseek-ai" / "dsh-desktop-host" / "lib" / "cli.js"
        self._node(["--expose-internals", str(entry), "plugin", "--profile", "desktop",
                    verb, argument, "--config.ignore-scripts=true", "--config.offline=true"], timeout=60)

    def _guard(self) -> None:
        self._runtime()
        state, _ = self._process_probe()
        if state != "stopped":
            raise ValueError("DeepSeek Harness is running or its exit could not be verified")

    def _prepare_write(self) -> str:
        self._runtime()
        state, detail = self._process_probe()
        if state == "stopped":
            return ""
        if state == "running" and self._process_closer is not None:
            closed, detail = self._process_closer()
            if closed:
                self._guard()
                return detail
        raise ValueError(f"Could not verify DeepSeek Harness exit before writing: {detail}")

    def _registration(self) -> tuple[bytes, bool, bool, set[str]]:
        raw = _read(self.profile / "package.json")
        manifest = json.loads(raw)
        selected = manifest.get("dsh", {}).get("profile", {}).get("bundles")
        dependencies = manifest.get("dependencies", {})
        if not isinstance(selected, list) or not all(isinstance(name, str) for name in selected) or not isinstance(dependencies, dict):
            raise ValueError("Invalid DeepSeek Harness desktop manifest")
        return raw, DSH_BUNDLE in selected, DSH_BUNDLE in dependencies, set(selected)

    def _installed_tar(self) -> bytes | None:
        package = self.profile / "node_modules" / DSH_BUNDLE
        if not verify_unredirected_path(package.parent, "DeepSeek Harness node_modules")[0] or not package.exists():
            return None
        resolved = package.resolve(strict=True)
        if not resolved.is_relative_to(package.parent.resolve()):
            return None
        for name in _BUNDLE_FILES:
            path = resolved / name
            if not path.is_file() or path.is_symlink() or path.stat().st_size > 128 * 1024:
                return None
        return _bundle_tar_bytes(resolved)

    def _installed(self) -> bool:
        return self._installed_tar() == _bundle_tar_bytes()

    def _legacy_digest(self, manifest: bytes) -> str | None:
        archive = self.profile / _LEGACY_ARCHIVE
        pinned = json.loads(manifest)["dependencies"].get(DSH_BUNDLE)
        if not isinstance(pinned, str) or not pinned.startswith("file:") or (
            self.profile / pinned.removeprefix("file:")
        ) != archive:
            return None
        installed = self._installed_tar()
        if _digest(installed) not in _LEGACY_TAR_DIGESTS:
            return None
        data = _read(archive)
        return _digest(data) if _archive_matches_bundle(data, installed) else None

    def _inspect(self) -> dict:
        self._runtime()
        manifest, enabled, dependency, selected = self._registration()
        if _CONFLICTS & selected:
            raise ValueError("A known competing DeepSeek Harness theme bundle is enabled")
        profile = _read(self.profile / "cordis.patch.yml", optional=True)
        home = _read(self.home / "cordis.patch.yml", optional=True)
        mode = self._patch(profile, home)
        if mode["blocked"]:
            raise ValueError("Unsupported or disabled theme entries in the Cordis patch")
        archive = _read(self.profile / _ARCHIVE, optional=True)
        palette = _read(self.profile / "one-tone-theme.json", optional=True)
        ready = enabled and dependency and self._installed()
        if ready and not _archive_matches_bundle(archive):
            raise ValueError("The installed One-Tone bundle has no matching local archive")
        upgrade = None
        if not ready and enabled and dependency and archive is None:
            upgrade = self._legacy_digest(manifest)
        if not ready and not upgrade and (enabled or dependency or archive is not None or palette is not None):
            raise ValueError("Existing One-Tone bundle is disabled, modified, or incomplete")
        if palette is not None:
            obj = json.loads(palette)
            if not isinstance(obj, dict) or obj.get("schema") != 1:
                raise ValueError("Unknown One-Tone palette format")
        return {"manifest": manifest, "profile": profile, "home": home,
                "mode": mode, "palette": palette, "ready": ready, "upgrade": upgrade}

    def target_instance(self) -> dict[str, Any]:
        return self._instance

    def detect(self) -> AdapterResult:
        if self._frozen is not None and self._frozen.get("status") != "ok":
            return AdapterResult(self.target, "skipped", False, False, self._frozen.get("reason", "Missing frozen desktop instance"))
        try:
            if self._frozen is None:
                self.executable = self.executable or _discover_executable()
                self.home = self.home or Path(os.environ.get("DSH_HOME") or Path.home() / ".dsh")
                self.home = self.home.absolute()
            state = self._inspect()
            self._instance = {"status": "ok", "home": str(self.home), "executable": str(self.executable),
                              "version": self._desktop_version, "install_bundle": not state["ready"],
                              "bundle_sha256": _digest(_bundle_bytes())}
            if state["upgrade"]:
                self._instance["upgrade_from_sha256"] = state["upgrade"]
            if self._frozen is not None and self._instance != self._frozen:
                raise ValueError("DeepSeek Harness instance or bundle state changed. Run Preview again")
        except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError) as error:
            return AdapterResult(self.target, "skipped", False, False, str(error))
        message = "First Apply installs and enables the One-Tone theme bundle" if not state["ready"] else "One-Tone theme bundle is already installed"
        if state["upgrade"]:
            message = f"Apply upgrades the verified One-Tone theme bundle from 0.1.0 to {DSH_BUNDLE_VERSION}"
        return AdapterResult(
            self.target, "ok", False, False, message + ". Writes use managed process shutdown",
            version=self._desktop_version,
            metadata={"target_instance": self._instance, "set_system_mode": True, "managed_shutdown": True},
        )

    def snapshot(self, backup_dir: Path) -> AdapterResult:
        try:
            state = self._inspect()
            initial = {key: _digest(state[key]) for key in ("manifest", "profile", "home", "palette")}
            initial.update(instance=self._frozen or self._instance,
                           bundle_sha256=_digest(_bundle_bytes()), mode=state["mode"]["current"],
                           palette_bytes=state["palette"].hex() if state["palette"] is not None else None)
            atomic_write_bytes(backup_dir / "harness.json", _json_bytes(initial))
        except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError) as error:
            return AdapterResult(self.target, "failed", False, False, str(error))
        return AdapterResult(self.target, "ok", False, True, "Saved DeepSeek Harness theme state",
                             metadata={"target_instance": self._frozen or self._instance})

    def apply(self, plan: Plan) -> AdapterResult:
        return AdapterResult(self.target, "failed", False, False, "DeepSeek Harness Apply requires a Snapshot",
                             metadata={"aborted_before_write": True})

    def apply_with_backup(self, plan: Plan, backup_dir: Path) -> AdapterResult:
        try:
            self._runtime()
            with _profile_write_lock(self.profile):
                return self._apply_locked(plan, backup_dir)
        except (OSError, ValueError, TypeError, AttributeError) as error:
            return AdapterResult(self.target, "skipped", False, False, str(error), requires_user_action=True)

    def _apply_locked(self, plan: Plan, backup_dir: Path) -> AdapterResult:
        changed = False
        try:
            before = json.loads(_read(backup_dir / "harness.json"))
            state = self._inspect()
            if any(before[key] != _digest(state[key]) for key in ("manifest", "profile", "home", "palette")):
                raise ValueError("DeepSeek Harness state changed since Snapshot")
            instance = plan.target_instances.get(self.target)
            bundle = _bundle_bytes()
            if not instance or instance != (self._frozen or self._instance) or (
                before["instance"] != instance
                or instance.get("bundle_sha256") != _digest(bundle)
                or instance.get("install_bundle") != (not state["ready"])
                or instance.get("upgrade_from_sha256") != state["upgrade"]
            ):
                raise ValueError("Missing or mismatched frozen DeepSeek Harness instance")
            desired_tokens = theme_tokens(plan)
            if state["palette"] is not None:
                existing_obj = json.loads(state["palette"])
                if (
                    not isinstance(existing_obj, dict)
                    or existing_obj.get("schema") != 1
                    or not isinstance(existing_obj.get("tokens"), dict)
                ):
                    raise ValueError("Existing DeepSeek Harness palette JSON is invalid")
                merged_tokens = dict(existing_obj["tokens"])
                if plan.has_color:
                    for key in (*DSH_COLORS, DSH_SOLID):
                        merged_tokens.pop(key, None)
                merged_tokens.update(desired_tokens)
                final_tokens = merged_tokens
            else:
                final_tokens = desired_tokens
            validate_theme_tokens(final_tokens)
            palette = _json_bytes({"schema": 1, "tokens": final_tokens})
            patch = self._patch(state["profile"], state["home"], "apply")
            patched = patch["text"].encode()
            journal = {"palette": _digest(palette) if state["palette"] != palette else None,
                       "mode": plan.has_color and patch["current"]["preference"] != "system",
                       "install": not state["ready"]}
            shutdown = ""
            if any(journal.values()):
                try:
                    shutdown = self._prepare_write()
                except (OSError, ValueError, subprocess.SubprocessError) as error:
                    return AdapterResult(self.target, "skipped", False, False, str(error), requires_user_action=True)
            if journal["install"]:
                journal["archive"] = _ARCHIVE
            atomic_write_bytes(backup_dir / "harness-write.json", _json_bytes(journal))
            if journal["install"]:
                archive = self.profile / _ARCHIVE
                self._guard()
                if _read(archive, optional=True) is not None or _read(self.profile / "package.json") != state["manifest"]:
                    raise ValueError("DeepSeek Harness registration changed before installation")
                if state["upgrade"]:
                    if self._legacy_digest(state["manifest"]) != state["upgrade"]:
                        raise ValueError("Legacy Harness bundle changed before upgrade")
                    changed = True
                    self._manager("remove", DSH_BUNDLE)
                    self._guard()
                atomic_write_bytes(archive, bundle)
                changed = True
                self._manager("add", f"file:{archive.as_posix()}")
                _, enabled, dependency, _ = self._registration()
                if not (enabled and dependency and self._installed()):
                    raise ValueError("Harness did not register and enable the One-Tone bundle")
            for write, path, old, new in (
                (journal["palette"], self.profile / "one-tone-theme.json", state["palette"], palette),
                (journal["mode"], self.profile / "cordis.patch.yml", state["profile"], patched),
            ):
                if write:
                    self._guard()
                    if _read(path, optional=True) != old or _read(self.home / "cordis.patch.yml", optional=True) != state["home"]:
                        raise ValueError("DeepSeek Harness configuration changed before write")
                    atomic_write_bytes(path, new)
                    changed = True
        except (OSError, ValueError, TypeError, AttributeError, KeyError, subprocess.SubprocessError) as error:
            return AdapterResult(self.target, "failed", changed, False, str(error),
                                 metadata={"aborted_before_write": not changed})
        return AdapterResult(self.target, "ok", changed, False, "DeepSeek Harness theme saved for the next launch",
                             metadata={"process_shutdown": shutdown} if shutdown else {})

    def verify(self, plan: Plan) -> AdapterResult:
        if self._frozen is not None and self._frozen.get("status") != "ok":
            return AdapterResult(self.target, "skipped", False, False, self._frozen.get("reason", "Missing frozen desktop instance"))
        try:
            state = self._inspect()
            tokens = theme_tokens(plan)
            if not state["ready"] or state["palette"] is None:
                raise ValueError("DeepSeek Harness bundle or palette differs from the Plan")
            loaded_palette = json.loads(state["palette"])
            loaded_tokens = loaded_palette.get("tokens") if isinstance(loaded_palette, dict) else None
            if (
                not isinstance(loaded_palette, dict)
                or set(loaded_palette) != {"schema", "tokens"}
                or loaded_palette.get("schema") != 1
                or not isinstance(loaded_tokens, dict)
            ):
                raise ValueError("DeepSeek Harness bundle or palette differs from the Plan")
            validate_theme_tokens(loaded_tokens)
            if any(loaded_tokens.get(k) != v for k, v in tokens.items()):
                raise ValueError("DeepSeek Harness bundle or palette differs from the Plan")
            if plan.has_color:
                if state["mode"]["current"]["preference"] != "system":
                    raise ValueError("DeepSeek Harness desktop preference differs from the Plan")
        except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError) as error:
            return AdapterResult(self.target, "failed", False, False, str(error))
        overridden = plan.has_color and state["mode"]["overridden"]
        capabilities = plan_capabilities(self.target, plan, "verified")
        if overridden:
            capabilities[DSH_MODE] = "unsupported"
        generated = {**tokens, DSH_INSTALL: DSH_BUNDLE_VERSION}
        if plan.has_color:
            generated[DSH_MODE] = "system"
        return AdapterResult(
            self.target, "partial" if overridden else "ok", False, True,
            "Harness home overrides the desktop system preference" if overridden else "DeepSeek Harness configuration matches",
            metadata={"rendering_verification": "untested", "runtime_mount": "unverified", "field_capabilities": capabilities,
                      "generated_values": generated},
        )

    def rollback(self, backup_dir: Path, metadata: Mapping[str, Any] | None = None) -> AdapterResult:
        try:
            self._runtime()
            with _profile_write_lock(self.profile):
                return self._rollback_locked(backup_dir)
        except (OSError, ValueError, TypeError, AttributeError) as error:
            return AdapterResult(self.target, "failed", False, False, str(error))

    def _rollback_locked(self, backup_dir: Path) -> AdapterResult:
        changed = False
        try:
            before = json.loads(_read(backup_dir / "harness.json"))
            if not before["instance"] or before["instance"] != (self._frozen or self._instance):
                raise ValueError("DeepSeek Harness Snapshot belongs to a different instance")
            journal = json.loads(_read(backup_dir / "harness-write.json"))
            palette_file = self.profile / "one-tone-theme.json"
            mode_file = self.profile / "cordis.patch.yml"
            archive_name = journal.get("archive", _LEGACY_ARCHIVE)
            if archive_name not in (_ARCHIVE, _LEGACY_ARCHIVE):
                raise ValueError("Unrecognized Harness archive")
            archive = self.profile / archive_name
            upgrade = before["instance"].get("upgrade_from_sha256")
            palette = _read(palette_file, optional=True)
            source = _read(mode_file, optional=True)
            home = _read(self.home / "cordis.patch.yml", optional=True)
            restored = self._patch(source, home, "restore", before["mode"])
            mode_now = restored["current"]["preference"]
            mode_old = before["mode"]["preference"]
            if journal["mode"] and (restored["blocked"] or mode_now not in {mode_old, "system"}):
                raise ValueError("DeepSeek Harness mode changed after Apply")
            if journal["palette"] and _digest(palette) not in {before["palette"], journal["palette"]}:
                raise ValueError("DeepSeek Harness palette changed after Apply")
            if any(journal.values()):
                self._prepare_write()
            legacy_archive = self.profile / _LEGACY_ARCHIVE
            if upgrade and _digest(_read(legacy_archive)) != upgrade:
                raise ValueError("Original Harness archive changed after upgrade")
            if journal["install"] and not (upgrade and self._legacy_digest(self._registration()[0]) == upgrade):
                recorded_archive = _read(archive, optional=True)
                _, enabled, dependency, _ = self._registration()
                if _digest(recorded_archive) not in {None, before["bundle_sha256"]} or (enabled and not dependency):
                    raise ValueError("One-Tone bundle state changed after Apply")
                if dependency:
                    if recorded_archive is None:
                        raise ValueError("One-Tone bundle archive is missing")
                    # An interrupted installer may have recorded the local dependency before linking it.
                    manifest = json.loads(_read(self.profile / "package.json"))
                    pinned = manifest.get("dependencies", {}).get(DSH_BUNDLE)
                    if not isinstance(pinned, str) or not pinned.startswith("file:") or (
                        self.profile / pinned.removeprefix("file:")
                    ) != archive:
                        raise ValueError("One-Tone bundle source changed after Apply")
                    changed = True
                    self._manager("remove", DSH_BUNDLE)
                _, enabled, dependency, _ = self._registration()
                if enabled or dependency or (self.profile / "node_modules" / DSH_BUNDLE).exists():
                    raise ValueError("One-Tone bundle removal could not be verified")
                if recorded_archive is not None:
                    self._guard()
                    if _read(archive) != recorded_archive:
                        raise ValueError("One-Tone bundle archive changed before removal")
                    archive.unlink()
                    changed = True
                if upgrade:
                    if _digest(_read(legacy_archive)) != upgrade:
                        raise ValueError("Original Harness archive changed before restoration")
                    self._manager("add", f"file:{legacy_archive.as_posix()}")
                    changed = True
            if upgrade:
                manifest, enabled, dependency, _ = self._registration()
                if not (enabled and dependency and self._legacy_digest(manifest) == upgrade):
                    raise ValueError("Original Harness bundle restoration failed")
            if journal["mode"] and mode_now != mode_old:
                self._guard()
                if _read(mode_file, optional=True) != source:
                    raise ValueError("DeepSeek Harness preference changed before Rollback")
                if before["profile"] is None and restored["text"].strip() == "[]":
                    mode_file.unlink()
                else:
                    atomic_write_bytes(mode_file, restored["text"].encode())
                changed = True
            if journal["palette"] and _digest(palette) != before["palette"]:
                self._guard()
                if _read(palette_file, optional=True) != palette:
                    raise ValueError("DeepSeek Harness palette changed before Rollback")
                if before["palette_bytes"] is None:
                    palette_file.unlink()
                else:
                    atomic_write_bytes(palette_file, bytes.fromhex(before["palette_bytes"]))
                changed = True
            if journal["mode"] and self._patch(_read(mode_file, optional=True), home)["current"]["preference"] != mode_old:
                raise ValueError("DeepSeek Harness mode restore could not be verified")
            if journal["palette"] and _digest(_read(palette_file, optional=True)) != before["palette"]:
                raise ValueError("DeepSeek Harness palette restore could not be verified")
        except (OSError, ValueError, TypeError, AttributeError, KeyError, subprocess.SubprocessError) as error:
            return AdapterResult(self.target, "failed", changed, False, str(error))
        return AdapterResult(self.target, "ok", changed, True, "Restored DeepSeek Harness theme state")
