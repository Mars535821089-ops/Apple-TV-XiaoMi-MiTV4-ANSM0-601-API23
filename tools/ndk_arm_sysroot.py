#!/usr/bin/env python3
"""Extract the ARM/API23 data needed for a local preview build from an official NDK ZIP.

Uses validated HTTPS byte ranges and ZIP CRC checks, not a claim that the partial
archive passed the publisher's full-archive digest. Does not install an SDK or
change the host compiler. Outputs must reside on the mounted external volume.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import urllib.request
import zipfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("metadata", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    volume = Path("/Volumes/Mars-私人服务器/内置盘写入统一管理")
    if not volume.is_dir() or volume.stat().st_dev == Path("/").stat().st_dev:
        raise SystemExit("External volume is unavailable; no internal fallback")
    target = args.destination.resolve()
    if not target.is_relative_to(volume.resolve()):
        raise SystemExit("Destination must be on the external build volume")
    metadata = json.loads(args.metadata.read_text())
    url, size = metadata["url"], metadata["size"]
    if not url.startswith("https://dl.google.com/android/repository/android-ndk-"):
        raise SystemExit("Not an official NDK archive URL")
    target.mkdir(parents=True, exist_ok=True)
    sparse = target / "ndk-range-cache.zip.partial"
    downloaded = 0

    def fetch(start, end):
        nonlocal downloaded
        request = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
        with urllib.request.urlopen(request, timeout=45) as response:
            if response.status != 206 or response.headers.get("Content-Range") != f"bytes {start}-{end}/{size}":
                raise ValueError("Server did not honor the exact byte range")
            body = response.read(end - start + 2)
        if len(body) != end - start + 1:
            raise ValueError("Short or oversized range")
        downloaded += len(body)
        with sparse.open("r+b") as stream:
            stream.seek(start)
            stream.write(body)

    with sparse.open("wb") as stream:
        stream.truncate(size)
    fetch(metadata["cd_offset"], size - 1)
    with zipfile.ZipFile(sparse) as archive:
        entries = archive.infolist()
        hosts = sorted({i.filename.split("/prebuilt/")[1].split("/")[0] for i in entries if "/toolchains/llvm/prebuilt/" in i.filename})
        host = "darwin-arm64" if "darwin-arm64" in hosts else "darwin-x86_64"
        prefix = next(i.filename.split("/toolchains/")[0] for i in entries if "/toolchains/llvm/prebuilt/" in i.filename) + f"/toolchains/llvm/prebuilt/{host}/"

        def wanted(info):
            name = info.filename
            if not name.startswith(prefix) or info.is_dir():
                return False
            relative = name[len(prefix):]
            if relative.startswith("sysroot/usr/include/"):
                return "/c++/" not in relative
            arm = "sysroot/usr/lib/arm-linux-androideabi/"
            if relative.startswith(arm):
                suffix = relative[len(arm):]
                return "/" not in suffix or suffix.startswith("23/")
            return relative.startswith("lib/clang/") and (
                "builtins-arm-android.a" in relative or
                "/lib/linux/arm/libunwind.a" in relative
            )

        selected = [i for i in entries if wanted(i)]
        if not selected or not any("builtins-arm-android.a" in i.filename for i in selected):
            raise SystemExit("Required ARM compiler runtime is missing")
        ranges = []
        for info in sorted(selected, key=lambda i: i.header_offset):
            start = info.header_offset
            end = start + 30 + len(info.filename.encode()) + 65535 + info.compress_size
            end = min(end, metadata["cd_offset"] - 1)
            if ranges and start - ranges[-1][1] < 65536 and end - ranges[-1][0] < 8 * 1024 * 1024:
                ranges[-1][1] = max(ranges[-1][1], end)
            else:
                ranges.append([start, end])
        print(json.dumps({"entries": len(selected), "ranges": len(ranges), "range_bytes": sum(b-a+1 for a,b in ranges), "archive_bytes": size}), flush=True)
        for index, (start, end) in enumerate(ranges):
            fetch(start, end)
            print(f"Fetched sysroot range {index+1}/{len(ranges)}", flush=True)
        extracted = target / "prebuilt"
        hashes = {}
        import hashlib
        for info in selected:
            relative = Path(info.filename[len(prefix):])
            destination = extracted / relative
            if not destination.resolve().is_relative_to(extracted.resolve()):
                raise ValueError("Unsafe archive path")
            body = archive.read(info)  # zipfile validates the entry CRC.
            destination.parent.mkdir(parents=True, exist_ok=True)
            if stat.S_ISLNK(info.external_attr >> 16):
                link = body.decode()
                if not (destination.parent / link).resolve().is_relative_to(extracted.resolve()):
                    raise ValueError("Unsafe archive symlink")
                if destination.is_symlink():
                    destination.unlink()
                os.symlink(link, destination)
            else:
                destination.write_bytes(body)
            hashes[str(relative)] = hashlib.sha256(body).hexdigest()
        receipt = {"url": url, "host": host, "sysroot": str(extracted / "sysroot"), "downloaded_bytes": downloaded, "verification": "Official HTTPS exact ranges and per-entry ZIP CRC; full archive hash not verified", "entries_sha256": hashes}
        (target / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        print("ARM sysroot extracted with per-entry CRC verification", flush=True)


if __name__ == "__main__":
    main()
