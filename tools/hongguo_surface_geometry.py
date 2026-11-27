"""Pure, fail-closed Smali source transform for the child SurfaceView geometry.

No filesystem, APK, device, MPV option, source, or playback changes occur here.
The caller owns assembly and device acceptance. The shared access$600 hook is
the original portrait-aspect accessor used by the guarded progress callback
and the existing event callback; neither caller's guards are rewritten.
"""
import re

BRIDGE = "Lrocks/aston/hongguotv/MpvPlayerBridge;"
SESSION = "Lrocks/aston/hongguotv/MpvPlayerBridge$Session;"
PLAYER = "Lrocks/aston/hongguotv/MPVLib;"
NAME = "marsApplyNativeGeometry"
ASPECT = f"{BRIDGE}->maybeApplyPortraitAspect({SESSION})V"
HOOK = f"    invoke-direct {{p0, p1}}, {BRIDGE}->{NAME}({SESSION})V"


def _live_guard():
    # v0 retains the queried player; v7/v8 retain the pre-query surface epoch.
    # Scratch v6, v9/v10 and v11 do not overlap desired geometry v3/v4/v5.
    return f"""
    invoke-direct {{p0, p1}}, {BRIDGE}->current({SESSION})Z
    move-result v6
    if-eqz v6, :mars_geometry_done
    iget-boolean v6, p0, {BRIDGE}->background:Z
    if-nez v6, :mars_geometry_done
    iget-boolean v6, p0, {BRIDGE}->destroyed:Z
    if-nez v6, :mars_geometry_done
    iget-object v6, p0, {BRIDGE}->stopFence:Lrocks/aston/hongguotv/MpvStopFence;
    invoke-virtual {{v6}}, Lrocks/aston/hongguotv/MpvStopFence;->isActive()Z
    move-result v6
    if-nez v6, :mars_geometry_done
    if-eqz v0, :mars_geometry_done
    iget-object v6, p0, {BRIDGE}->player:{PLAYER}
    if-ne v0, v6, :mars_geometry_done
    iget-object v6, p1, {SESSION}->player:{PLAYER}
    if-ne v0, v6, :mars_geometry_done
    iget-boolean v6, p0, {BRIDGE}->playerSurfaceAttached:Z
    if-eqz v6, :mars_geometry_done
    iget-wide v9, p0, {BRIDGE}->surfaceEpoch:J
    cmp-long v11, v7, v9
    if-nez v11, :mars_geometry_done
    iget-wide v9, p1, {SESSION}->surfaceEpoch:J
    cmp-long v11, v7, v9
    if-nez v11, :mars_geometry_done
"""


def _geometry_method():
    body = f"""
.method private {NAME}({SESSION})V
    .locals 12
    :mars_geometry_try_start
    iget-object v0, p0, {BRIDGE}->player:{PLAYER}
    iget-wide v7, p0, {BRIDGE}->surfaceEpoch:J
{_live_guard()}
    iget-object v1, p0, {BRIDGE}->surface:Landroid/view/SurfaceView;
    invoke-virtual {{v1}}, Landroid/view/SurfaceView;->getLayoutParams()Landroid/view/ViewGroup$LayoutParams;
    move-result-object v2
    instance-of v6, v2, Landroid/widget/FrameLayout$LayoutParams;
    if-eqz v6, :mars_geometry_done
    check-cast v2, Landroid/widget/FrameLayout$LayoutParams;

    # Read actual VO, not desired mode or cached output state.
    const-string v6, "current-vo"
    invoke-virtual {{v0, v6}}, {PLAYER}->getPropertyString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v6
    const-string v3, "mediacodec_embed"
    invoke-virtual {{v3, v6}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v3
    if-nez v3, :mars_geometry_native
    # Unknown VO must not masquerade as a GPU restoration.
    const-string v3, "gpu"
    invoke-virtual {{v3, v6}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v3
    if-eqz v3, :mars_geometry_done
    const/4 v3, -0x1
    const/4 v4, -0x1
    const/4 v5, -0x1
    goto :mars_geometry_compare

    :mars_geometry_native
    # Before loadfile, MPV can still expose the previous source's dimensions.
    iget-object v6, p1, {SESSION}->output:Lrocks/aston/hongguotv/MpvOutputState;
    iget-boolean v6, v6, Lrocks/aston/hongguotv/MpvOutputState;->loaded:Z
    if-eqz v6, :mars_geometry_done
    # Hooks execute AFTER the original portrait-aspect correction.
    const-string v6, "dwidth"
    invoke-virtual {{v0, v6}}, {PLAYER}->getPropertyInt(Ljava/lang/String;)Ljava/lang/Integer;
    move-result-object v6
    if-eqz v6, :mars_geometry_done
    invoke-virtual {{v6}}, Ljava/lang/Integer;->intValue()I
    move-result v5
    const-string v6, "dheight"
    invoke-virtual {{v0, v6}}, {PLAYER}->getPropertyInt(Ljava/lang/String;)Ljava/lang/Integer;
    move-result-object v6
    if-eqz v6, :mars_geometry_done
    invoke-virtual {{v6}}, Ljava/lang/Integer;->intValue()I
    move-result v6
    # Parent is the unchanged outer holder's current layout bounds.
    iget-object v3, p0, {BRIDGE}->holder:Landroid/widget/FrameLayout;
    invoke-virtual {{v3}}, Landroid/widget/FrameLayout;->getWidth()I
    move-result v4
    invoke-virtual {{v3}}, Landroid/widget/FrameLayout;->getHeight()I
    move-result v3
    invoke-static {{v4, v3, v5, v6}}, Lrocks/aston/hongguotv/MarsPlaybackTransport;->contain(IIII)[I
    move-result-object v6
    if-eqz v6, :mars_geometry_done
    const/4 v3, 0x0
    aget v3, v6, v3
    const/4 v4, 0x1
    aget v4, v6, v4
    const/16 v5, 0x11

    :mars_geometry_compare
"""
    for field, register in (("width", "v3"), ("height", "v4"), ("gravity", "v5")):
        owner = "Landroid/view/ViewGroup$LayoutParams;" if field != "gravity" else "Landroid/widget/FrameLayout$LayoutParams;"
        body += f"    iget v6, v2, {owner}->{field}:I\n    if-ne v6, {register}, :mars_geometry_write\n"
    for field in ("leftMargin", "topMargin", "rightMargin", "bottomMargin"):
        body += f"    iget v6, v2, Landroid/view/ViewGroup$MarginLayoutParams;->{field}:I\n    if-nez v6, :mars_geometry_write\n"
    # API23 supports relative margins. They can override left/right under RTL.
    for side in ("Start", "End"):
        body += f"    invoke-virtual {{v2}}, Landroid/view/ViewGroup$MarginLayoutParams;->getMargin{side}()I\n    move-result v6\n    if-nez v6, :mars_geometry_write\n"
    body += f"""
    goto :mars_geometry_done
    :mars_geometry_write
    # JNI reads may block. Revalidate the original player/session/epoch before
    # allocating a replacement or changing the child layout.
{_live_guard()}
    new-instance v2, Landroid/widget/FrameLayout$LayoutParams;
    invoke-direct {{v2, v3, v4, v5}}, Landroid/widget/FrameLayout$LayoutParams;-><init>(III)V
    const/4 v6, 0x0
    invoke-virtual {{v2, v6, v6, v6, v6}}, Landroid/view/ViewGroup$MarginLayoutParams;->setMargins(IIII)V
    invoke-virtual {{v2, v6}}, Landroid/view/ViewGroup$MarginLayoutParams;->setMarginStart(I)V
    invoke-virtual {{v2, v6}}, Landroid/view/ViewGroup$MarginLayoutParams;->setMarginEnd(I)V
    invoke-virtual {{v1, v2}}, Landroid/view/SurfaceView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V
    :mars_geometry_try_end
    goto :mars_geometry_done
    .catch Ljava/lang/RuntimeException; {{:mars_geometry_try_start .. :mars_geometry_try_end}} :mars_geometry_error
    .catch Ljava/lang/LinkageError; {{:mars_geometry_try_start .. :mars_geometry_try_end}} :mars_geometry_error
    :mars_geometry_error
    move-exception v6
    :mars_geometry_done
    return-void
.end method
"""
    return re.sub(r"(?m)^(\s*)goto (:\w+)$", r"\1goto/16 \2", body)


def patch_geometry(source: str) -> str:
    """Return patched bridge text; reject missing, ambiguous or applied anchors.

    Only the rendered method and original static aspect accessor are changed.
    The latter preserves the guarded periodic/event callbacks without changing
    their session register, readiness check, source identity or synthetic ABI.
    """
    if NAME in source:
        raise ValueError("native geometry patch already applied or ambiguous")
    if source.count(f".class public final {BRIDGE}") != 1:
        raise ValueError("expected one MpvPlayerBridge class")
    methods = list(re.finditer(r"^\.method [^\n]+\n.*?^\.end method", source, re.M | re.S))
    rendered = [m for m in methods if m.group().splitlines()[0] == f".method private rendered({SESSION})V"]
    accessors = [m for m in methods if re.fullmatch(
        rf"\.method static synthetic access\$\d+\({re.escape(BRIDGE + SESSION)}\)V",
        m.group().splitlines()[0]) and ASPECT in m.group()]
    if len(rendered) != 1 or len(accessors) != 1:
        raise ValueError("missing or ambiguous rendered/aspect accessor anchors")
    direct = f"    invoke-direct {{p0, p1}}, {ASPECT}"
    if source.count(ASPECT) != 2:
        raise ValueError("unexpected portrait-aspect call count")
    edits = []
    for method in rendered + accessors:
        text = method.group()
        if text.count(direct) != 1:
            raise ValueError("unexpected portrait-aspect argument registers")
        # Do not increase locals: existing p0/p1 already fit this invoke.
        edits.append((method.start(), method.end(), text.replace(direct, direct + "\n\n" + HOOK)))
    for start, end, replacement in sorted(edits, reverse=True):
        source = source[:start] + replacement + source[end:]
    return source.rstrip() + "\n\n" + _geometry_method().lstrip()
