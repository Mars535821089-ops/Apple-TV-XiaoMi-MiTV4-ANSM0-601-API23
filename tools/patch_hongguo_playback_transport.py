#!/usr/bin/env python3
"""Pair MediaCodec Surface output with guarded, same-source GPU recovery.

Applies only to the separate developer package after its smoothing bridge.
Does not change media selection, resolution, playback speed or audio options.
"""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from hongguo_surface_geometry import patch_geometry
from hongguo_codec_probe import patch as patch_codec_probe

BRIDGE = "Lrocks/aston/hongguotv/MpvPlayerBridge;"
SESSION = "Lrocks/aston/hongguotv/MpvPlayerBridge$Session;"
PLAYER = "Lrocks/aston/hongguotv/MPVLib;"

PACING_PROPERTIES = (
    ('mpv-version', 'pacing_mpv_version'),
    ('options/framedrop', 'pacing_framedrop'),
    ('options/video-sync', 'pacing_video_sync'),
    ('display-sync-active', 'pacing_display_sync'),
    ('estimated-vf-fps', 'pacing_estimated_vf_fps'),
    ('estimated-display-fps', 'pacing_estimated_display_fps'),
    ('video-speed-correction', 'pacing_video_speed_correction'),
    ('audio-speed-correction', 'pacing_audio_speed_correction'),
)

PACING_METHODS = r'''
.method public requestPacingDiagnostics(Ljava/lang/String;)V
    .locals 0
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    iput-object p1, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsPacingRequest:Ljava/lang/String;
    return-void
.end method

.method public pacingDiagnostics()Ljava/lang/String;
    .locals 1
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsPacingDiagnostic:Ljava/lang/String;
    return-object v0
.end method
'''


def pacing_metrics():
    # Consume one request on the existing UI-thread diagnostics update. No new
    # timer, property writes, graphics readback or per-frame work is introduced.
    text = f'''
    iget-object v3, p0, {BRIDGE}->marsPacingRequest:Ljava/lang/String;
    if-eqz v3, :mars_no_pacing_metrics
    const/4 v4, 0x0
    iput-object v4, p0, {BRIDGE}->marsPacingRequest:Ljava/lang/String;
    iget-object v4, p1, {SESSION}->diagnosticId:Ljava/lang/String;
    invoke-virtual {{v4, v3}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v3
    if-eqz v3, :mars_no_pacing_metrics
'''
    for prop, key in PACING_PROPERTIES:
        text += f'''    const-string v3, "{prop}"
    invoke-virtual {{v2, v3}}, {PLAYER}->getPropertyString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v3
    const-string v4, "{key}"
    invoke-virtual {{v1, v4, v3}}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;
'''
    return text + f'''    invoke-virtual {{v1}}, Lorg/json/JSONObject;->toString()Ljava/lang/String;
    move-result-object v3
    iput-object v3, p0, {BRIDGE}->marsPacingDiagnostic:Ljava/lang/String;
    :mars_no_pacing_metrics
'''

METHODS = r'''
.method private marsNativeDesired(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    .locals 7
    :try_start
    if-eqz p1, :no
    sget-object v0, Landroid/os/Build;->MODEL:Ljava/lang/String;
    iget-object v1, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->mode:Lrocks/aston/hongguotv/MpvDecodeMode;
    if-eqz v1, :no
    iget-object v1, v1, Lrocks/aston/hongguotv/MpvDecodeMode;->id:Ljava/lang/String;
    iget-boolean v2, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->softwareFallback:Z
    invoke-virtual {p0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->smoothMotionEnabled()Z
    move-result v3
    iget-object v5, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->data:Lorg/json/JSONObject;
    if-eqz v5, :no
    const-string v6, "mars_transport_fallback"
    const/4 v4, 0x0
    invoke-virtual {v5, v6, v4}, Lorg/json/JSONObject;->optBoolean(Ljava/lang/String;Z)Z
    move-result v4
    invoke-static {v0, v1, v2, v3, v4}, Lrocks/aston/hongguotv/MarsPlaybackTransport;->nativeDesired(Ljava/lang/String;Ljava/lang/String;ZZZ)Z
    move-result v0
    return v0
    :try_end
    .catch Ljava/lang/RuntimeException; {:try_start .. :try_end} :no
    :no
    const/4 v0, 0x0
    return v0
.end method

.method private static marsSetOption(Lrocks/aston/hongguotv/MPVLib;Ljava/lang/String;Ljava/lang/String;)V
    .locals 2
    new-instance v0, Ljava/lang/StringBuilder;
    invoke-direct {v0}, Ljava/lang/StringBuilder;-><init>()V
    const-string v1, "options/"
    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v0
    invoke-virtual {p0, v0}, Lrocks/aston/hongguotv/MPVLib;->getPropertyString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v0
    invoke-virtual {p2, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v0
    if-nez v0, :done
    invoke-virtual {p0, p1, p2}, Lrocks/aston/hongguotv/MPVLib;->setPropertyString(Ljava/lang/String;Ljava/lang/String;)V
    :done
    return-void
.end method

.method private marsApplyTransport()V
    .locals 6
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->session:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;
    invoke-direct {p0, v0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->current(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v1
    if-eqz v1, :done
    iget-object v1, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->player:Lrocks/aston/hongguotv/MPVLib;
    if-eqz v1, :done
    iget-object v2, v0, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->player:Lrocks/aston/hongguotv/MPVLib;
    if-ne v1, v2, :done
    invoke-direct {p0, v0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsNativeDesired(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v2
    if-eqz v2, :gpu
    const-string v3, "mediacodec_embed"
    const-string v4, "mediacodec"
    const-string v5, "ndk_codec=1"
    goto/16 :apply
    :gpu
    const-string v3, "gpu"
    invoke-static {v0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->activeHwdec(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Ljava/lang/String;
    move-result-object v4
    const-string v5, ""
    :apply
    const-string v2, "vd-lavc-o"
    invoke-static {v1, v2, v5}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSetOption(Lrocks/aston/hongguotv/MPVLib;Ljava/lang/String;Ljava/lang/String;)V
    const-string v2, "hwdec"
    invoke-static {v1, v2, v4}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSetOption(Lrocks/aston/hongguotv/MPVLib;Ljava/lang/String;Ljava/lang/String;)V
    const-string v2, "vo"
    invoke-static {v1, v2, v3}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSetOption(Lrocks/aston/hongguotv/MPVLib;Ljava/lang/String;Ljava/lang/String;)V
    invoke-direct {p0, v0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsApplyNativeGeometry(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)V
    :done
    return-void
.end method

.method private marsObservedPosition(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Ljava/lang/Double;
    .locals 3
    :try_start
    iget-object v0, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->player:Lrocks/aston/hongguotv/MPVLib;
    if-eqz v0, :no
    const-string v1, "seeking"
    invoke-virtual {v0, v1}, Lrocks/aston/hongguotv/MPVLib;->getPropertyBoolean(Ljava/lang/String;)Ljava/lang/Boolean;
    move-result-object v1
    if-eqz v1, :no
    invoke-virtual {v1}, Ljava/lang/Boolean;->booleanValue()Z
    move-result v1
    if-nez v1, :no
    const-string v1, "time-pos"
    invoke-virtual {v0, v1}, Lrocks/aston/hongguotv/MPVLib;->getPropertyDouble(Ljava/lang/String;)Ljava/lang/Double;
    move-result-object v2
    const-string v1, "seeking"
    invoke-virtual {v0, v1}, Lrocks/aston/hongguotv/MPVLib;->getPropertyBoolean(Ljava/lang/String;)Ljava/lang/Boolean;
    move-result-object v1
    if-eqz v1, :no
    invoke-virtual {v1}, Ljava/lang/Boolean;->booleanValue()Z
    move-result v1
    if-nez v1, :no
    return-object v2
    :try_end
    .catch Ljava/lang/RuntimeException; {:try_start .. :try_end} :no
    :no
    const/4 v0, 0x0
    return-object v0
.end method

.method private marsNotifySmoothStatus()V
    .locals 3
    :try_start
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->web:Landroid/webkit/WebView;
    if-eqz v0, :done
    sget-object v1, Landroid/os/Build;->MODEL:Ljava/lang/String;
    const-string v2, "MiTV4-ANSM0"
    invoke-virtual {v2, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-eqz v1, :normal_notice
    const-string v1, "window.__marsSmoothMotionInstallation&&window.__marsSmoothMotionInstallation.update&&window.__marsSmoothMotionInstallation.update();(function(){var w=document.getElementById('mars-smooth-motion-warning');if(w&&w.offsetParent)w.textContent='本机实测开启后会明显卡顿，未通过性能验收，建议关闭。这是帧混合实验，不是AI运动补帧。';})()"
    goto/16 :send_notice
    :normal_notice
    const-string v1, "window.__marsSmoothMotionInstallation&&window.__marsSmoothMotionInstallation.update&&window.__marsSmoothMotionInstallation.update()"
    :send_notice
    const/4 v2, 0x0
    invoke-virtual {v0, v1, v2}, Landroid/webkit/WebView;->evaluateJavascript(Ljava/lang/String;Landroid/webkit/ValueCallback;)V
    :try_end
    .catch Ljava/lang/RuntimeException; {:try_start .. :try_end} :done
    :done
    return-void
.end method

.method private marsTransportPayload(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Lorg/json/JSONObject;
    .locals 8
    :try_start
    new-instance v0, Lorg/json/JSONObject;
    iget-object v1, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->data:Lorg/json/JSONObject;
    invoke-virtual {v1}, Lorg/json/JSONObject;->toString()Ljava/lang/String;
    move-result-object v1
    invoke-direct {v0, v1}, Lorg/json/JSONObject;-><init>(Ljava/lang/String;)V
    invoke-direct {p0, p1}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsObservedPosition(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Ljava/lang/Double;
    move-result-object v2
    iget-wide v3, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->position:J
    iget-boolean v5, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->outputReady:Z
    if-eqz v5, :position_ready
    iget-boolean v5, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->pendingSeek:Z
    xor-int/lit8 v5, v5, 0x1
    :position_ready
    invoke-static {v2, v3, v4, v5}, Lrocks/aston/hongguotv/MarsPlaybackTransport;->resumePosition(Ljava/lang/Double;JZ)D
    move-result-wide v6
    const-string v1, "start_position"
    invoke-virtual {v0, v1, v6, v7}, Lorg/json/JSONObject;->put(Ljava/lang/String;D)Lorg/json/JSONObject;
    iget-boolean v2, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->wantsPlay:Z
    xor-int/lit8 v2, v2, 0x1
    const-string v1, "paused"
    invoke-virtual {v0, v1, v2}, Lorg/json/JSONObject;->put(Ljava/lang/String;Z)Lorg/json/JSONObject;
    iget-wide v6, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->speed:D
    const-string v1, "speed"
    invoke-virtual {v0, v1, v6, v7}, Lorg/json/JSONObject;->put(Ljava/lang/String;D)Lorg/json/JSONObject;
    return-object v0
    :try_end
    .catch Ljava/lang/Exception; {:try_start .. :try_end} :no
    :no
    const/4 v0, 0x0
    return-object v0
.end method

.method private marsMaybeHandoff()Z
    .locals 12
    :try_start
    iget-object v8, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->session:Lrocks/aston/hongguotv/MpvPlayerBridge$Session;
    invoke-direct {p0, v8}, Lrocks/aston/hongguotv/MpvPlayerBridge;->current(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v0
    if-eqz v0, :no
    iget-object v9, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->player:Lrocks/aston/hongguotv/MPVLib;
    if-eqz v9, :no
    iget-object v1, v8, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->player:Lrocks/aston/hongguotv/MPVLib;
    if-ne v9, v1, :no
    iget-object v5, v8, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->output:Lrocks/aston/hongguotv/MpvOutputState;
    iget-boolean v1, v5, Lrocks/aston/hongguotv/MpvOutputState;->openRequested:Z
    iget-boolean v2, v5, Lrocks/aston/hongguotv/MpvOutputState;->loaded:Z
    const-string v3, "current-vo"
    invoke-virtual {v9, v3}, Lrocks/aston/hongguotv/MPVLib;->getPropertyString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v3
    invoke-direct {p0, v8}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsNativeDesired(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v4
    invoke-static {v0, v1, v2, v3, v4}, Lrocks/aston/hongguotv/MarsPlaybackTransport;->shouldHandoff(ZZZLjava/lang/String;Z)Z
    move-result v0
    if-eqz v0, :no
    invoke-direct {p0, v8}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsTransportPayload(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Lorg/json/JSONObject;
    move-result-object v3
    if-eqz v3, :no
    :try_end
    .catch Ljava/lang/RuntimeException; {:try_start .. :try_end} :no
    const-string v6, "{\"state\":\"pending\",\"configured\":false}"
    iput-object v6, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsSmoothStatus:Ljava/lang/String;
    invoke-direct {p0}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsNotifySmoothStatus()V
    move-object v0, p0
    iget-object v1, v8, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->id:Ljava/lang/String;
    iget-object v2, v8, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->source:Ljava/lang/String;
    iget-boolean v4, v8, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->softwareFallback:Z
    iget-object v5, v8, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->fallbackReason:Ljava/lang/String;
    invoke-direct/range {v0 .. v5}, Lrocks/aston/hongguotv/MpvPlayerBridge;->requestStop(Ljava/lang/String;Ljava/lang/String;Lorg/json/JSONObject;ZLjava/lang/String;)V
    const/4 v0, 0x1
    return v0
    :no
    const/4 v0, 0x0
    return v0
.end method

.method private marsRecoverGpuTransport(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;Ljava/lang/String;)Z
    .locals 12
    :try_start
    invoke-direct {p0, p1}, Lrocks/aston/hongguotv/MpvPlayerBridge;->current(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v0
    if-eqz v0, :no
    invoke-direct {p0, p1}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsNativeDesired(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Z
    move-result v1
    if-nez v1, :requested
    iget-object v5, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->player:Lrocks/aston/hongguotv/MPVLib;
    if-eqz v5, :requested
    const-string v6, "current-vo"
    invoke-virtual {v5, v6}, Lrocks/aston/hongguotv/MPVLib;->getPropertyString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v5
    const-string v6, "mediacodec_embed"
    invoke-virtual {v6, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    :requested
    iget-object v5, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->data:Lorg/json/JSONObject;
    const-string v6, "mars_transport_fallback"
    const/4 v2, 0x0
    invoke-virtual {v5, v6, v2}, Lorg/json/JSONObject;->optBoolean(Ljava/lang/String;Z)Z
    move-result v2
    invoke-static {v0, v1, v2, p2}, Lrocks/aston/hongguotv/MarsPlaybackTransport;->retryGpu(ZZZLjava/lang/String;)Z
    move-result v0
    if-eqz v0, :no
    invoke-direct {p0, p1}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsTransportPayload(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;)Lorg/json/JSONObject;
    move-result-object v3
    if-eqz v3, :no
    const/4 v7, 0x1
    invoke-virtual {v3, v6, v7}, Lorg/json/JSONObject;->put(Ljava/lang/String;Z)Lorg/json/JSONObject;
    const-string v6, "mars_transport_reason"
    invoke-virtual {v3, v6, p2}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;
    :try_end
    .catch Ljava/lang/Exception; {:try_start .. :try_end} :no
    move-object v0, p0
    iget-object v1, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->id:Ljava/lang/String;
    iget-object v2, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->source:Ljava/lang/String;
    iget-boolean v4, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->softwareFallback:Z
    iget-object v5, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->fallbackReason:Ljava/lang/String;
    invoke-direct/range {v0 .. v5}, Lrocks/aston/hongguotv/MpvPlayerBridge;->requestStop(Ljava/lang/String;Ljava/lang/String;Lorg/json/JSONObject;ZLjava/lang/String;)V
    const/4 v0, 0x1
    return v0
    :no
    const/4 v0, 0x0
    return v0
.end method

.method static marsTryGpuRecovery(Lrocks/aston/hongguotv/MpvPlayerBridge;Lrocks/aston/hongguotv/MpvPlayerBridge$Session;Ljava/lang/String;)Z
    .locals 1
    invoke-direct {p0, p1, p2}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsRecoverGpuTransport(Lrocks/aston/hongguotv/MpvPlayerBridge$Session;Ljava/lang/String;)Z
    move-result v0
    return v0
.end method
'''

TIMING = r'''
    iget-object v2, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->player:Lrocks/aston/hongguotv/MPVLib;
    if-eqz v2, :mars_no_native_metrics
    const-string v3, "speed"
    invoke-virtual {v2, v3}, Lrocks/aston/hongguotv/MPVLib;->getPropertyDouble(Ljava/lang/String;)Ljava/lang/Double;
    move-result-object v3
    const-string v4, "actual_speed"
    invoke-virtual {v1, v4, v3}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;
    const-string v3, "options/vd-lavc-o"
    invoke-virtual {v2, v3}, Lrocks/aston/hongguotv/MPVLib;->getPropertyString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v3
    const-string v4, "actual_decoder_options"
    invoke-virtual {v1, v4, v3}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;
    const-string v3, "options/hwdec"
    invoke-virtual {v2, v3}, Lrocks/aston/hongguotv/MPVLib;->getPropertyString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v3
    if-eqz v3, :mars_no_native_metrics
    const-string v4, "hwdec_active_request"
    invoke-virtual {v1, v4, v3}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;
    :mars_no_native_metrics
    iget-object v2, p1, Lrocks/aston/hongguotv/MpvPlayerBridge$Session;->data:Lorg/json/JSONObject;
    if-eqz v2, :mars_no_transport_metrics
    const-string v3, "mars_transport_fallback"
    const/4 v4, 0x0
    invoke-virtual {v2, v3, v4}, Lorg/json/JSONObject;->optBoolean(Ljava/lang/String;Z)Z
    move-result v4
    const-string v3, "transport_gpu_fallback"
    invoke-virtual {v1, v3, v4}, Lorg/json/JSONObject;->put(Ljava/lang/String;Z)Lorg/json/JSONObject;
    const-string v3, "mars_transport_reason"
    const-string v4, ""
    invoke-virtual {v2, v3, v4}, Lorg/json/JSONObject;->optString(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;
    move-result-object v4
    const-string v3, "transport_fallback_reason"
    invoke-virtual {v1, v3, v4}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;
    :mars_no_transport_metrics
    invoke-static {}, Landroid/os/SystemClock;->elapsedRealtime()J
    move-result-wide v2
    iget-wide v4, p0, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsDiagnosticStartMs:J
    sub-long v4, v2, v4
    const-string v6, "diagnostic_read_duration_ms"
    invoke-virtual {v1, v6, v4, v5}, Lorg/json/JSONObject;->put(Ljava/lang/String;J)Lorg/json/JSONObject;
    const-string v6, "diagnostic_uptime_ms"
    invoke-virtual {v1, v6, v2, v3}, Lorg/json/JSONObject;->put(Ljava/lang/String;J)Lorg/json/JSONObject;
'''


def method_replace(source, signature, transform):
    pattern = r"(?ms)^\.method " + re.escape(signature) + r"\n.*?^\.end method"
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise ValueError("Publisher method anchor changed: " + signature)
    m = matches[0]
    return source[:m.start()] + transform(m.group()) + source[m.end():]


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Publisher source anchor changed")
    return source.replace(old, new, 1)


def patch_bridge(source):
    if "marsNativeDesired" in source or "diagnosticNativeSurface" in source:
        raise ValueError("Use the clean developer baseline, not a diagnostic prototype")
    if "smoothMotionEnabled()Z" not in source:
        raise ValueError("Default-OFF smoothing bridge required")
    fields = (".field private marsDiagnosticStartMs:J\n"
              ".field private volatile marsPacingRequest:Ljava/lang/String;\n"
              ".field private volatile marsPacingDiagnostic:Ljava/lang/String;\n\n")
    source = source[:source.index(".method ")] + fields + source[source.index(".method "):]
    count = [0]

    def load_hook(m):
        block = m.group()
        if '"loadfile"' not in block:
            return block
        anchor = r"(?m)^    invoke-virtual \{[^\n]+\}, Lrocks/aston/hongguotv/MPVLib;->command\(\[Ljava/lang/String;\)V$"
        if len(re.findall(anchor, block)) != 1:
            raise ValueError("Loadfile ownership changed")
        count[0] += 1
        return re.sub(anchor, lambda x: "    invoke-direct {p0}, " + BRIDGE + "->marsApplyTransport()V\n\n" + x.group(), block)

    source = re.sub(r"(?ms)^\.method .*?^\.end method", load_hook, source)
    if count[0] != 2:
        raise ValueError("Expected both source-load paths")

    def run_hook(m):
        anchor = "    :apply\n    const-wide/16 v5, 0x0"
        m = once(m, anchor, "    :apply\n    invoke-direct {p0}, " + BRIDGE + "->marsMaybeHandoff()Z\n    move-result v2\n    if-nez v2, :done\n    const-wide/16 v5, 0x0")
        anchor = "    iput-object v0, p0, " + BRIDGE + "->marsSmoothSession:" + SESSION
        return once(m, anchor, anchor + "\n    invoke-direct {p0}, " + BRIDGE + "->marsNotifySmoothStatus()V")

    source = method_replace(source, "public run()V", run_hook)

    def fail_hook(m):
        anchor = "    :cond_0\n    iget-object v0, p1, " + SESSION + "->mode:Lrocks/aston/hongguotv/MpvDecodeMode;"
        return once(m, anchor, "    :cond_0\n    invoke-direct {p0, p1, p2}, " + BRIDGE + "->marsRecoverGpuTransport(" + SESSION + "Ljava/lang/String;)Z\n    move-result v0\n    if-eqz v0, :mars_original_fail\n    return-void\n    :mars_original_fail\n    iget-object v0, p1, " + SESSION + "->mode:Lrocks/aston/hongguotv/MpvDecodeMode;")

    source = method_replace(source, "private fail(" + SESSION + "Ljava/lang/String;I)V", fail_hook)

    def progress_hook(m):
        # A seek handler already saved the requested position. Never replace
        # it by the old native clock while seeking/restarting is in progress.
        anchor = '    const-string v1, "time-pos"\n\n    invoke-virtual {v0, v1}, ' + PLAYER + '->getPropertyDouble(Ljava/lang/String;)Ljava/lang/Double;'
        return once(m, anchor, "    invoke-direct {p0, p1}, " + BRIDGE + "->marsObservedPosition(" + SESSION + ")Ljava/lang/Double;")

    source = method_replace(source, "private reportProgress(" + SESSION + ")V", progress_hook)

    def timing_hook(m):
        m = once(m, "    .locals 12", "    .locals 12\n    invoke-static {}, Landroid/os/SystemClock;->elapsedRealtime()J\n    move-result-wide v10\n    iput-wide v10, p0, " + BRIDGE + "->marsDiagnosticStartMs:J")
        # p1 is still a Session here. The original error branch later reuses it as an int.
        anchor = "    :cond_14\n    iget-object p2, p1, " + SESSION + "->errorKind:Ljava/lang/String;"
        timing = once(TIMING, '    :mars_no_native_metrics\n', pacing_metrics() + '    :mars_no_native_metrics\n')
        return once(m, anchor, "    :cond_14\n" + timing + "    iget-object p2, p1, " + SESSION + "->errorKind:Ljava/lang/String;")

    source = method_replace(source, "private updateDiagnostic(" + SESSION + "Lorg/json/JSONObject;)V", timing_hook)
    return patch_codec_probe(patch_geometry(source) + "\n" + METHODS + PACING_METHODS)


def patch_output_state(source):
    anchor = '''    const-string p1, "gpu"

    iget-object v0, p0, Lrocks/aston/hongguotv/MpvOutputState;->vo:Ljava/lang/String;

    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_0

    iget p1, p0, Lrocks/aston/hongguotv/MpvOutputState;->width:I'''
    replacement = '''    const-string p1, "gpu"
    iget-object v0, p0, Lrocks/aston/hongguotv/MpvOutputState;->vo:Ljava/lang/String;
    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result p1
    if-nez p1, :mars_supported_output
    const-string p1, "mediacodec_embed"
    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result p1
    if-eqz p1, :cond_0
    :mars_supported_output
    iget p1, p0, Lrocks/aston/hongguotv/MpvOutputState;->width:I'''
    return once(source, anchor, replacement)


def patch_end_file(source):
    pattern = r"(?ms)^\.method synthetic lambda\$endFile[^\n]+\n.*?^\.end method"
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise ValueError("Publisher end-file ownership changed")
    match = matches[0]
    block = match.group()
    anchor = "    invoke-static {p1, v0, p2}, " + BRIDGE + "->access$1200(" + BRIDGE + SESSION + "Lorg/json/JSONObject;)V"
    hook = r'''
    const/4 p1, 0x4
    if-eq p5, p1, :mars_end_failure
    if-gez p6, :mars_end_continue
    :mars_end_failure
    iget-object p1, p0, Lrocks/aston/hongguotv/MpvPlayerBridge$1;->this$0:Lrocks/aston/hongguotv/MpvPlayerBridge;
    const-string p2, "media"
    invoke-static {p1, v0, p2}, Lrocks/aston/hongguotv/MpvPlayerBridge;->marsTryGpuRecovery(Lrocks/aston/hongguotv/MpvPlayerBridge;Lrocks/aston/hongguotv/MpvPlayerBridge$Session;Ljava/lang/String;)Z
    move-result p1
    if-eqz p1, :mars_end_continue
    return-void
    :mars_end_continue
'''
    # Placement is after all original playlist/generation/player acceptance guards.
    block = once(block, anchor, anchor + "\n" + hook)
    block = re.sub(r"(?m)^(\s*)goto (:\w+)$", r"\1goto/16 \2", block)
    return source[:match.start()] + block + source[match.end():]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("decoded", type=Path)
    args = parser.parse_args()
    volume = Path("/Volumes/Mars-私人服务器")
    decoded = args.decoded.resolve()
    if not volume.is_mount() or volume.stat().st_dev == Path("/").stat().st_dev or not decoded.is_relative_to(volume.resolve()):
        raise SystemExit("Verified mounted external build directory required")
    if ET.parse(decoded / "AndroidManifest.xml").getroot().get("package") != "rocks.aston.hongguotv.mpv.mars":
        raise SystemExit("Only the isolated developer package may be patched")
    root = decoded / "smali_classes3/rocks/aston/hongguotv"
    transforms = {
        "MpvPlayerBridge.smali": patch_bridge,
        "MpvOutputState.smali": patch_output_state,
        "MpvPlayerBridge$1.smali": patch_end_file,
    }
    prepared = {name: function((root / name).read_text()) for name, function in transforms.items()}
    for name, content in prepared.items():
        (root / name).write_text(content)
    print("Paired transport, same-source recovery, smoothing handoff and child contain geometry prepared")


if __name__ == "__main__":
    main()
