"""Regression checks for the owned automatic episode handoff patch."""
import importlib.util
from pathlib import Path
import unittest


SPEC = importlib.util.spec_from_file_location(
    "episode_handoff", Path(__file__).resolve().parents[1] / "tools/patch_hongguo_episode_handoff.py"
)
patcher = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(patcher)


SOURCE = """  function waitForPlaybackPrefetch(handoff, generation, signal) {
    return new Promise(function (resolve) {
      var timer = setTimeout(function () {
        if (handoff.prefetchMode === 'full') handoff.cancel();
        resolve(null);
      }, 1200);
    });
  }
  return waitForPlaybackPrefetch(handoff, generation, request.signal);
"""


class EpisodeHandoffPatchTests(unittest.TestCase):
    def test_automatic_full_prefetch_gets_download_budget(self):
        output = patcher.patch(SOURCE)
        self.assertIn(patcher.PATCHED_SIGNATURE, output)
        self.assertIn(patcher.PATCHED_TIMEOUT, output)
        self.assertIn("automaticContinuation && handoff.prefetchMode === 'full'", output)

    def test_manual_or_range_handoff_keeps_existing_budget(self):
        output = patcher.patch(SOURCE)
        self.assertEqual(output.count("? 6500 : 1200"), 1)
        self.assertIn("automaticContinuation && handoff.prefetchMode === 'full' ? 6500 : 1200", output)

    def test_only_automatic_continuation_uses_longer_handoff(self):
        output = patcher.patch(SOURCE)
        self.assertIn(patcher.PATCHED_CALL, output)

    def test_patch_is_idempotent(self):
        output = patcher.patch(SOURCE)
        self.assertEqual(patcher.patch(output), output)

    def test_partial_or_changed_upstream_contract_fails_closed(self):
        with self.assertRaises(ValueError):
            patcher.patch(SOURCE.replace("}, 1200);", "}, 900);"))
        with self.assertRaises(ValueError):
            patcher.patch(SOURCE.replace(patcher.CALL, "waitForPlaybackPrefetch(handoff, generation, request.signal, fastContinuation)"))


if __name__ == "__main__":
    unittest.main()
