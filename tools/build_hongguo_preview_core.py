#!/usr/bin/env python3
"""Build the pinned publisher repair as an Android23 ARMv7 PIE, without a global SDK install."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import re
from hongguo_freshness import require_current


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--go", type=Path, required=True)
    parser.add_argument("--ndk-prebuilt", type=Path, required=True)
    parser.add_argument("--lld", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--version", help="Defaults to upstream appVersion + -mars-dev1")
    args = parser.parse_args()
    if args.version is not None and not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-mars-(?:preview|dev)[1-9][0-9]*", args.version):
        raise SystemExit("Unexpected source-preview version")
    volume = Path("/Volumes/Mars-私人服务器/内置盘写入统一管理")
    if not volume.is_dir() or volume.stat().st_dev == Path("/").stat().st_dev:
        raise SystemExit("External build volume is unavailable")
    for path in (args.output, args.ndk_prebuilt, args.go):
        if not path.resolve().is_relative_to(volume.resolve()):
            raise SystemExit("Build outputs and downloaded toolchains must be external")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=args.source, text=True).strip()
    if commit != args.commit:
        raise SystemExit("Source commit differs from the reviewed repair")
    subprocess.run(["git", "diff", "--exit-code"], cwd=args.source, check=True)
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"], cwd=args.source).strip():
        raise SystemExit("Uncommitted source or untracked embedded data")
    gradle = (args.source / "android/app/build.gradle").read_text()
    app_versions = re.findall(r'(?m)^\s*def appVersion\s*=\s*"([0-9]+\.[0-9]+\.[0-9]+)"\s*$', gradle)
    if len(app_versions) != 1:
        raise SystemExit("Expected one upstream appVersion literal")
    lock = json.loads((Path(__file__).resolve().parents[1] / 'dependencies.hongguo.json').read_text())
    current = require_current(lock['official_mpv'])
    if app_versions[0] != current['version_name']:
        raise SystemExit('Source version differs from current stable publisher baseline')
    custom_version = args.version or app_versions[0] + "-mars-dev1"
    if not custom_version.startswith(app_versions[0] + "-mars-"):
        raise SystemExit("Custom version prefix differs from upstream appVersion")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    temp = output / "temp"
    temp.mkdir(exist_ok=True)
    resource = output / "clang-resource"
    (resource / "lib/linux/arm").mkdir(parents=True, exist_ok=True)
    xcode_resource = Path(subprocess.check_output(["xcrun", "clang", "-print-resource-dir"], text=True).strip())
    include = resource / "include"
    if not include.exists():
        include.symlink_to(xcode_resource / "include", target_is_directory=True)
    for name, relative in (("libclang_rt.builtins-arm-android.a", "lib/linux"), ("libunwind.a", "lib/linux/arm")):
        libraries = list((args.ndk_prebuilt / "lib/clang").rglob(name))
        if len(libraries) != 1:
            raise SystemExit("Ambiguous or absent ARM runtime: " + name)
        shutil.copy2(libraries[0], resource / relative / name)
    linker = output / "ld.lld"
    linker.write_text("#!/bin/sh\nexec " + shlex.quote(str(args.lld)) + " -flavor gnu \"$@\"\n")
    linker.chmod(0o755)
    compiler = output / "armv7a-linux-androideabi23-clang"
    common = "xcrun clang --target=armv7a-linux-androideabi23 --sysroot=" + shlex.quote(str(args.ndk_prebuilt / "sysroot")) + " -resource-dir=" + shlex.quote(str(resource))
    compiler.write_text("#!/bin/sh\nfor argument do\n  case \"$argument\" in\n    -c|-E|-S|-fsyntax-only) exec " + common + " \"$@\" ;;\n  esac\ndone\nexec " + common + " -fuse-ld=" + shlex.quote(str(linker)) + " \"$@\"\n")
    compiler.chmod(0o755)
    check = output / "android-abi-check.c"
    check.write_text("int main(void){return 0;}\n")
    subprocess.run([str(compiler), "-fPIE", "-pie", str(check), "-o", str(output / "android-abi-check")], check=True)
    version = custom_version + "-" + commit
    environment = os.environ.copy()
    environment.update(GOTOOLCHAIN="local", GOOS="android", GOARCH="arm", GOARM="7", CGO_ENABLED="1", CC=str(compiler), TMPDIR=str(temp), CGO_LDFLAGS="-Wl,-z,max-page-size=4096", GOFLAGS="-p=2")
    core = output / "libhongguotv.so"
    print("Building Android23 ARMv7 source repair " + commit, flush=True)
    subprocess.run([str(args.go), "build", "-trimpath", "-buildmode=pie", "-ldflags", "-s -w -X main.version=" + version, "-o", str(core), "./core/cmd/hongguotv"], cwd=args.source, env=environment, check=True)
    receipt = {"source_commit": commit, "core_version": version, "go": subprocess.check_output([str(args.go), "version"], text=True).strip(), "clang": subprocess.check_output(["xcrun", "clang", "--version"], text=True).splitlines()[0], "target": "android/armv7/API23", "core": str(core), "bytes": core.stat().st_size}
    (output / "core-build-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
