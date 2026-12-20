"""Generation guards for the transient native-backend experiment."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import hongguo_codec_probe as probe

FIXTURE = '''.class public final Lrocks/aston/hongguotv/MpvPlayerBridge;
.super Ljava/lang/Object;
.method private marsApplyTransport()V
    .locals 6
    const-string v5, "ndk_codec=1"
    goto/16 :apply
    :apply
    return-void
.end method
.method public run()V
    .locals 8
    return-void
.end method
'''


class CodecProbeTest(unittest.TestCase):
    def test_source_contract_and_duplicate_rejection(self):
        patched = probe.patch(FIXTURE)
        self.assertIn('"ndk_codec=0"', patched)
        self.assertIn('"ndk_codec=1"', patched)
        for source in (patched, FIXTURE.replace('"ndk_codec=1"', '"changed"'),
                       FIXTURE.replace('public run()V', 'public changed()V')):
            with self.assertRaises(ValueError):
                probe.patch(source)

    def test_owner_and_native_guards_precede_same_source_handoff(self):
        text = probe.METHODS
        write = text.index('->put(')
        for guard in ('->current(', '->diagnosticId:', '->marsNativeDesired(',
                      '->player:', '->outputReady:', 'if-eq v0, v6, :no'):
            self.assertLess(text.index(guard), write)
        self.assertLess(text.index('->marsTransportPayload('), write)
        self.assertLess(write, text.index('->requestStop('))
        self.assertIn('->source:Ljava/lang/String;', text)
        for forbidden in ('SharedPreferences', '->setSpeed(', '->setVolume(',
                          '"framedrop"', '"video-sync"', 'capture', 'http'):
            self.assertNotIn(forbidden, text)
