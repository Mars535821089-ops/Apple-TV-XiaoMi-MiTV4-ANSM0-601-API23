"""Offline signing regressions; APK fixtures stay in memory."""
import importlib.util
import io
from pathlib import Path
import unittest
import warnings
import zipfile
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('sign_hongguo_candidate', Path(__file__).resolve().parents[1] / 'tools/sign_hongguo_candidate.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

CERT = '1e08a903aef9c3a721510b64ec764d01d3d094eb954161b62544ea8f187b5953'
SUCCESS = '''VERIFY
        - signature verified [v1, v2, v3]
        SHA256: ''' + CERT + ''' / SHA256withRSA
Successfully processed 1 APKs and 0 errors
'''


class ReleaseResponse(io.BytesIO):
    def __init__(self, url):
        super().__init__(b'')
        self.url = url

    def geturl(self):
        return self.url


PAYLOAD = [('AndroidManifest.xml', b'manifest'), ('classes.dex', b'new dex'),
           ('classes2.dex', b'other dex'), ('assets/index.html', b'html'),
           ('classes4.dex', b'owned playback and updater dex'),
           ('lib/armeabi-v7a/libmpv.so', b'native')]


def apk(entries):
    stream = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', UserWarning)
        with zipfile.ZipFile(stream, 'w') as archive:
            for name, content in entries:
                archive.writestr(name, content)
    stream.seek(0)
    return stream


class SignCandidateTest(unittest.TestCase):
    def test_identically_incomplete_input_and_output_are_rejected(self):
        missing = [(name, content) for name, content in PAYLOAD if name != 'classes4.dex']
        with self.assertRaisesRegex(ValueError, 'classes4.dex'):
            gate.verify_payload(apk(missing), apk(missing))

    def test_current_official_signer_stable_is_verified_online(self):
        source = 'https://github.com/patrickfav/uber-apk-signer/releases/latest'
        with patch('urllib.request.urlopen', return_value=ReleaseResponse(source[:-6] + 'tag/v1.3.0')) as request:
            result = gate.require_current_signer()
        self.assertEqual(result['tag'], 'v1.3.0')
        self.assertEqual(result['source'], source)
        self.assertIn('checked_at', result)
        self.assertEqual(request.call_args.args[0].full_url, result['source'])
        self.assertEqual(request.call_args.kwargs['timeout'], 20)

    def test_new_or_invalid_official_signer_stable_blocks_signing(self):
        releases = ['v1.4.0', 'v1.3.0-rc1', 'latest', 'v1.2.9', 'v1.3.0?untrusted=1']
        for tag in releases:
            with self.subTest(tag=tag):
                source = 'https://github.com/patrickfav/uber-apk-signer/releases/latest'
                with patch('urllib.request.urlopen', return_value=ReleaseResponse(source[:-6] + 'tag/' + tag)):
                    with self.assertRaisesRegex(ValueError, 'freshness not confirmed'):
                        gate.require_current_signer()

    def test_unreachable_or_malformed_signer_release_has_no_cached_fallback(self):
        with patch('urllib.request.urlopen', side_effect=TimeoutError('offline')):
            with self.assertRaisesRegex(ValueError, 'freshness not confirmed'):
                gate.require_current_signer()
        with patch('urllib.request.urlopen', return_value=ReleaseResponse('https://github.com/patrickfav/uber-apk-signer/releases/tag/latest')):
            with self.assertRaisesRegex(ValueError, 'freshness not confirmed'):
                gate.require_current_signer()

    def test_status_zero_usage_is_rejected_even_with_stale_success_text(self):
        for text in ['usage: java -jar uber-apk-signer.jar\neither provide out path or overwrite argument, cannot process both',
                     SUCCESS + '\nskipped already signed APK', SUCCESS + '\nERROR: failed']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                gate.validate_signer_output(0, text)

    def test_certificate_and_all_verified_schemes_are_required(self):
        for text in [SUCCESS.replace(CERT, 'a' * 64), SUCCESS.replace('[v1, v2, v3]', '[v1, v2]'),
                     SUCCESS.replace('VERIFY', 'SIGN'), SUCCESS.replace('Successfully processed 1 APKs and 0 errors', '')]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                gate.validate_signer_output(0, text)
        with self.assertRaises(ValueError):
            gate.validate_signer_output(1, SUCCESS)

    def test_success_returns_verified_identity(self):
        result = gate.validate_signer_output(0, SUCCESS)
        self.assertEqual(result['certificate_sha256'], CERT)
        self.assertEqual(result['verified_schemes'], ['v1', 'v2', 'v3'])

    def test_stale_dex_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'classes.dex'):
            gate.verify_payload(apk(PAYLOAD), apk([(n, b'old dex' if n == 'classes.dex' else c) for n, c in PAYLOAD]))

    def test_missing_or_added_payload_is_rejected(self):
        for entries in [PAYLOAD[:-1], PAYLOAD + [('assets/unexpected', b'x')]]:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                gate.verify_payload(apk(PAYLOAD), apk(entries))

    def test_duplicate_files_rejected_on_both_sides(self):
        duplicate = PAYLOAD + [('classes.dex', b'old dex')]
        for before, after in [(duplicate, PAYLOAD), (PAYLOAD, duplicate)]:
            with self.subTest(before=before), self.assertRaisesRegex(ValueError, 'Duplicate'):
                gate.verify_payload(apk(before), apk(after))

    def test_success_checks_all_payload_and_ignores_only_signatures(self):
        signed = PAYLOAD + [('META-INF/MANIFEST.MF', b'digests'), ('META-INF/CERT.SF', b'sf'), ('META-INF/CERT.RSA', b'cert')]
        report = gate.verify_payload(apk(PAYLOAD), apk(signed))
        self.assertEqual(set(report), {n for n, _ in PAYLOAD})
        self.assertEqual(report['classes.dex']['size'], 7)
        with self.assertRaises(ValueError):
            gate.verify_payload(apk(PAYLOAD), apk(signed + [('META-INF/config.json', b'extra business data')]))

    def test_command_uses_fresh_output_without_overwrite_and_scopes_java_temp(self):
        command = gate.signer_command(Path('/jdk/java'), Path('/tools/signer.jar'),
                                      Path('/input/candidate.apk'), Path('/external/job/signed'),
                                      Path('/external/job/tmp'))
        self.assertEqual(command, ['/jdk/java', '-Djava.io.tmpdir=/external/job/tmp', '-jar',
                                   '/tools/signer.jar', '--apks', '/input/candidate.apk',
                                   '--out', '/external/job/signed'])

    def test_unmounted_external_volume_fails_before_creating_output(self):
        from unittest.mock import patch
        with patch.object(gate, 'VOLUME', Path('/nonexistent-hongguo-external-volume')):
            with self.assertRaisesRegex(ValueError, 'not mounted'):
                gate.external_path('/tmp/should-never-be-created-hongguo')

    def test_artifact_selection_refuses_zero_multiple_or_symlink(self):
        from unittest.mock import Mock
        a, b = Mock(), Mock()
        for item in (a, b):
            item.suffix = '.apk'
            item.is_file.return_value = True
            item.is_symlink.return_value = False
        directory = Mock()
        for files in [[], [a, b]]:
            directory.iterdir.return_value = files
            with self.assertRaises(ValueError):
                gate.select_apk(directory)
        a.is_symlink.return_value = True
        directory.iterdir.return_value = [a]
        with self.assertRaises(ValueError):
            gate.select_apk(directory)


if __name__ == '__main__':
    unittest.main()
