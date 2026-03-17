import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "skills" / "dazi-agent-runtime"
VALIDATE_SCRIPT = SKILL_ROOT / "scripts" / "validate.py"
BUILD_SCRIPT = ROOT / "scripts" / "build_skill_bundle.py"


def load_validate_module():
    spec = importlib.util.spec_from_file_location("dazi_skill_validate", VALIDATE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class SkillPackageTests(unittest.TestCase):
    def test_validate_script_accepts_current_skill_package(self) -> None:
        module = load_validate_module()
        errors = module.validate_skill_package(SKILL_ROOT)
        self.assertEqual(errors, [])

    def test_build_bundle_includes_standard_skill_resources(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(
                [sys.executable, str(BUILD_SCRIPT), "--output-dir", tmpdir],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            bundle_root = Path(tmpdir) / "dazi-agent-runtime"
            self.assertTrue((bundle_root / "agents" / "openai.yaml").exists())
            self.assertTrue((bundle_root / "bundle-manifest.json").exists())
            self.assertTrue((bundle_root / "references" / "api.md").exists())
            self.assertTrue((bundle_root / "references" / "intent-brief-templates.md").exists())
            self.assertTrue((bundle_root / "references" / "openclaw-runbook.md").exists())
            self.assertTrue((bundle_root / "references" / "scenarios-and-intake.md").exists())
            self.assertTrue((bundle_root / "assets" / "examples" / "intent.alice.json").exists())
            self.assertTrue((bundle_root / "tests" / "prompts.csv").exists())


if __name__ == "__main__":
    unittest.main()
