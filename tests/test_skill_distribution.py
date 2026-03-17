import importlib.util
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALL_SCRIPT = ROOT / "skills" / "dazi-agent-runtime" / "scripts" / "install_runtime.py"
SKILL_WRAPPER = ROOT / "skills" / "dazi-agent-runtime" / "scripts" / "dazi_skill.py"
BUILD_SCRIPT = ROOT / "scripts" / "build_skill_bundle.py"


def load_install_module():
    spec = importlib.util.spec_from_file_location("dazi_install_runtime", INSTALL_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_wrapper_module():
    spec = importlib.util.spec_from_file_location("dazi_skill_wrapper", SKILL_WRAPPER)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class SkillDistributionTests(unittest.TestCase):
    def test_install_script_prefers_bundle_config_package_spec(self) -> None:
        module = load_install_module()
        config_path = ROOT / "skills" / "dazi-agent-runtime" / "runtime-config.json"
        original_text = config_path.read_text(encoding="utf-8") if config_path.exists() else None
        try:
            config_path.write_text(
                json.dumps(
                    {
                        "package_spec": "https://example.com/dazi.whl",
                        "api_base_url": "https://api.dazi.ai",
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            package_spec, editable = module.resolve_package_spec()
            self.assertEqual(package_spec, "https://example.com/dazi.whl")
            self.assertFalse(editable)
            self.assertEqual(module.resolve_api_base_url(), "https://api.dazi.ai")
        finally:
            if original_text is None and config_path.exists():
                config_path.unlink()
            elif original_text is not None:
                config_path.write_text(original_text, encoding="utf-8")

    def test_install_script_detects_repo_root_for_local_dev(self) -> None:
        module = load_install_module()
        package_spec, editable = module.resolve_package_spec()
        self.assertEqual(Path(package_spec).resolve(), ROOT.resolve())
        self.assertTrue(editable)

    def test_registry_write_uses_runtime_home(self) -> None:
        module = load_install_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            runtime_home = Path(tmpdir)
            registry_path = runtime_home / "runtime.json"
            original_home = module.os.environ.get("DAZI_RUNTIME_HOME")
            original_registry = module.os.environ.get("DAZI_RUNTIME_REGISTRY")
            try:
                module.os.environ["DAZI_RUNTIME_HOME"] = str(runtime_home)
                module.os.environ["DAZI_RUNTIME_REGISTRY"] = str(registry_path)
                payload = module.write_registry(
                    runtime_home / ".venv",
                    runtime_home / ".venv" / "bin" / "dazi-cli",
                    "dazi",
                    api_base_url="https://api.dazi.ai",
                    skill_version="0.1.0",
                    bundle_revision="abc123",
                )
                self.assertTrue(registry_path.exists())
                self.assertEqual(payload["package_spec"], "dazi")
                self.assertEqual(payload["api_base_url"], "https://api.dazi.ai")
                self.assertEqual(payload["skill_version"], "0.1.0")
                self.assertEqual(payload["bundle_revision"], "abc123")
            finally:
                if original_home is None:
                    module.os.environ.pop("DAZI_RUNTIME_HOME", None)
                else:
                    module.os.environ["DAZI_RUNTIME_HOME"] = original_home
                if original_registry is None:
                    module.os.environ.pop("DAZI_RUNTIME_REGISTRY", None)
                else:
                    module.os.environ["DAZI_RUNTIME_REGISTRY"] = original_registry

    def test_build_bundle_writes_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(
                [
                    sys.executable,
                    str(BUILD_SCRIPT),
                    "--output-dir",
                    tmpdir,
                    "--api-base-url",
                    "https://api.dazi.ai",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            manifest_path = Path(tmpdir) / "dazi-agent-runtime" / "bundle-manifest.json"
            config_path = Path(tmpdir) / "dazi-agent-runtime" / "runtime-config.json"
            self.assertTrue(manifest_path.exists())
            self.assertTrue(config_path.exists())
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            runtime_config = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["skill_version"], "0.1.0")
            self.assertEqual(payload["api_base_url"], "https://api.dazi.ai")
            self.assertEqual(runtime_config["api_base_url"], "https://api.dazi.ai")
            self.assertTrue(payload["bundle_revision"])

    def test_skill_wrapper_detects_newer_bundle(self) -> None:
        module = load_wrapper_module()
        self.assertTrue(
            module._is_update_available(
                {"skill_version": "0.1.0", "bundle_revision": "newer"},
                {"skill_version": "0.1.0", "bundle_revision": "older", "package_spec": "dazi"},
            )
        )
        self.assertFalse(
            module._is_update_available(
                {"skill_version": "0.1.0", "bundle_revision": "same", "package_spec": "dazi"},
                {"skill_version": "0.1.0", "bundle_revision": "same", "package_spec": "dazi"},
            )
        )

    def test_skill_wrapper_can_snooze_or_skip_updates(self) -> None:
        module = load_wrapper_module()
        manifest = {"bundle_revision": "newer"}
        registry = {
            "bundle_revision": "older",
            "package_spec": "dazi",
        }
        self.assertFalse(module._is_update_snoozed(manifest, registry, now=time.time()))
        self.assertFalse(module._is_update_skipped(manifest, registry))
        snoozed = {
            **registry,
            "update_snoozed_bundle_revision": "newer",
            "update_snoozed_until": int(time.time()) + 60,
        }
        skipped = {
            **registry,
            "skipped_bundle_revision": "newer",
        }
        self.assertTrue(module._is_update_snoozed(manifest, snoozed, now=time.time()))
        self.assertTrue(module._is_update_skipped(manifest, skipped))

    def test_skill_wrapper_records_update_choice(self) -> None:
        module = load_wrapper_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            registry_path = Path(tmpdir) / "runtime.json"
            original_registry = module.os.environ.get("DAZI_RUNTIME_REGISTRY")
            try:
                module.os.environ["DAZI_RUNTIME_REGISTRY"] = str(registry_path)
                registry = {
                    "bundle_revision": "older",
                    "package_spec": "dazi",
                }
                module._record_update_choice(
                    "later",
                    {"bundle_revision": "newer"},
                    registry,
                )
                payload = json.loads(registry_path.read_text(encoding="utf-8"))
                self.assertEqual(payload["update_snoozed_bundle_revision"], "newer")
                self.assertIn("update_snoozed_until", payload)
                module._record_update_choice(
                    "skip",
                    {"bundle_revision": "newest"},
                    payload,
                )
                payload = json.loads(registry_path.read_text(encoding="utf-8"))
                self.assertEqual(payload["skipped_bundle_revision"], "newest")
                self.assertNotIn("update_snoozed_bundle_revision", payload)
            finally:
                if original_registry is None:
                    module.os.environ.pop("DAZI_RUNTIME_REGISTRY", None)
                else:
                    module.os.environ["DAZI_RUNTIME_REGISTRY"] = original_registry

    def test_skill_wrapper_uses_chinese_prompt_when_locale_is_chinese(self) -> None:
        module = load_wrapper_module()
        original_lang = module.os.environ.get("LANG")
        try:
            module.os.environ["LANG"] = "zh_CN.UTF-8"
            headline, choices, later_message, no_message = module._update_prompt_lines()
            self.assertIn("DAZI 有新版本可用", headline)
            self.assertIn("现在更新吗", choices)
            self.assertIn("稍后", later_message)
            self.assertIn("当前版本", no_message)
        finally:
            if original_lang is None:
                module.os.environ.pop("LANG", None)
            else:
                module.os.environ["LANG"] = original_lang

    def test_skill_wrapper_uses_registry_or_bundle_default_api(self) -> None:
        module = load_wrapper_module()
        config_path = ROOT / "skills" / "dazi-agent-runtime" / "runtime-config.json"
        original_text = config_path.read_text(encoding="utf-8") if config_path.exists() else None
        with tempfile.TemporaryDirectory() as tmpdir:
            registry_path = Path(tmpdir) / "runtime.json"
            original_registry = module.os.environ.get("DAZI_RUNTIME_REGISTRY")
            original_api = module.os.environ.get("DAZI_API_BASE_URL")
            try:
                module.os.environ["DAZI_RUNTIME_REGISTRY"] = str(registry_path)
                module.os.environ.pop("DAZI_API_BASE_URL", None)
                config_path.write_text(
                    json.dumps({"api_base_url": "https://api.dazi.ai"}, indent=2),
                    encoding="utf-8",
                )
                self.assertEqual(module._configured_api_base_url(), "https://api.dazi.ai")

                registry_path.write_text(
                    json.dumps({"api_base_url": "https://api-registry.dazi.ai"}, indent=2),
                    encoding="utf-8",
                )
                self.assertEqual(module._configured_api_base_url(), "https://api-registry.dazi.ai")
                runtime_env = module._runtime_environment()
                self.assertEqual(runtime_env["DAZI_API_BASE_URL"], "https://api-registry.dazi.ai")
            finally:
                if original_text is None and config_path.exists():
                    config_path.unlink()
                elif original_text is not None:
                    config_path.write_text(original_text, encoding="utf-8")
                if original_registry is None:
                    module.os.environ.pop("DAZI_RUNTIME_REGISTRY", None)
                else:
                    module.os.environ["DAZI_RUNTIME_REGISTRY"] = original_registry
                if original_api is None:
                    module.os.environ.pop("DAZI_API_BASE_URL", None)
                else:
                    module.os.environ["DAZI_API_BASE_URL"] = original_api


if __name__ == "__main__":
    unittest.main()
