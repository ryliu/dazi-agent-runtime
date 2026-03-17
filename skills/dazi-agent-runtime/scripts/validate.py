#!/usr/bin/env python3
"""Validate the packaged DAZI skill layout and trigger test data."""

from __future__ import annotations

import csv
import json
from pathlib import Path

EXPECTED_FILES = [
    "SKILL.md",
    "agents/openai.yaml",
    "scripts/dazi_skill.py",
    "scripts/install_runtime.py",
    "scripts/validate.py",
    "references/api.md",
    "references/domain-glossary.md",
    "references/examples.md",
    "references/intent-brief-templates.md",
    "references/openclaw-runbook.md",
    "references/scenarios-and-intake.md",
    "assets/sample-output.md",
    "tests/prompts.csv",
]

EXPECTED_JSON_ASSETS = [
    "assets/examples/disclosure_policy.default.json",
    "assets/examples/intent.alice.json",
    "assets/examples/intent.bob.json",
    "assets/examples/private_profile.alice.json",
    "assets/examples/private_profile.bob.json",
    "assets/examples/public_card.alice.json",
    "assets/examples/public_card.bob.json",
]

EXPECTED_PROMPT_COLUMNS = {"prompt", "expectation", "notes"}
EXPECTED_PROMPT_EXPECTATIONS = {"should_trigger", "should_not_trigger"}


def parse_frontmatter(skill_md: Path) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, ["SKILL.md is missing YAML frontmatter."]
    try:
        _, raw_meta, _ = text.split("---\n", 2)
    except ValueError:
        return {}, ["SKILL.md frontmatter is not properly closed."]
    metadata: dict[str, str] = {}
    for line in raw_meta.splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            errors.append(f"Invalid frontmatter line: {line}")
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip()
    return metadata, errors


def validate_prompt_csv(path: Path) -> list[str]:
    errors: list[str] = []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return ["tests/prompts.csv is empty."]
        if set(reader.fieldnames) != EXPECTED_PROMPT_COLUMNS:
            return [
                "tests/prompts.csv must use exactly the columns: "
                + ", ".join(sorted(EXPECTED_PROMPT_COLUMNS))
            ]
        seen_expectations: set[str] = set()
        for index, row in enumerate(reader, start=2):
            prompt = (row.get("prompt") or "").strip()
            expectation = (row.get("expectation") or "").strip()
            notes = (row.get("notes") or "").strip()
            if not prompt:
                errors.append(f"tests/prompts.csv line {index} has an empty prompt.")
            if expectation not in EXPECTED_PROMPT_EXPECTATIONS:
                errors.append(
                    f"tests/prompts.csv line {index} has invalid expectation: {expectation}"
                )
            if not notes:
                errors.append(f"tests/prompts.csv line {index} should explain the expectation.")
            seen_expectations.add(expectation)
    missing = EXPECTED_PROMPT_EXPECTATIONS - seen_expectations
    for expectation in sorted(missing):
        errors.append(f"tests/prompts.csv is missing at least one `{expectation}` row.")
    return errors


def validate_skill_package(skill_root: Path) -> list[str]:
    errors: list[str] = []

    for relative_path in EXPECTED_FILES + EXPECTED_JSON_ASSETS:
        if not (skill_root / relative_path).exists():
            errors.append(f"Missing required skill resource: {relative_path}")

    skill_md = skill_root / "SKILL.md"
    if skill_md.exists():
        metadata, frontmatter_errors = parse_frontmatter(skill_md)
        errors.extend(frontmatter_errors)
        if metadata.get("name") != "dazi-agent-runtime":
            errors.append("SKILL.md frontmatter `name` must be `dazi-agent-runtime`.")
        if not metadata.get("description"):
            errors.append("SKILL.md frontmatter `description` is required.")

    openai_yaml = skill_root / "agents" / "openai.yaml"
    if openai_yaml.exists():
        text = openai_yaml.read_text(encoding="utf-8")
        for key in ("display_name", "short_description", "default_prompt"):
            if key not in text:
                errors.append(f"agents/openai.yaml is missing `{key}`.")

    prompts_path = skill_root / "tests" / "prompts.csv"
    if prompts_path.exists():
        errors.extend(validate_prompt_csv(prompts_path))

    for relative_path in EXPECTED_JSON_ASSETS:
        path = skill_root / relative_path
        if path.exists():
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"{relative_path} is not valid JSON: {exc}")

    return errors


def main() -> int:
    skill_root = Path(__file__).resolve().parents[1]
    errors = validate_skill_package(skill_root)
    payload = {
        "skill_root": str(skill_root),
        "ok": not errors,
        "errors": errors,
    }
    print(json.dumps(payload, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
