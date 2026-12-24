#!/usr/bin/env python3
"""Validate the development source, then build or verify install/."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
NAME = "ruan-ui-review"
INSTALL = ROOT / "install"
SOURCE = ROOT / "src" / NAME
sys.path.insert(0, str(INSTALL))
from install import artifact_hash, digest, verify


def frontmatter(path):
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    if len(parts) != 3 or parts[0]:
        raise ValueError(f"缺少 frontmatter {path}")
    return yaml.safe_load(parts[1])


def target_design():
    approved = []
    for doc in (ROOT / "design/versions").glob("*.md"):
        data = frontmatter(doc)
        if data["version"] != doc.stem or not re.fullmatch(r"\d+\.\d+\.\d+", doc.stem):
            raise ValueError(f"设计版本不匹配 {doc}")
        if data["status"] == "approved":
            approved.append((tuple(map(int, doc.stem.split("."))), doc))
        elif data["status"] != "draft":
            raise ValueError(f"设计状态无效 {doc}")
    if not approved:
        raise ValueError("没有已确认版本")
    return max(approved)[1]


def validate_runtime(root, version):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("运行包必须是普通目录")
    entry = root / "SKILL.md"
    meta = frontmatter(entry)
    if root.name != NAME or meta.get("name") != NAME or meta.get("metadata", {}).get("version") != version:
        raise ValueError("目录名、Skill 名称或版本不一致")

    ui_file = root / "agents/openai.yaml"
    ui_doc = yaml.safe_load(ui_file.read_text(encoding="utf-8"))
    interface = ui_doc.get("interface", {})
    policy = ui_doc.get("policy", {})
    if not interface.get("display_name"):
        raise ValueError("缺少 display_name")
    short = interface.get("short_description", "")
    if not 25 <= len(short) <= 64:
        raise ValueError("short_description 长度不合规")
    if f"${NAME}" not in interface.get("default_prompt", ""):
        raise ValueError("default_prompt 未显式调用 Skill")
    if policy.get("allow_implicit_invocation") is not False:
        raise ValueError("本 Skill 必须只允许显式调用")

    refs = {p for p in (root / "references").glob("*.md") if p.is_file()}
    expected_names = {"review-principles.md", "requirements.md"}
    if {p.name for p in refs} != expected_names:
        raise ValueError("运行参考文档集合不匹配")
    actual = {p for p in root.rglob("*") if p.is_file()}
    if actual != {entry, ui_file} | refs:
        raise ValueError("运行包包含未允许的文件")
    for path in actual:
        if path.is_symlink():
            raise ValueError(f"运行包不允许符号链接 {path}")

    linked = set()
    for path in [entry, *refs]:
        text = path.read_text(encoding="utf-8")
        for link in re.findall(r"\]\(([^)\n]+)\)", text):
            raw = link.split("#", 1)[0]
            if not raw:
                continue
            target = (path.parent / raw).resolve()
            if target not in refs:
                raise ValueError(f"无效运行时引用 {path.name} -> {link}")
            if path == entry:
                linked.add(target)
    if linked != refs:
        raise ValueError("存在未从 SKILL.md 直接链接的参考文档")

    forbidden = ["ai回复.md", "ruan-ui-review-设计稿", "/home/ruan/", "AI workspace/skills/ruan-ui-review"]
    body = "\n".join(p.read_text(encoding="utf-8") for p in actual if p.suffix in {".md", ".yaml"})
    if any(token in body for token in forbidden):
        raise ValueError("运行包含开发期或个人路径信息")


def publish(meta):
    if INSTALL.is_symlink():
        raise ValueError(f"install 不能是符号链接 {INSTALL}")
    INSTALL.mkdir(parents=True, exist_ok=True)
    for existing in (INSTALL / NAME, INSTALL / ".release.json"):
        if existing.is_symlink():
            raise ValueError(f"成品不能是符号链接 {existing}")
    if (INSTALL / NAME).exists() or (INSTALL / ".release.json").exists():
        verify(INSTALL)
    with tempfile.TemporaryDirectory(dir=INSTALL, prefix=".build-") as temp:
        stage = Path(temp)
        shutil.copytree(SOURCE, stage / NAME)
        (stage / ".release.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        verify(stage)
        moved, added = [], []
        try:
            for name in (NAME, ".release.json"):
                dest = INSTALL / name
                backup = stage / f"previous-{name}"
                if dest.exists():
                    dest.rename(backup)
                    moved.append((backup, dest))
                (stage / name).rename(dest)
                added.append(dest)
            verify(INSTALL)
        except BaseException:
            for dest in added:
                if dest.exists():
                    dest.rename(stage / dest.name)
            for backup, dest in moved:
                if backup.exists():
                    backup.rename(dest)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--build", action="store_true")
    action.add_argument("--verify", action="store_true")
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser.add_argument("--validator", type=Path, default=home / "skills/.system/skill-creator/scripts/quick_validate.py")
    args = parser.parse_args()

    design = target_design()
    version = design.stem
    validate_runtime(SOURCE, version)
    subprocess.run([sys.executable, "-B", args.validator, SOURCE], check=True)
    meta = {
        "version": version,
        "design_document": design.relative_to(ROOT).as_posix(),
        "skill_name": NAME,
        "design_sha256": digest(design),
        "artifact_sha256": artifact_hash(SOURCE),
    }
    if args.build:
        publish(meta)
    if verify(INSTALL) != meta:
        raise ValueError("成品、发布清单与开发源不一致")
    validate_runtime(INSTALL / NAME, version)
    subprocess.run([sys.executable, "-B", args.validator, INSTALL / NAME], check=True)
    print(f"{NAME} {version} 校验通过  {meta['artifact_sha256']}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError, yaml.YAMLError) as exc:
        sys.exit(f"发布检查失败，{exc}")
