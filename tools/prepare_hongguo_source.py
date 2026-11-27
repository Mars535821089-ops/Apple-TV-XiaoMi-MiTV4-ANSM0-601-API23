#!/usr/bin/env python3
"""Prepare a reproducible, project-local source fork with the owned UI module."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PATHS = ["core/cmd/hongguotv/ui/index.html", "core/cmd/hongguotv/ui/mars-smooth-motion.js"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    if not source.is_relative_to((ROOT / "local").resolve()):
        raise SystemExit("Use a separate project-local clone, not an unrelated checkout")
    def git(*arguments):
        return subprocess.check_output(["git", *arguments], cwd=source, text=True).strip()
    if git("status", "--porcelain", "--untracked-files=all"):
        raise SystemExit("Preserve or commit existing source work first")
    subprocess.run(["git", "merge-base", "--is-ancestor", args.base_commit, "HEAD"], cwd=source, check=True)
    changed = set(git("diff", "--name-only", args.base_commit, "HEAD").splitlines())
    if not changed.issubset(set(PATHS)):
        raise SystemExit("Source fork contains changes outside the owned UI integration")
    own = ROOT / "src/hongguo/ui/mars-smooth-motion.js"
    target = source / PATHS[1]
    index = source / PATHS[0]
    html = index.read_text()
    script = '  <script src="/mars-smooth-motion.js"></script>'
    anchor = '  <script src="/app.js"></script>'
    if html.count(anchor) != 1 or html.count(script) > 1:
        raise SystemExit("Publisher UI integration point changed")
    if script not in html:
        index.write_text(html.replace(anchor, anchor + "\n" + script))
    if not target.exists() or target.read_bytes() != own.read_bytes():
        shutil.copyfile(own, target)
    if git("status", "--porcelain"):
        subprocess.run(["git", "add", *PATHS], cwd=source, check=True)
        subprocess.run(["git", "commit", "-m", "feat: integrate owned default-off developer smoothing UI"], cwd=source, check=True)
    receipt = {"upstream_base": args.base_commit, "source_commit": git("rev-parse", "HEAD"), "version": args.version,
               "ui_sha256": hashlib.sha256(own.read_bytes()).hexdigest()}
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
