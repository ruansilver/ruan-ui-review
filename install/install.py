#!/usr/bin/env python3
"""Install the verified ruan-ui-review release into one Skills directory."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

NAME = "ruan-ui-review"
HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def artifact_hash(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"需要独立的 Skill 目录，拒绝符号链接或非目录 {root}")
    result = hashlib.sha256()
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if path.is_symlink():
            raise ValueError(f"不支持符号链接 {path}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"非常规文件 {path}")
        name = path.relative_to(root).as_posix()
        result.update(f"{name}\0{digest(path)}\n".encode())
    return result.hexdigest()


def verify(directory):
    meta = json.loads((directory / ".release.json").read_text(encoding="utf-8"))
    source = directory / NAME
    if not isinstance(meta, dict) or meta.get("skill_name") != NAME:
        raise ValueError("发布清单中的 Skill 名称不匹配")
    if artifact_hash(source) != meta.get("artifact_sha256"):
        raise ValueError("成品与发布清单不一致")
    content = (source / "SKILL.md").read_text(encoding="utf-8")
    parts = content.split("---\n", 2)
    if len(parts) != 3 or parts[0] or f"name: {NAME}" not in parts[1].splitlines():
        raise ValueError("Skill 入口名称不匹配")
    version = meta.get("version")
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(version)) or f'  version: "{version}"' not in parts[1].splitlines():
        raise ValueError("Skill 版本与清单不匹配")
    return meta


def install(parent, check):
    meta = verify(HERE)
    target = parent / NAME
    if target.is_symlink() or target.exists():
        if artifact_hash(target) != meta["artifact_sha256"]:
            raise ValueError(f"已有不同内容，请先将原目录移出 Skills 目录备份 {target}")
        return "已核验", target, meta["version"]
    if check:
        raise ValueError(f"尚未安装 {target}")
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent, prefix=f".{NAME}-") as tmp:
        staged = Path(tmp) / NAME
        shutil.copytree(HERE / NAME, staged)
        if artifact_hash(staged) != meta["artifact_sha256"]:
            raise ValueError("暂存副本与成品不一致")
        staged.rename(target)
    return "已安装", target, meta["version"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser.add_argument("--skills-dir", type=Path, default=home / "skills", help="目标父目录")
    parser.add_argument("--check", action="store_true", help="只核对目标和发布清单")
    args = parser.parse_args()
    try:
        action, target, version = install(args.skills_dir.expanduser(), args.check)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"安装检查失败，{exc}\n")
    print(f"{action} {NAME} {version}  {target}")


if __name__ == "__main__":
    main()
