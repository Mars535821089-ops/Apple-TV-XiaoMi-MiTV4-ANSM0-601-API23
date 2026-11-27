#!/usr/bin/env python3
"""Compile only the owned controller into an API23 DEX; never ship the test MPVLib."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--decoded", type=Path, required=True)
    parser.add_argument("--base-apk", type=Path, required=True)
    parser.add_argument("--r8", type=Path, required=True)
    parser.add_argument("--apktool", type=Path, required=True)
    parser.add_argument("--java-bin", type=Path, required=True)
    args = parser.parse_args()
    volume = Path("/Volumes/Mars-私人服务器/内置盘写入统一管理")
    if not volume.is_dir() or volume.stat().st_dev == Path("/").stat().st_dev or not args.decoded.resolve().is_relative_to(volume.resolve()):
        raise SystemExit("Mounted external build directory required")
    with tempfile.TemporaryDirectory(prefix="owned-controller-", dir=args.decoded.parent) as temporary:
        work = Path(temporary)
        environment = dict(os.environ, TMPDIR=str(work))
        classes = work / "classes"
        classes.mkdir()
        names = ("MarsSmoothMotionController", "MarsPlaybackTransport", "MarsOfficialUpdatePolicy")
        sources = [ROOT / ("src/hongguo/java/rocks/aston/hongguotv/" + name + ".java") for name in names]
        sources.append(ROOT / "tests/hongguo/java/rocks/aston/hongguotv/MPVLib.java")
        subprocess.run([str(args.java_bin / "javac"), "--release", "8", "-Xlint:-options", "-d", str(classes), *map(str,sources)], env=environment, check=True)
        own = work / "own.jar"
        with zipfile.ZipFile(own,"w") as archive:
            for path in classes.rglob("*.class"):
                if any(path.name == name + ".class" or path.name.startswith(name + "$") for name in names):
                    archive.write(path, path.relative_to(classes))
        dex = work / "dex"
        dex.mkdir()
        java = str(args.java_bin / "java")
        subprocess.run([java,"-cp",str(args.r8),"com.android.tools.r8.D8","--release","--no-desugaring","--min-api","23","--output",str(dex),str(own)],env=environment,check=True)
        tiny = work / "owned.apk"
        with zipfile.ZipFile(args.base_apk) as base, zipfile.ZipFile(tiny,"w") as archive:
            archive.write(dex / "classes.dex","classes.dex")
            for name in ("AndroidManifest.xml","resources.arsc"):
                archive.writestr(name,base.read(name))
        decoded = work / "decoded"
        subprocess.run([java,"-Djava.io.tmpdir="+str(work),"-jar",str(args.apktool),"d","-r","-o",str(decoded),str(tiny)],env=environment,check=True)
        sources = list((decoded / "smali").rglob("*.smali"))
        if not sources or any(not any(p.name == name + ".smali" or p.name.startswith(name + "$") for name in names) for p in sources):
            raise SystemExit("Unexpected/fake class in owned controller DEX")
        destination = args.decoded / "smali_classes4"
        for path in sources:
            target = destination / path.relative_to(decoded / "smali")
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(path,target)
        print("Owned controller classes compiled for API23:",len(sources))


if __name__ == "__main__":
    main()
