#!/usr/bin/env python3
"""Add a default-off, actor-owned smoothing preference to the isolated developer bridge."""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET

BRIDGE = "Lrocks/aston/hongguotv/MpvPlayerBridge;"
METHODS = r'''
.method public smoothMotionEnabled()Z
    .locals 3
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->preferences:Landroid/content/SharedPreferences;
    const-string v1, "mars_smooth_motion"
    const/4 v2, 0x0
    invoke-interface {v0, v1, v2}, Landroid/content/SharedPreferences;->getBoolean(Ljava/lang/String;Z)Z
    move-result v0
    return v0
.end method

.method public setSmoothMotionEnabled(Z)V
    .locals 3
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->preferences:Landroid/content/SharedPreferences;
    invoke-interface {v0}, Landroid/content/SharedPreferences;->edit()Landroid/content/SharedPreferences$Editor;
    move-result-object v0
    const-string v1, "mars_smooth_motion"
    invoke-interface {v0, v1, p1}, Landroid/content/SharedPreferences$Editor;->putBoolean(Ljava/lang/String;Z)Landroid/content/SharedPreferences$Editor;
    move-result-object v0
    invoke-interface {v0}, Landroid/content/SharedPreferences$Editor;->apply()V
    invoke-virtual {p0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->requestSmoothMotionStatus()V
    return-void
.end method

.method public requestSmoothMotionStatus()V
    .locals 1
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->handler:Landroid/os/Handler;
    invoke-virtual {v0, p0}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z
    return-void
.end method

.method public smoothMotionStatus()Ljava/lang/String;
    .locals 4
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->session:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;
    iget-object v1, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSmoothSession:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;
    if-ne v0, v1, :pending
    iget-object v1, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->player:Lrocks/aston/hongguotv/MPVLib;
    iget-object v2, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSmoothPlayer:Lrocks/aston/hongguotv/MPVLib;
    if-ne v1, v2, :pending
    iget-object v3, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSmoothStatus:Ljava/lang/String;
    if-eqz v3, :pending
    iget-object v1, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->session:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;
    if-ne v0, v1, :pending
    return-object v3
    :pending
    const-string v0, "{\"state\":\"pending\",\"configured\":false}"
    return-object v0
.end method

.method public run()V
    .locals 7
    iget-boolean v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->destroyed:Z
    if-nez v0, :done
    iget-boolean v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->background:Z
    if-nez v0, :done
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->stopFence:Lrocks/aston/hongguotv/MpvStopFence;
    invoke-virtual {v0}, Lrocks/aston/hongguotv/MpvStopFence;->isActive()Z
    move-result v0
    if-nez v0, :done
    iget-object v1, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->player:Lrocks/aston/hongguotv/MPVLib;
    if-eqz v1, :done
    invoke-virtual {p0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->smoothMotionEnabled()Z
    move-result v4
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->session:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;
    invoke-direct {p0, v0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->current(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v2
    if-eqz v2, :recover_off
    iget-object v2, v0, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->player:Lrocks/aston/hongguotv/MPVLib;
    if-ne v1, v2, :done
    goto :apply
    :recover_off
    if-nez v4, :done
    iget-object v2, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSmoothPlayer:Lrocks/aston/hongguotv/MPVLib;
    if-ne v1, v2, :done
    :apply
    const-wide/16 v5, 0x0
    if-eqz v4, :rate_ready
    iget-object v2, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->web:Landroid/webkit/WebView;
    if-eqz v2, :rate_ready
    invoke-virtual {v2}, Landroid/view/View;->getDisplay()Landroid/view/Display;
    move-result-object v2
    if-eqz v2, :rate_ready
    invoke-virtual {v2}, Landroid/view/Display;->getRefreshRate()F
    move-result v2
    float-to-double v5, v2
    :rate_ready
    invoke-static {v1, v4, v5, v6}, Lrocks/aston/hongguotv/MarsSmoothMotionController;->apply(Lrocks/aston/hongguotv/MPVLib;ZD)Ljava/lang/String;
    move-result-object v3
    iput-object v3, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSmoothStatus:Ljava/lang/String;
    iput-object v1, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSmoothPlayer:Lrocks/aston/hongguotv/MPVLib;
    iput-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSmoothSession:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;
    :done
    return-void
.end method
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("decoded", type=Path)
    args = parser.parse_args()
    if ET.parse(args.decoded / "AndroidManifest.xml").getroot().get("package") != "rocks.aston.hongguotv.mpv.mars":
        raise SystemExit("Only the isolated developer APK may be patched")
    path = args.decoded / "smali_classes3/rocks/aston/hongguotv/MpvPlayerBridge.smali"
    source = path.read_text()
    if "smoothMotionEnabled()Z" in source:
        raise SystemExit("Smoothing bridge already prepared; use a fresh decoded base")
    if ".implements Ljava/lang/Runnable;" in source or re.search(r"^\.method public run\(\)V", source, re.M):
        raise SystemExit("Unexpected existing Runnable contract")
    source = source.replace(".implements Lrocks/aston/hongguotv/NativePlayerAdapter;", ".implements Lrocks/aston/hongguotv/NativePlayerAdapter;\n.implements Ljava/lang/Runnable;", 1)
    at = source.find(".method ")
    fields = ".field private volatile marsSmoothStatus:Ljava/lang/String;\n.field private volatile marsSmoothSession:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;\n.field private volatile marsSmoothPlayer:Lrocks/aston/hongguotv/MPVLib;\n\n"
    source = source[:at] + fields + source[at:]
    pattern = r"(?ms)^\.method private rendered\(.*?^\.end method"
    match = re.search(pattern, source)
    if not match:
        raise SystemExit("Missing source-owned render lifecycle method")
    body = match.group()
    anchor = "    invoke-direct {p0}, " + BRIDGE + "->refreshInPlaceReplaceAvailability()V"
    if body.count(anchor) != 1:
        raise SystemExit("Render lifecycle anchor changed")
    body = body.replace(anchor, "    invoke-virtual {p0}, " + BRIDGE + "->run()V\n\n" + anchor)
    source = source[:match.start()] + body + source[match.end():]
    # Apply before both ordinary and in-place loadfile paths. Waiting only for
    # a first frame could trap a failed renderer in its prior smoothing mode.
    load_hooks = 0
    def before_load(method):
        nonlocal load_hooks
        block = method.group()
        if '"loadfile"' not in block:
            return block
        if " static " in block.splitlines()[0]:
            raise SystemExit("Unexpected static loadfile owner")
        command = re.compile(r"(?m)^    invoke-virtual \{[^\n]+\}, Lrocks/aston/hongguotv/MPVLib;->command\(\[Ljava/lang/String;\)V$")
        if len(command.findall(block)) != 1:
            raise SystemExit("Loadfile command ownership changed")
        load_hooks += 1
        return command.sub(lambda m: "    invoke-virtual {p0}, " + BRIDGE + "->run()V\n\n" + m.group(), block)
    source = re.sub(r"(?ms)^\.method .*?^\.end method", before_load, source)
    if load_hooks != 2:
        raise SystemExit("Expected both source-load lifecycle paths")
    path.write_text(source + "\n" + METHODS)
    print("Default-OFF smoothing bridge, current-owner guards and render lifecycle prepared")


if __name__ == "__main__":
    main()
