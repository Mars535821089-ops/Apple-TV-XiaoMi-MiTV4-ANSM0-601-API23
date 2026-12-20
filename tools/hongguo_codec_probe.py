"""Developer-only, transient same-source MediaCodec backend experiment."""
import re

B = 'Lrocks/aston/hongguotv/MpvPlayerBridge;'
S = 'Lrocks/aston/hongguotv/MpvPlayerBridge$Session;'
METHODS = r'''
.method public requestNativeCodecProbe(Ljava/lang/String;Z)V
    .locals 2
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    if-eqz p1, :request_done
    const-string v0, "N:"
    if-eqz p2, :prefix_ready
    const-string v0, "J:"
    :prefix_ready
    invoke-virtual {v0, p1}, Ljava/lang/String;->concat(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v0
    iput-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsCodecProbeRequest:Ljava/lang/String;
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->handler:Landroid/os/Handler;
    invoke-virtual {v0, p0}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z
    :request_done
    return-void
.end method

.method private marsApplyCodecProbe()Z
    .locals 8
    iget-object v6, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsCodecProbeRequest:Ljava/lang/String;
    if-eqz v6, :no
    const/4 v0, 0x0
    iput-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsCodecProbeRequest:Ljava/lang/String;
    iget-object v7, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->session:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;
    invoke-direct {p0, v7}, Lrocks/aston/hongguotv/MpvPlayerBridge;->current(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v0
    if-eqz v0, :no
    const/4 v0, 0x2
    invoke-virtual {v6, v0}, Ljava/lang/String;->substring(I)Ljava/lang/String;
    move-result-object v0
    iget-object v1, v7, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->diagnosticId:Ljava/lang/String;
    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v0
    if-eqz v0, :no
    invoke-direct {p0, v7}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsNativeDesired(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v0
    if-eqz v0, :no
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->player:Lrocks/aston/hongguotv/MPVLib;
    if-eqz v0, :no
    iget-object v1, v7, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->player:Lrocks/aston/hongguotv/MPVLib;
    if-ne v0, v1, :no
    iget-boolean v0, v7, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->outputReady:Z
    if-eqz v0, :no
    const-string v0, "J:"
    invoke-virtual {v6, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    move-result v6
    iget-object v0, v7, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->data:Lorg/json/JSONObject;
    const-string v1, "mars_codec_java_probe"
    invoke-virtual {v0, v1}, Lorg/json/JSONObject;->optBoolean(Ljava/lang/String;)Z
    move-result v0
    if-eq v0, v6, :no
    invoke-direct {p0, v7}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsTransportPayload(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Lorg/json/JSONObject;
    move-result-object v3
    if-eqz v3, :no
    invoke-virtual {v3, v1, v6}, Lorg/json/JSONObject;->put(Ljava/lang/String;Z)Lorg/json/JSONObject;
    move-object v0, p0
    iget-object v1, v7, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->id:Ljava/lang/String;
    iget-object v2, v7, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->source:Ljava/lang/String;
    iget-boolean v4, v7, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->softwareFallback:Z
    iget-object v5, v7, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->fallbackReason:Ljava/lang/String;
    invoke-direct/range {v0 .. v5}, Lrocks/aston/hongguotv/MpvPlayerBridge;->requestStop(Ljava/lang/String;Ljava/lang/String;Lorg/json/JSONObject;ZLjava/lang/String;)V
    const/4 v0, 0x1
    return v0
    :no
    const/4 v0, 0x0
    return v0
.end method
'''


def patch(source):
    if 'marsCodecProbeRequest' in source:
        raise ValueError('Codec experiment already or partially applied')
    anchor = '    const-string v5, "ndk_codec=1"\n'
    if source.count(anchor) != 1:
        raise ValueError('Native backend option contract changed')
    selection = f'''    iget-object v2, v0, {S}->data:Lorg/json/JSONObject;
    const-string v5, "mars_codec_java_probe"
    invoke-virtual {{v2, v5}}, Lorg/json/JSONObject;->optBoolean(Ljava/lang/String;)Z
    move-result v2
    if-eqz v2, :mars_codec_ndk
    const-string v5, "ndk_codec=0"
    goto/16 :apply
    :mars_codec_ndk
'''
    source = source.replace(anchor, selection + anchor, 1)
    position = source.index('.method ')
    source = source[:position] + '.field private volatile marsCodecProbeRequest:Ljava/lang/String;\n\n' + source[position:]
    pattern = r'(?ms)^\.method public run\(\)V\n.*?^\.end method'
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise ValueError('Codec experiment requires the existing queued bridge runnable')
    block = matches[0].group()
    hook = f'''    invoke-direct {{p0}}, {B}->marsApplyCodecProbe()Z
    move-result v0
    if-eqz v0, :mars_codec_normal_run
    return-void
    :mars_codec_normal_run
'''
    block, count = re.subn(r'(?m)^(    \.locals [1-9][0-9]*\n)', lambda m: m.group(1) + hook, block, count=1)
    if count != 1:
        raise ValueError('Bridge runnable register contract changed')
    source = source[:matches[0].start()] + block + source[matches[0].end():]
    return source + METHODS
