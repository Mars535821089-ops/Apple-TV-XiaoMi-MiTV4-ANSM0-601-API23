"""The optional pacing probe must not change normal playback or capture images."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import patch_hongguo_playback_transport as transport


class PacingDiagnosticsTest(unittest.TestCase):
    def test_read_once_only_after_matching_session_request(self):
        text = transport.pacing_metrics()
        query = text.index('->getPropertyString(')
        self.assertLess(text.index('->marsPacingRequest:'), query)
        self.assertLess(text.index('->diagnosticId:'), query)
        self.assertLess(text.index('->equals('), query)
        self.assertLess(text.index('iput-object v4, p0'), query)
        self.assertEqual(text.count('if-eqz v3, :mars_no_pacing_metrics'), 2)
        self.assertEqual(text.count('->getPropertyString('), len(transport.PACING_PROPERTIES))

    def test_probe_has_no_playback_mutation_image_capture_or_timer(self):
        text = transport.pacing_metrics() + transport.PACING_METHODS
        for operation in ('setProperty', 'setOption', 'command(', 'capture',
                          'requestMediaCodecSample', 'postDelayed', 'setSpeed', 'seekTo'):
            self.assertNotIn(operation, text)
        self.assertIn('requestPacingDiagnostics(Ljava/lang/String;)V', text)
        self.assertIn('pacingDiagnostics()Ljava/lang/String;', text)
