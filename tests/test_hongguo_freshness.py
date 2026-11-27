import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('hongguo_freshness', Path(__file__).resolve().parents[1] / 'tools/hongguo_freshness.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class FreshnessGateTest(unittest.TestCase):
    def setUp(self):
        self.base = dict(variant='mpv', package_name='rocks.aston.hongguotv.mpv', version_name='0.2.184',
                         version_code=134, min_sdk=23, size=123, sha256='a' * 64)

    def test_current_matches(self):
        self.assertEqual(gate.validate(self.base, dict(self.base)), self.base)

    def test_release_or_replaced_bytes_fail(self):
        for key, value in [('version_name', '0.2.185'), ('version_code', 135), ('sha256', 'b' * 64),
                           ('size', 124), ('min_sdk', 24), ('variant', 'standard')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                gate.validate(self.base, dict(self.base, **{key: value}))

    def test_unreachable_source_does_not_fall_back(self):
        with patch.object(gate.urllib.request, 'urlopen', side_effect=TimeoutError('offline')):
            with self.assertRaises(SystemExit):
                gate.require_current(self.base)
