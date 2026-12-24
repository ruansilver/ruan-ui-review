from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
NAME = "ruan-ui-review"


class DistributionTests(unittest.TestCase):
    def test_runtime_has_only_expected_files(self):
        root = ROOT / "src" / NAME
        files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
        self.assertEqual(files, {
            "SKILL.md",
            "agents/openai.yaml",
            "references/review-principles.md",
            "references/requirements.md",
        })

    def test_release_manifest_matches_source(self):
        sys.path.insert(0, str(ROOT / "install"))
        try:
            from install import artifact_hash, verify
            meta = verify(ROOT / "install")
            self.assertEqual(meta["skill_name"], NAME)
            self.assertEqual(meta["version"], "1.1.0")
            self.assertEqual(meta["artifact_sha256"], artifact_hash(ROOT / "src" / NAME))
        finally:
            sys.path.pop(0)

    def test_public_tree_excludes_private_discussion(self):
        ignored = subprocess.run(["git", "check-ignore", "ai回复.md"], cwd=ROOT, capture_output=True, text=True)
        if (ROOT / ".git").exists():
            self.assertEqual(ignored.returncode, 0, ignored.stderr)
        content = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "src" / NAME).rglob("*") if p.is_file())
        self.assertNotIn("ai回复.md", content)
        self.assertNotIn("/home/ruan/", content)

    def test_install_is_idempotent_and_preserves_neighbour(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            package = base / "package"
            shutil.copytree(ROOT / "install", package)
            skills = base / "skills"
            other = skills / "other-skill"
            other.mkdir(parents=True)
            marker = other / "SKILL.md"
            marker.write_text("local", encoding="utf-8")
            cmd = [sys.executable, "-B", package / "install.py", "--skills-dir", skills]
            first = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            target = skills / NAME
            before = {p.relative_to(target): p.read_bytes() for p in target.rglob("*") if p.is_file()}
            second = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(second.returncode, 0, second.stderr)
            check = subprocess.run(cmd + ["--check"], capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stderr)
            after = {p.relative_to(target): p.read_bytes() for p in target.rglob("*") if p.is_file()}
            self.assertEqual(before, after)
            self.assertEqual(marker.read_text(encoding="utf-8"), "local")

    def test_modified_target_is_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            package = base / "package"
            shutil.copytree(ROOT / "install", package)
            skills = base / "skills"
            cmd = [sys.executable, "-B", package / "install.py", "--skills-dir", skills]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            target = skills / NAME
            extra = target / "local.md"
            extra.write_text("keep", encoding="utf-8")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(extra.read_text(encoding="utf-8"), "keep")

    def test_manifest_design_points_to_approved_version(self):
        meta = json.loads((ROOT / "install/.release.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["design_document"], "design/versions/1.1.0.md")

    def test_quality_rules_are_explicit(self):
        entry = (ROOT / "src" / NAME / "SKILL.md").read_text(encoding="utf-8")
        principles = (ROOT / "src" / NAME / "references/review-principles.md").read_text(encoding="utf-8")
        requirements = (ROOT / "src" / NAME / "references/requirements.md").read_text(encoding="utf-8")
        self.assertIn("现状证据中找到对应的旧操作", entry)
        self.assertIn("原本已经存在的能力只能写成保留项", principles)
        self.assertIn("输入目录也不得包含目标资料仓", entry)
        self.assertIn("归档清单.json", requirements)
        self.assertIn("UI-007", requirements)

    def test_build_rejects_corrupted_existing_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ("src", "design", "install"):
                shutil.copytree(ROOT / name, base / name)
            manifest = base / "install/.release.json"
            manifest.write_text("{}\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", base / "src/build_release.py", "--build"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(manifest.read_text(encoding="utf-8"), "{}\n")

    def test_build_rejects_install_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ("src", "design"):
                shutil.copytree(ROOT / name, base / name)
            real_install = base / "real-install"
            shutil.copytree(ROOT / "install", real_install)
            (base / "install").symlink_to(real_install, target_is_directory=True)
            result = subprocess.run(
                [sys.executable, "-B", base / "src/build_release.py", "--build"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
