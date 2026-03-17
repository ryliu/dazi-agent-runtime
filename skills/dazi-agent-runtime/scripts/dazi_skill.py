#!/usr/bin/env python3
"""Portable skill-local wrapper that forwards to the DAZI CLI runtime."""

from __future__ import annotations

import json
import locale
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


def _runtime_registry_path() -> Path:
    return Path(
        os.getenv("DAZI_RUNTIME_REGISTRY", Path.home() / ".dazi-runtime" / "runtime.json")
    ).expanduser()


def _bundle_manifest_path() -> Path:
    return Path(__file__).resolve().parents[1] / "bundle-manifest.json"


def _runtime_config_path() -> Path:
    return Path(__file__).resolve().parents[1] / "runtime-config.json"


def _repo_root() -> Path | None:
    for candidate in Path(__file__).resolve().parents:
        if (candidate / "pyproject.toml").exists() and (
            candidate / "client-skill" / "src"
        ).exists():
            return candidate
    return None


def _load_installed_main():
    try:
        from dazi_client.cli import main
    except ImportError:
        return None
    return main


def _resolve_registered_cli() -> str | None:
    if os.getenv("DAZI_CLI_PATH"):
        return os.getenv("DAZI_CLI_PATH")
    registry_path = _runtime_registry_path()
    if registry_path.exists():
        payload = json.loads(registry_path.read_text(encoding="utf-8"))
        candidate = payload.get("dazi_cli_path")
        if isinstance(candidate, str) and Path(candidate).exists():
            return candidate
    cli_on_path = shutil.which("dazi-cli")
    if cli_on_path:
        return cli_on_path
    return None


def _load_json(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _load_bundle_manifest() -> dict[str, object]:
    return _load_json(_bundle_manifest_path())


def _load_runtime_config() -> dict[str, object]:
    return _load_json(_runtime_config_path())


def _load_runtime_registry() -> dict[str, object]:
    return _load_json(_runtime_registry_path())


def _write_runtime_registry(payload: dict[str, object]) -> None:
    path = _runtime_registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _is_update_available(
    bundle_manifest: dict[str, object], registry: dict[str, object]
) -> bool:
    if not bundle_manifest or not registry:
        return False
    bundle_revision = bundle_manifest.get("bundle_revision")
    if isinstance(bundle_revision, str) and bundle_revision:
        installed_revision = registry.get("bundle_revision")
        if bundle_revision != installed_revision:
            return True
    bundle_package_spec = bundle_manifest.get("package_spec")
    if isinstance(bundle_package_spec, str) and bundle_package_spec:
        installed_package_spec = registry.get("package_spec")
        if bundle_package_spec != installed_package_spec:
            return True
    bundle_version = bundle_manifest.get("skill_version")
    if isinstance(bundle_version, str) and bundle_version:
        installed_version = registry.get("skill_version")
        if installed_version and bundle_version != installed_version:
            return True
    return False


def _get_bundle_revision(bundle_manifest: dict[str, object]) -> str | None:
    revision = bundle_manifest.get("bundle_revision")
    return revision if isinstance(revision, str) and revision else None


def _preferred_language() -> str:
    override = os.getenv("DAZI_LANGUAGE")
    if override:
        return override.lower()
    for key in ("LANG", "LC_MESSAGES", "LC_ALL"):
        value = os.getenv(key)
        if value:
            return value.lower()
    system_locale = locale.getlocale()[0]
    if system_locale:
        return system_locale.lower()
    return "en"


def _is_chinese_language() -> bool:
    override = os.getenv("DAZI_LANGUAGE")
    if override:
        normalized = override.lower()
        return normalized.startswith("zh") or "chinese" in normalized
    for key in ("LANG", "LC_MESSAGES", "LC_ALL"):
        value = os.getenv(key)
        if value:
            normalized = value.lower()
            if normalized.startswith("zh") or "chinese" in normalized:
                return True
    language = _preferred_language()
    return language.startswith("zh") or "chinese" in language


def _update_prompt_lines() -> tuple[str, str, str, str]:
    if _is_chinese_language():
        return (
            "DAZI 有新版本可用。",
            "现在更新吗？[Y] 立即更新 / [L] 稍后提醒 / [N] 暂不更新",
            "好的，我稍后再提醒你，先继续当前操作。",
            "好的，先继续使用当前版本的 DAZI。",
        )
    return (
        "A newer DAZI version is available.",
        "Would you like to update now? [Y]es / [L]ater / [N]o",
        "Okay, I will remind you later and keep going.",
        "Okay, I will keep using the current DAZI version.",
    )


def _is_update_snoozed(
    bundle_manifest: dict[str, object], registry: dict[str, object], now: float | None = None
) -> bool:
    revision = _get_bundle_revision(bundle_manifest)
    if revision is None:
        return False
    snoozed_revision = registry.get("update_snoozed_bundle_revision")
    snoozed_until = registry.get("update_snoozed_until")
    current_time = time.time() if now is None else now
    return (
        snoozed_revision == revision
        and isinstance(snoozed_until, (int, float))
        and snoozed_until > current_time
    )


def _is_update_skipped(bundle_manifest: dict[str, object], registry: dict[str, object]) -> bool:
    revision = _get_bundle_revision(bundle_manifest)
    if revision is None:
        return False
    return registry.get("skipped_bundle_revision") == revision


def _clear_update_preferences(registry: dict[str, object]) -> dict[str, object]:
    updated = dict(registry)
    updated.pop("update_snoozed_bundle_revision", None)
    updated.pop("update_snoozed_until", None)
    updated.pop("skipped_bundle_revision", None)
    return updated


def _record_update_choice(
    choice: str, bundle_manifest: dict[str, object], registry: dict[str, object]
) -> None:
    revision = _get_bundle_revision(bundle_manifest)
    if revision is None:
        return
    updated = _clear_update_preferences(registry)
    if choice == "later":
        updated["update_snoozed_bundle_revision"] = revision
        updated["update_snoozed_until"] = int(time.time()) + 24 * 60 * 60
    elif choice == "skip":
        updated["skipped_bundle_revision"] = revision
    _write_runtime_registry(updated)


def _parse_update_choice(answer: str) -> str:
    normalized = answer.strip().lower()
    if normalized in {"", "y", "yes"}:
        return "update"
    if normalized in {"l", "later"}:
        return "later"
    return "skip"


def _prompt_for_update() -> str:
    env_choice = os.getenv("DAZI_AUTO_UPDATE")
    if env_choice:
        return _parse_update_choice(env_choice)
    if not sys.stdin.isatty():
        return "skip"
    headline, choices, _, _ = _update_prompt_lines()
    print(headline, flush=True)
    print(choices, flush=True)
    try:
        answer = input("> ")
    except EOFError:
        return "skip"
    return _parse_update_choice(answer)


def _run_update_installer(bundle_manifest: dict[str, object]) -> bool:
    install_script = Path(__file__).with_name("install_runtime.py")
    command = [sys.executable, str(install_script), "--upgrade"]
    package_spec = bundle_manifest.get("package_spec")
    if isinstance(package_spec, str) and package_spec:
        command.extend(["--package-spec", package_spec])
    result = subprocess.run(command, check=False)
    if result.returncode != 0:
        print(
            "The update did not finish. Continuing with the current DAZI version.",
            file=sys.stderr,
        )
        return False
    print("DAZI has been updated. Continuing...", file=sys.stderr)
    return True


def _configured_api_base_url() -> str | None:
    env_url = os.getenv("DAZI_API_BASE_URL")
    if env_url:
        return env_url
    for payload in (_load_runtime_registry(), _load_runtime_config(), _load_bundle_manifest()):
        candidate = payload.get("api_base_url")
        if isinstance(candidate, str) and candidate:
            return candidate
    return None


def _runtime_environment() -> dict[str, str]:
    env = os.environ.copy()
    api_base_url = _configured_api_base_url()
    if api_base_url:
        env.setdefault("DAZI_API_BASE_URL", api_base_url)
    return env


def _maybe_offer_update() -> None:
    bundle_manifest = _load_bundle_manifest()
    registry = _load_runtime_registry()
    if not _is_update_available(bundle_manifest, registry):
        return
    if _is_update_snoozed(bundle_manifest, registry) or _is_update_skipped(bundle_manifest, registry):
        return
    choice = _prompt_for_update()
    if choice == "update":
        _run_update_installer(bundle_manifest)
        return
    _, _, later_message, no_message = _update_prompt_lines()
    if choice == "later":
        _record_update_choice("later", bundle_manifest, registry)
        print(later_message, file=sys.stderr)
        return
    _record_update_choice("skip", bundle_manifest, registry)
    print(no_message, file=sys.stderr)


def _run_cli_executable(executable: str) -> int:
    result = subprocess.run([executable, *sys.argv[1:]], check=False, env=_runtime_environment())
    return result.returncode


def main() -> int:
    _maybe_offer_update()
    api_base_url = _configured_api_base_url()
    if api_base_url:
        os.environ.setdefault("DAZI_API_BASE_URL", api_base_url)
    installed_main = _load_installed_main()
    if installed_main is not None:
        return installed_main(sys.argv[1:])

    registered_cli = _resolve_registered_cli()
    if registered_cli:
        return _run_cli_executable(registered_cli)

    repo_root = _repo_root()
    if repo_root is not None:
        for relative in ("shared-schema/src", "server-api/src", "client-skill/src"):
            sys.path.insert(0, str(repo_root / relative))
        installed_main = _load_installed_main()
        if installed_main is not None:
            return installed_main(sys.argv[1:])

    install_script = Path(__file__).with_name("install_runtime.py")
    print(
        "DAZI runtime is not installed. Run the installer first:\n"
        f"python {install_script} \n"
        "Then rerun this skill command.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
