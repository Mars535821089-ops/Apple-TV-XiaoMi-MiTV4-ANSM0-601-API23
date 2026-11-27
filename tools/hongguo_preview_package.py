#!/usr/bin/env python3
"""Prepare an isolated ARMv7 Hongguo preview, keeping the official installation intact.

Input: apktool-decoded official MPV authenticated by its publisher manifest, and a source-built
Android/API23 ARMv7 PIE. This tool does not sign, install, bypass access checks,
or read account credentials. A separate preview signature is required.
"""
import argparse
from hongguo_freshness import require_current
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import xml.etree.ElementTree as ET
import zipfile

OLD_PACKAGE = "rocks.aston.hongguotv.mpv"
PREVIEW_PACKAGE = OLD_PACKAGE + ".mars"
ANDROID = "{http://schemas.android.com/apk/res/android}"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-manifest", type=Path, required=True,
                        help="Trusted publisher update-mpv JSON for the exact official APK")
    parser.add_argument("--base-apk", type=Path, required=True)
    parser.add_argument("--decoded", type=Path, required=True)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--version", help="Defaults to publisher version + -mars-dev1")
    args = parser.parse_args()
    publisher = json.loads(args.base_manifest.read_text())
    require_current(publisher)
    if publisher.get("variant") != "mpv" or publisher.get("package_name") != OLD_PACKAGE:
        raise SystemExit("Publisher manifest must describe the official MPV package")
    base_version = publisher.get("version_name")
    if not isinstance(base_version, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", base_version):
        raise SystemExit("Invalid publisher base version")
    version_code = publisher.get("version_code")
    min_sdk = publisher.get("min_sdk")
    size = publisher.get("size")
    if type(version_code) is not int or version_code <= 0:
        raise SystemExit("Invalid publisher version code")
    if type(min_sdk) is not int or not 1 <= min_sdk <= 23:
        raise SystemExit("Publisher base does not support Android API23")
    if type(size) is not int or size <= 0 or args.base_apk.stat().st_size != size:
        raise SystemExit("Official base APK exact size mismatch")
    base_sha256 = publisher.get("sha256")
    if not isinstance(base_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", base_sha256):
        raise SystemExit("Invalid publisher SHA256")
    if sha(args.base_apk) != base_sha256:
        raise SystemExit("Official base APK checksum mismatch")
    version = args.version or base_version + "-mars-dev1"
    if not re.fullmatch(re.escape(base_version) + r"-mars-(?:preview|dev)[1-9][0-9]*", version):
        raise SystemExit("Custom version must match the publisher base and use -mars-devN or -mars-previewN")
    if not re.fullmatch(r"[0-9a-f]{40}", args.source_commit):
        raise SystemExit("A real full source commit is required")
    volume = Path("/Volumes/Mars-私人服务器/内置盘写入统一管理")
    if not volume.is_dir() or volume.stat().st_dev == Path("/").stat().st_dev:
        raise SystemExit("External volume unavailable")
    decoded = args.decoded.resolve()
    if not decoded.is_relative_to(volume.resolve()) or decoded.name != "preview-apk":
        raise SystemExit("Refusing an unexpected decoded-package destination")
    if not args.receipt.resolve().is_relative_to(volume.resolve()):
        raise SystemExit("Package receipt must remain on the external volume")
    core = args.core.read_bytes()
    if len(core) < 52 or core[:6] != b"\x7fELF\x01\x01" or struct.unpack_from("<HH", core, 16) != (3, 40):
        raise SystemExit("Core must be an ELF32 little-endian ARM PIE")
    phoff, = struct.unpack_from("<I", core, 28)
    phsize, phcount = struct.unpack_from("<HH", core, 42)
    interpreters = []
    for i in range(phcount):
        kind, offset, _, _, length = struct.unpack_from("<5I", core, phoff + phsize*i)
        if kind == 3:
            interpreters.append(core[offset:offset+length].rstrip(b"\0"))
    if interpreters != [b"/system/bin/linker"]:
        raise SystemExit("Core does not use the Android ARM linker")
    expected_core = version + "-" + args.source_commit
    if expected_core.encode() not in core:
        raise SystemExit("Core source-version identity is absent")
    manifest = decoded / "AndroidManifest.xml"
    tree = ET.parse(manifest)
    root = tree.getroot()
    if root.get("package") != OLD_PACKAGE:
        raise SystemExit("Decoded source is not the untouched official MPV package")
    metadata = decoded / "apktool.yml"
    yaml = metadata.read_text()
    def yaml_value(key):
        values = re.findall(r"(?m)^\s+" + re.escape(key) + r":\s*([^\n]+)$", yaml)
        if len(values) != 1:
            raise SystemExit("Ambiguous or missing APK metadata: " + key)
        return values[0].strip().strip("\"'")

    if yaml_value("versionName") != base_version or int(yaml_value("versionCode")) != version_code:
        raise SystemExit("Decoded APK version differs from publisher manifest")
    if int(yaml_value("minSdkVersion")) != min_sdk:
        raise SystemExit("Decoded Android version floor differs from publisher manifest")
    target_sdk = int(yaml_value("targetSdkVersion"))
    if target_sdk < 23:
        raise SystemExit("Unexpected APK target SDK")
    if root.get(ANDROID + "versionName") not in (None, base_version):
        raise SystemExit("Decoded manifest version differs from publisher manifest")
    if root.get(ANDROID + "versionCode") not in (None, str(version_code)):
        raise SystemExit("Decoded manifest version code differs from publisher manifest")
    app_configs = [path for folder in decoded.glob("smali*")
                   for path in folder.glob("rocks/aston/hongguotv/BuildConfig.smali")]
    if len(app_configs) != 1:
        raise SystemExit("Expected one application BuildConfig")
    app_config = app_configs[0]
    config = app_config.read_text()
    if not re.search(r"(?m)^\.class[^\n]* Lrocks/aston/hongguotv/BuildConfig;\s*$", config):
        raise SystemExit("Unexpected application BuildConfig class")
    originals = re.findall(r'(?m)^\.field[^\n]* CORE_VERSION:Ljava/lang/String; = "([^"\n]+)"$', config)
    if len(originals) != 1 or not originals[0].startswith(base_version + "-") or originals[0] == base_version + "-":
        raise SystemExit("Application CORE_VERSION does not match the publisher base")
    original_core = originals[0]
    names = re.findall(r'(?m)^\.field[^\n]* VERSION_NAME:Ljava/lang/String; = "([^"\n]+)"$', config)
    codes = re.findall(r'(?m)^\.field[^\n]* VERSION_CODE:I = (\S+)$', config)
    ids = re.findall(r'(?m)^\.field[^\n]* APPLICATION_ID:Ljava/lang/String; = "([^"\n]+)"$', config)
    if names != [base_version] or len(codes) != 1 or int(codes[0], 0) != version_code or ids != [OLD_PACKAGE]:
        raise SystemExit("Application BuildConfig does not match the publisher manifest")
    main_activities = [path for folder in decoded.glob("smali*")
                       for path in folder.glob("rocks/aston/hongguotv/MainActivity.smali")]
    if not any('"' + original_core + '"' in path.read_text() for path in main_activities):
        raise SystemExit("Original Java core-identity check is absent")
    yaml, count = re.subn(r"(?m)^  minSdkVersion: .+$", "  minSdkVersion: 23", yaml)
    if count != 1:
        raise SystemExit("Unexpected APK minimum-SDK metadata")
    yaml, count = re.subn(r"(?m)^  versionCode: .+$", f"  versionCode: {version_code}", yaml)
    if count != 1:
        raise SystemExit("Unexpected APK version-code metadata")
    yaml, count = re.subn(r"(?m)^  versionName: .+$", "  versionName: " + version, yaml)
    if count != 1:
        raise SystemExit("Unexpected APK version-name metadata")
    ET.register_namespace("android", ANDROID[1:-1])
    for node in root.iter():
        for key, value in list(node.attrib.items()):
            if value.startswith(OLD_PACKAGE):
                node.set(key, PREVIEW_PACKAGE + value[len(OLD_PACKAGE):])
        if node.tag == "data" and node.get(ANDROID + "scheme") == "hongguo":
            node.set(ANDROID + "scheme", "hongguo-mars-preview")
    root.set("package", PREVIEW_PACKAGE)
    root.set(ANDROID + "versionCode", str(version_code))
    root.set(ANDROID + "versionName", version)
    sdk = root.find("uses-sdk")
    if sdk is None:
        sdk = ET.Element("uses-sdk")
        root.insert(0, sdk)
    sdk.set(ANDROID + "minSdkVersion", "23")
    sdk.set(ANDROID + "targetSdkVersion", str(target_sdk))
    tree.write(manifest, encoding="utf-8", xml_declaration=True)
    metadata.write_text(yaml)
    changed = []
    for folder in decoded.glob("smali*"):
        # The unminified publisher application owns these identity literals.
        # Do not rewrite or repeatedly read unrelated AndroidX/media classes.
        for path in (folder / "rocks/aston/hongguotv").rglob("*.smali"):
            original = path.read_text()
            text = original.replace('"' + original_core + '"', '"' + expected_core + '"')
            text = text.replace('"' + OLD_PACKAGE + '.', '"' + PREVIEW_PACKAGE + '.')
            text = text.replace('"' + OLD_PACKAGE + '"', '"' + PREVIEW_PACKAGE + '"')
            text = text.replace('"' + base_version + '"', '"' + version + '"')
            if path == app_config:
                text = re.sub(r"(?m)^(\.field public static final VERSION_CODE:I = ).+$", lambda m: m[1] + hex(version_code), text)
            if text != original:
                path.write_text(text)
                changed.append(str(path.relative_to(decoded)))
    if not any(name.endswith("MainActivity.smali") for name in changed):
        raise SystemExit("Java core-identity check was not updated")
    # --no-assets decoding omits these; retain the upstream player notices and
    # profiles byte-for-byte instead of silently dropping package contents.
    with zipfile.ZipFile(args.base_apk) as original_apk:
        for entry in original_apk.infolist():
            if entry.filename.startswith("assets/") and not entry.is_dir():
                destination = decoded / entry.filename
                if not destination.resolve().is_relative_to(decoded):
                    raise SystemExit("Unsafe base-APK asset path")
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(original_apk.read(entry))
    for strings in (decoded / "res").glob("values*/strings.xml"):
        doc = ET.parse(strings)
        for string in doc.getroot().findall("string"):
            if string.get("name") == "app_name":
                string.text = "红果短剧·开发版"
        doc.write(strings, encoding="utf-8", xml_declaration=True)
    libraries = decoded / "lib"
    for abi in libraries.iterdir():
        if abi.name != "armeabi-v7a":
            shutil.rmtree(abi)
    target = libraries / "armeabi-v7a/libhongguotv.so"
    target.write_bytes(core)
    target.chmod(0o755)
    receipt = {"base_apk_sha256": base_sha256, "base_manifest": str(args.base_manifest),
               "base_version": base_version, "base_apk_bytes": size,
               "original_core_version": original_core, "target_sdk": target_sdk, "package": PREVIEW_PACKAGE,
               "version_name": version, "version_code": version_code,
               "core_version": expected_core, "source_commit": args.source_commit,
               "core_sha256": sha(args.core), "abi": "armeabi-v7a", "api": 23,
               "changed_smali": changed, "official": False,
               "original_application_unmodified": True}
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == "__main__":
    main()
