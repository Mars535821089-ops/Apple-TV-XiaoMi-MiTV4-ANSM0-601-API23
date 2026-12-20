#!/usr/bin/env python3
"""Prepare a reproducible, project-local source fork with the owned UI module."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from patch_hongguo_episode_handoff import patch as patch_episode_handoff
from patch_hongguo_episode_artwork import patch as patch_episode_artwork
from patch_hongguo_source_recovery import patch as patch_source_recovery
from patch_hongguo_quality_dimensions import patch as patch_quality_dimensions
from patch_hongguo_media_dimensions import patch as patch_media_dimensions
from patch_hongguo_repair_diagnostics import patch as patch_repair_diagnostics
from patch_hongguo_repair_diagnostics import patch_validation
from patch_hongguo_repair_diagnostics import patch_startup, patch_startup_gate

ROOT = Path(__file__).resolve().parents[1]
PATHS = [
    "core/cmd/hongguotv/ui/index.html",
    "core/cmd/hongguotv/ui/app.js",
    "core/cmd/hongguotv/ui/app.css",
    "core/cmd/hongguotv/ui/playback-recovery.js",
    "core/cmd/hongguotv/ui/mars-smooth-motion.js",
    "core/cmd/hongguotv/playback_profile.go",
    "core/cmd/hongguotv/profile_identity_retry_test.go",
    "core/cmd/hongguotv/minireel.go",
    "core/cmd/hongguotv/quality_dimensions_test.go",
    "core/cmd/hongguotv/minireel_source_sequence.go",
    "core/cmd/hongguotv/mars_media_dimensions.go",
    "core/cmd/hongguotv/media_dimensions_test.go",
    "core/cmd/hongguotv/playback_repair.go",
    "core/cmd/hongguotv/repair_diagnostics_test.go",
    "core/internal/jsupdate/manager.go",
    "core/internal/jsupdate/validation_deadline_test.go",
    "core/cmd/hongguotv/main.go",
    "core/cmd/hongguotv/repair_startup_test.go",
]


def apply_profile_identity_retry(source):
    target = source / "core/cmd/hongguotv/playback_profile.go"
    text = target.read_text()
    marker = "func (r *nativeProfileRuntime) resolveOnce("
    if marker in text:
        if "refreshAfterEmpty(ctx, d)" not in text or 'upstream.Code != "VIDEO_MODEL_EMPTY"' not in text:
            raise SystemExit("Existing native profile identity retry differs")
    else:
        signature = "func (r *nativeProfileRuntime) Resolve(ctx context.Context, in resolverwire.Request) ([]resolverwire.Option, error) {\n"
        if text.count(signature) != 1:
            raise SystemExit("Unexpected native playback profile resolver")
        wrapper = '''func (r *nativeProfileRuntime) Resolve(ctx context.Context, in resolverwire.Request) ([]resolverwire.Option, error) {
\td, identityErr := r.identity.get(ctx)
\tout, err := r.resolveOnce(ctx, in)
\tif err == nil || ctx.Err() != nil {
\t\treturn out, err
\t}
\tvar upstream *jsresolver.Error
\tif identityErr != nil || !errors.As(err, &upstream) || upstream.Code != "VIDEO_MODEL_EMPTY" {
\t\treturn nil, err
\t}
\tif _, refreshErr := r.identity.refreshAfterEmpty(ctx, d); refreshErr != nil {
\t\tif ctx.Err() != nil {
\t\t\treturn nil, ctx.Err()
\t\t}
\t\treturn nil, err
\t}
\treturn r.resolveOnce(ctx, in)
}

'''
        text = text.replace(signature, wrapper + signature.replace("Resolve", "resolveOnce", 1), 1)
        target.write_text(text)
    test_source = ROOT / "patches/hongguo/profile_identity_retry_test.go"
    test_target = source / "core/cmd/hongguotv/profile_identity_retry_test.go"
    if test_target.exists() and test_target.read_bytes() != test_source.read_bytes():
        raise SystemExit("Existing playback identity regression test differs")
    if not test_target.exists():
        shutil.copyfile(test_source, test_target)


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
    target = source / "core/cmd/hongguotv/ui/mars-smooth-motion.js"
    index = source / PATHS[0]
    html = index.read_text()
    script = '  <script src="/mars-smooth-motion.js"></script>'
    anchor = '  <script src="/app.js"></script>'
    if html.count(anchor) != 1 or html.count(script) > 1:
        raise SystemExit("Publisher UI integration point changed")
    if script not in html:
        index.write_text(html.replace(anchor, anchor + "\n" + script))
    app = source / "core/cmd/hongguotv/ui/app.js"
    css = source / "core/cmd/hongguotv/ui/app.css"
    patched_app, patched_css = patch_episode_artwork(patch_episode_handoff(app.read_text()), css.read_text())
    policy = source / "core/cmd/hongguotv/ui/playback-recovery.js"
    patched_app, patched_policy = patch_source_recovery(patched_app, policy.read_text())
    app.write_text(patched_app)
    css.write_text(patched_css)
    policy.write_text(patched_policy)
    if not target.exists() or target.read_bytes() != own.read_bytes():
        shutil.copyfile(own, target)
    apply_profile_identity_retry(source)
    media = source / 'core/cmd/hongguotv/minireel.go'
    media.write_text(patch_quality_dimensions(media.read_text()))
    shutil.copyfile(ROOT / 'patches/hongguo/quality_dimensions_test.go', source / 'core/cmd/hongguotv/quality_dimensions_test.go')
    sequence = source / 'core/cmd/hongguotv/minireel_source_sequence.go'
    sequence.write_text(patch_media_dimensions(sequence.read_text()))
    shutil.copyfile(ROOT / 'src/hongguo/go/media_dimensions.go', source / 'core/cmd/hongguotv/mars_media_dimensions.go')
    shutil.copyfile(ROOT / 'patches/hongguo/media_dimensions_test.go', source / 'core/cmd/hongguotv/media_dimensions_test.go')
    repair = source / 'core/cmd/hongguotv/playback_repair.go'
    repair.write_text(patch_startup(patch_repair_diagnostics(repair.read_text())))
    shutil.copyfile(ROOT / 'patches/hongguo/repair_diagnostics_test.go', source / 'core/cmd/hongguotv/repair_diagnostics_test.go')
    manager = source / 'core/internal/jsupdate/manager.go'
    manager.write_text(patch_validation(manager.read_text()))
    shutil.copyfile(ROOT / 'patches/hongguo/validation_deadline_test.go', source / 'core/internal/jsupdate/validation_deadline_test.go')
    main_source = source / 'core/cmd/hongguotv/main.go'
    main_source.write_text(patch_startup_gate(main_source.read_text()))
    shutil.copyfile(ROOT / 'patches/hongguo/repair_startup_test.go', source / 'core/cmd/hongguotv/repair_startup_test.go')
    if git("status", "--porcelain"):
        subprocess.run(["git", "add", *PATHS], cwd=source, check=True)
        subprocess.run(["git", "commit", "-m", "fix: tighten consecutive episode playback"], cwd=source, check=True)
    receipt = {"upstream_base": args.base_commit, "source_commit": git("rev-parse", "HEAD"), "version": args.version,
               "ui_sha256": hashlib.sha256(own.read_bytes()).hexdigest(), "profile_identity_retry": True,
               "automatic_full_prefetch_handoff_ms": 6500, "android_mpv_episode_artwork": True,
               "android_mpv_automatic_empty_source_retry": 1,
               "independent_quality_and_dimensions": True, "prepared_container_dimensions": True}
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
