#!/usr/bin/env python3
"""Build a portable DAZI skill bundle for OpenClaw-style distribution."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "skills" / "dazi-agent-runtime"


def project_version() -> str:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return str(pyproject["project"]["version"])


def compute_bundle_revision(bundle_dir: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(bundle_dir.rglob("*")):
        if not path.is_file() or path.name == "bundle-manifest.json":
            continue
        digest.update(str(path.relative_to(bundle_dir)).encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="./dist/skill-bundles")
    parser.add_argument("--package-spec")
    parser.add_argument("--api-base-url")
    parser.add_argument("--skill-version", default=project_version())
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_root = (ROOT / args.output_dir).resolve()
    bundle_dir = output_root / "dazi-agent-runtime"
    zip_path = output_root / "dazi-agent-runtime.zip"

    if bundle_dir.exists():
        shutil.rmtree(bundle_dir)
    bundle_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE_DIR, bundle_dir, dirs_exist_ok=True)

    for path in bundle_dir.rglob("__pycache__"):
        if path.is_dir():
            shutil.rmtree(path)
    for path in bundle_dir.rglob("*.pyc"):
        path.unlink()
    for path in bundle_dir.rglob("*"):
        if path.is_file() and path.name == ".DS_Store":
            path.unlink()
    runtime_config: dict[str, str] = {}
    if args.package_spec:
        runtime_config["package_spec"] = args.package_spec
    if args.api_base_url:
        runtime_config["api_base_url"] = args.api_base_url
    if runtime_config:
        (bundle_dir / "runtime-config.json").write_text(
            json.dumps(runtime_config, indent=2),
            encoding="utf-8",
        )
    bundle_manifest = {
        "skill_version": args.skill_version,
        "package_spec": args.package_spec,
        "api_base_url": args.api_base_url,
    }
    bundle_manifest["bundle_revision"] = compute_bundle_revision(bundle_dir)
    (bundle_dir / "bundle-manifest.json").write_text(
        json.dumps(bundle_manifest, indent=2),
        encoding="utf-8",
    )

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(bundle_dir.rglob("*")):
            if path.is_file():
                archive.write(path, arcname=str(path.relative_to(bundle_dir.parent)))

    print(
        json.dumps(
            {
                "bundle_dir": str(bundle_dir),
                "zip_path": str(zip_path),
                "package_spec": args.package_spec,
                "api_base_url": args.api_base_url,
                "skill_version": args.skill_version,
                "bundle_revision": bundle_manifest["bundle_revision"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
