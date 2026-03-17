#!/usr/bin/env python3
"""Install or discover the DAZI runtime used by the portable skill bundle."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


def runtime_home() -> Path:
    return Path(os.getenv("DAZI_RUNTIME_HOME", Path.home() / ".dazi-runtime")).expanduser()


def runtime_registry_path() -> Path:
    return Path(
        os.getenv("DAZI_RUNTIME_REGISTRY", runtime_home() / "runtime.json")
    ).expanduser()


def runtime_config_path() -> Path:
    return Path(__file__).resolve().parents[1] / "runtime-config.json"


def bundle_manifest_path() -> Path:
    return Path(__file__).resolve().parents[1] / "bundle-manifest.json"


def detect_repo_root() -> Path | None:
    for candidate in Path(__file__).resolve().parents:
        if (candidate / "pyproject.toml").exists() and (
            candidate / "client-skill" / "src"
        ).exists():
            return candidate
    return None


def default_venv_path() -> Path:
    return runtime_home() / ".venv"


def python_executable(venv_path: Path) -> Path:
    if os.name == "nt":
        return venv_path / "Scripts" / "python.exe"
    return venv_path / "bin" / "python"


def dazi_cli_executable(venv_path: Path) -> Path:
    if os.name == "nt":
        return venv_path / "Scripts" / "dazi-cli.exe"
    return venv_path / "bin" / "dazi-cli"


def load_bundle_config() -> dict[str, Any]:
    path = runtime_config_path()
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def load_bundle_manifest() -> dict[str, Any]:
    path = bundle_manifest_path()
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_api_base_url(explicit: str | None = None) -> str | None:
    if explicit:
        return explicit
    env_url = os.getenv("DAZI_API_BASE_URL")
    if env_url:
        return env_url
    bundle_url = load_bundle_config().get("api_base_url")
    if isinstance(bundle_url, str) and bundle_url:
        return bundle_url
    return None


def resolve_package_spec(explicit: str | None = None) -> tuple[str, bool]:
    if explicit:
        return explicit, Path(explicit).exists()
    env_spec = os.getenv("DAZI_PACKAGE_SPEC")
    if env_spec:
        return env_spec, Path(env_spec).exists()
    bundle_spec = load_bundle_config().get("package_spec")
    if isinstance(bundle_spec, str) and bundle_spec:
        return bundle_spec, Path(bundle_spec).exists()
    repo_root = detect_repo_root()
    if repo_root is not None:
        return str(repo_root), True
    return "dazi", False


def ensure_venv(venv_path: Path) -> None:
    if python_executable(venv_path).exists():
        return
    venv_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "venv", str(venv_path)], check=True)


def install_runtime(venv_path: Path, package_spec: str, editable: bool, upgrade: bool = False) -> Path:
    python_path = python_executable(venv_path)
    subprocess.run([str(python_path), "-m", "pip", "install", "--upgrade", "pip"], check=True)
    install_cmd = [str(python_path), "-m", "pip", "install"]
    if upgrade:
        install_cmd.append("--upgrade")
    if editable:
        install_cmd.extend(["-e", package_spec])
    else:
        install_cmd.append(package_spec)
    subprocess.run(install_cmd, check=True)
    return dazi_cli_executable(venv_path)


def write_registry(
    venv_path: Path,
    dazi_cli_path: Path,
    package_spec: str,
    api_base_url: str | None = None,
    skill_version: str | None = None,
    bundle_revision: str | None = None,
) -> dict[str, str]:
    registry = {
        "venv_path": str(venv_path),
        "dazi_cli_path": str(dazi_cli_path),
        "package_spec": package_spec,
    }
    if api_base_url:
        registry["api_base_url"] = api_base_url
    if skill_version:
        registry["skill_version"] = skill_version
    if bundle_revision:
        registry["bundle_revision"] = bundle_revision
    path = runtime_registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    return registry


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-spec")
    parser.add_argument("--api-base-url")
    parser.add_argument("--venv-path")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--upgrade", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    package_spec, editable = resolve_package_spec(args.package_spec)
    api_base_url = resolve_api_base_url(args.api_base_url)
    bundle_manifest = load_bundle_manifest()
    venv_path = Path(args.venv_path).expanduser() if args.venv_path else default_venv_path()
    plan = {
        "runtime_home": str(runtime_home()),
        "runtime_registry": str(runtime_registry_path()),
        "venv_path": str(venv_path),
        "package_spec": package_spec,
        "api_base_url": api_base_url,
        "editable": editable,
        "bundle_config_path": str(runtime_config_path()),
        "bundle_manifest_path": str(bundle_manifest_path()),
        "skill_version": bundle_manifest.get("skill_version"),
        "bundle_revision": bundle_manifest.get("bundle_revision"),
        "upgrade": args.upgrade,
        "repo_root_detected": str(detect_repo_root()) if detect_repo_root() else None,
    }
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0
    ensure_venv(venv_path)
    dazi_cli_path = install_runtime(venv_path, package_spec, editable, upgrade=args.upgrade)
    result = write_registry(
        venv_path,
        dazi_cli_path,
        package_spec,
        api_base_url=api_base_url,
        skill_version=bundle_manifest.get("skill_version"),
        bundle_revision=bundle_manifest.get("bundle_revision"),
    )
    result.update(plan)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
