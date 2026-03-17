#!/usr/bin/env python3
"""Build a pure-Python wheel for the DAZI runtime repo using only stdlib."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = ROOT / "dist"
PACKAGE_DIRS = [
    ROOT / "shared-schema" / "src" / "dazi_shared",
    ROOT / "client-skill" / "src" / "dazi_client",
]
SKIP_NAMES = {".DS_Store", "__pycache__"}
SKIP_SUFFIXES = {".pyc"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    return parser


def project_metadata(repo_root: Path) -> dict[str, object]:
    payload = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    return dict(payload["project"])


def normalize_distribution_name(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name)


def wheel_filename(project_name: str, version: str) -> str:
    return f"{normalize_distribution_name(project_name)}-{version}-py3-none-any.whl"


def _include_path(path: Path) -> bool:
    return path.is_file() and path.name not in SKIP_NAMES and path.suffix not in SKIP_SUFFIXES


def iter_package_files(repo_root: Path) -> list[tuple[Path, str]]:
    files: list[tuple[Path, str]] = []
    for package_dir in PACKAGE_DIRS:
        source_root = repo_root / package_dir.relative_to(ROOT)
        for path in sorted(source_root.rglob("*")):
            if _include_path(path):
                relative = path.relative_to(source_root.parent).as_posix()
                files.append((path, relative))
    return files


def metadata_contents(project: dict[str, object]) -> bytes:
    lines = [
        "Metadata-Version: 2.1",
        f"Name: {project['name']}",
        f"Version: {project['version']}",
        f"Summary: {project['description']}",
        f"Requires-Python: {project['requires-python']}",
    ]
    for dependency in project.get("dependencies", []):
        lines.append(f"Requires-Dist: {dependency}")
    lines.append("")
    return "\n".join(lines).encode("utf-8")


def wheel_contents() -> bytes:
    return (
        "Wheel-Version: 1.0\n"
        "Generator: dazi build_runtime_wheel.py\n"
        "Root-Is-Purelib: true\n"
        "Tag: py3-none-any\n"
    ).encode("utf-8")


def entry_points_contents(project: dict[str, object]) -> bytes | None:
    scripts = project.get("scripts")
    if not isinstance(scripts, dict) or not scripts:
        return None
    lines = ["[console_scripts]"]
    for name, target in scripts.items():
        lines.append(f"{name} = {target}")
    lines.append("")
    return "\n".join(lines).encode("utf-8")


def record_digest(data: bytes) -> str:
    digest = hashlib.sha256(data).digest()
    token = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return f"sha256={token}"


def build_wheel(repo_root: Path, output_dir: Path) -> Path:
    project = project_metadata(repo_root)
    project_name = str(project["name"])
    version = str(project["version"])
    dist_name = normalize_distribution_name(project_name)
    dist_info = f"{dist_name}-{version}.dist-info"

    output_dir.mkdir(parents=True, exist_ok=True)
    wheel_path = output_dir / wheel_filename(project_name, version)

    written: list[tuple[str, bytes]] = []
    with zipfile.ZipFile(wheel_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for source_path, archive_name in iter_package_files(repo_root):
            data = source_path.read_bytes()
            archive.writestr(archive_name, data)
            written.append((archive_name, data))

        metadata = metadata_contents(project)
        metadata_path = f"{dist_info}/METADATA"
        archive.writestr(metadata_path, metadata)
        written.append((metadata_path, metadata))

        wheel_data = wheel_contents()
        wheel_path_in_archive = f"{dist_info}/WHEEL"
        archive.writestr(wheel_path_in_archive, wheel_data)
        written.append((wheel_path_in_archive, wheel_data))

        entry_points = entry_points_contents(project)
        if entry_points is not None:
            entry_points_path = f"{dist_info}/entry_points.txt"
            archive.writestr(entry_points_path, entry_points)
            written.append((entry_points_path, entry_points))

        record_path = f"{dist_info}/RECORD"
        record_lines = [
            f"{archive_name},{record_digest(data)},{len(data)}"
            for archive_name, data in written
        ]
        record_lines.append(f"{record_path},,")
        archive.writestr(record_path, "\n".join(record_lines) + "\n")

    return wheel_path


def main() -> int:
    args = build_parser().parse_args()
    output_dir = Path(args.output_dir).resolve()
    wheel_path = build_wheel(ROOT, output_dir)
    print(
        json.dumps(
            {
                "wheel_path": str(wheel_path),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
