#!/usr/bin/env python3
"""Enable local-ADB WebView diagnostics in the isolated developer package only.

Does not enable device-wide debugging, open a network port, or alter the official
app. The developer package can then expose its existing, URL-free player metrics.
No screenshot or recording API is needed.
"""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("decoded", type=Path)
    args = parser.parse_args()
    manifest = ET.parse(args.decoded / "AndroidManifest.xml").getroot()
    if manifest.get("package") != "rocks.aston.hongguotv.mpv.mars":
        raise SystemExit("Diagnostics are restricted to the separate developer package")
    folder = args.decoded / "smali_classes3/rocks/aston/hongguotv"
    main_activity = folder / "MainActivity.smali"
    source = main_activity.read_text()
    pattern = r"(?ms)(^\.method protected onCreate\(Landroid/os/Bundle;\)V\n.*?^    invoke-super \{p0, p1\}, Landroid/app/Activity;->onCreate\(Landroid/os/Bundle;\)V)"
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise SystemExit("Unexpected developer MainActivity entry point")
    if "setWebContentsDebuggingEnabled(Z)V" not in source:
        hook = "\n\n    const/4 v0, 0x1\n\n    invoke-static {v0}, Landroid/webkit/WebView;->setWebContentsDebuggingEnabled(Z)V"
        source = source[:matches[0].end()] + hook + source[matches[0].end():]
        main_activity.write_text(source)
    # Keep generation and parsing consistent with the developer-only manifest
    # scheme. The publisher's regular app retains the original hongguo scheme.
    home = folder / "TvHomeChannelManager.smali"
    source = home.read_text()
    source = source.replace('"hongguo"', '"hongguo-mars-preview"')
    home.write_text(source)
    print("Developer-only local WebView diagnostics and URI namespace prepared")


if __name__ == "__main__":
    main()
