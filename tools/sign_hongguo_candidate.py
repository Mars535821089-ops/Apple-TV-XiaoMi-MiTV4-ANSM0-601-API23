#!/usr/bin/env python3
"""Sign one candidate into a fresh external directory, then verify its provenance.

Uses only the lock-pinned Uber APK Signer's embedded debug identity. A successful
receipt means signed and payload-verified; it makes no installation claim.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VOLUME = Path('/Volumes/Mars-私人服务器')
BUILD_ROOT = VOLUME / '内置盘写入统一管理/01-编译与构建'
CERTIFICATE = '1e08a903aef9c3a721510b64ec764d01d3d094eb954161b62544ea8f187b5953'
SUCCESS_MARKER = 'Successfully processed 1 APKs and 0 errors'
SIGNER_RELEASE = 'https://github.com/patrickfav/uber-apk-signer/releases/latest'


def require_current_signer():
    """Every signing attempt must freshly confirm the pinned official stable tag."""
    try:
        request = urllib.request.Request(SIGNER_RELEASE, headers={'User-Agent': 'Hongguo-source-maintenance'})
        with urllib.request.urlopen(request, timeout=20) as response:
            match = re.fullmatch(r'https://github\.com/patrickfav/uber-apk-signer/releases/tag/(v[0-9]+\.[0-9]+\.[0-9]+)', response.geturl())
        if not match or match.group(1) != 'v1.3.0':
            raise ValueError('Official stable release is not the pinned v1.3.0 candidate')
        return {'tag': match.group(1), 'source': SIGNER_RELEASE,
                'checked_at': datetime.now(timezone.utc).isoformat()}
    except Exception as error:
        raise ValueError('Signer stable version freshness not confirmed: ' + str(error)) from error


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def validate_signer_output(returncode, text):
    """Zero exit status is insufficient: 1.3.0 also returns zero on usage errors."""
    if returncode != 0 or text.count(SUCCESS_MARKER) != 1:
        raise ValueError('Signer did not confirm exactly one successful APK')
    remainder = text.replace(SUCCESS_MARKER, '')
    if re.search(r'(?im)\busage\s*:|\bskip\w*\b|\bfailed\b|\bexception\b|\berrors?\b', remainder):
        raise ValueError('Signer reported usage, error or skipped work')
    sections = re.split(r'(?m)^\s*VERIFY\s*$', text)
    if len(sections) != 2:
        raise ValueError('Missing or ambiguous signer verification section')
    verified = sections[1].split(SUCCESS_MARKER, 1)[0]
    if not re.search(r'(?m)^\s*-\s*signature verified \[v1,\s*v2,\s*v3\]\s*$', verified):
        raise ValueError('APK verification must include v1, v2 and v3')
    certificates = re.findall(r'(?im)^\s*SHA256:\s*([0-9a-f:]+)\s*/\s*SHA256withRSA\s*$', verified)
    if len(certificates) != 1 or certificates[0].replace(':', '').lower() != CERTIFICATE:
        raise ValueError('Verified certificate does not match embedded debug identity')
    return {'certificate_sha256': certificates[0].replace(':', '').lower(),
            'verified_schemes': ['v1', 'v2', 'v3'], 'signer_success_marker': SUCCESS_MARKER}


def signature_entry(name):
    return bool(re.fullmatch(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC)|SIG-[^/]+)', name, re.I))


def payload_inventory(source):
    inventory = {}
    with zipfile.ZipFile(source) as archive:
        seen = set()
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            if entry.filename in seen:
                raise ValueError('Duplicate ZIP file: ' + entry.filename)
            seen.add(entry.filename)
            if signature_entry(entry.filename):
                continue
            digest = hashlib.sha256()
            with archive.open(entry) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(chunk)
            inventory[entry.filename] = {'sha256': digest.hexdigest(), 'size': entry.file_size}
    if 'AndroidManifest.xml' not in inventory or not any(re.fullmatch(r'classes\d*\.dex', name) for name in inventory):
        raise ValueError('APK is missing manifest or DEX payload')
    # compile_hongguo_smoothing.py puts the three owned playback/update
    # adapters in classes4.dex. Comparing bytes alone accepts matching omissions.
    if not inventory.get('classes4.dex', {}).get('size'):
        raise ValueError('Developer APK is missing the owned classes4.dex payload')
    return inventory


def verify_payload(unsigned, signed):
    before, after = payload_inventory(unsigned), payload_inventory(signed)
    if before.keys() != after.keys():
        raise ValueError('APK payload entry set changed: ' + ', '.join(sorted(before.keys() ^ after.keys())))
    for name, expected in before.items():
        if after[name] != expected:
            raise ValueError('APK payload changed: ' + name)
    return after


def select_apk(directory):
    candidates = [path for path in directory.iterdir() if path.suffix.lower() == '.apk']
    if len(candidates) != 1 or candidates[0].is_symlink() or not candidates[0].is_file():
        raise ValueError('Expected exactly one new regular APK in fresh signer output')
    return candidates[0]


def external_path(path):
    """Check actual mounted device before creating any process output."""
    if not VOLUME.is_mount() or VOLUME.stat().st_dev == Path('/').stat().st_dev:
        raise ValueError('Required external volume is not mounted on a different device')
    base = BUILD_ROOT.resolve(strict=True)
    if base.stat().st_dev != VOLUME.stat().st_dev or not base.is_relative_to(VOLUME.resolve(strict=True)):
        raise ValueError('External build root is not on the required mounted device')
    resolved = Path(path).expanduser().resolve()
    if not resolved.is_relative_to(base):
        raise ValueError('Process output must be under external build root: ' + str(base))
    ancestor = resolved
    while not ancestor.exists():
        ancestor = ancestor.parent
    if ancestor.stat().st_dev != VOLUME.stat().st_dev:
        raise ValueError('Output path resolves to another device')
    return resolved


def signer_command(java, signer, unsigned, output, temp):
    return [str(java), '-Djava.io.tmpdir=' + str(temp), '-jar', str(signer),
            '--apks', str(unsigned), '--out', str(output)]


def sign_candidate(unsigned, java, signer, output_parent, receipt):
    unsigned, java, signer = (Path(path).expanduser().resolve(strict=True) for path in (unsigned, java, signer))
    if not unsigned.is_file() or not signer.is_file() or not java.is_file() or not os.access(java, os.X_OK):
        raise ValueError('Unsigned APK, executable Java and signer JAR are required')
    lock = json.loads((ROOT / 'dependencies.lock.json').read_text())['signer']
    if lock['filename'] != 'uber-apk-signer-1.3.0.jar' or sha256_file(signer) != lock['sha256']:
        raise ValueError('Signer JAR does not match lock-pinned Uber APK Signer 1.3.0')
    # Do not turn an old cached manifest into a latest-version claim.
    from hongguo_freshness import require_current
    freshness = require_current(json.loads((ROOT / 'dependencies.hongguo.json').read_text())['official_mpv'])
    signer_freshness = require_current_signer()
    parent, receipt = external_path(output_parent), external_path(receipt)
    if receipt.exists() or receipt.is_symlink():
        raise ValueError('Receipt already exists; refusing to overwrite')
    payload_inventory(unsigned)  # Reject malformed input before invoking Java.
    input_hash, input_size = sha256_file(unsigned), unsigned.stat().st_size
    parent.mkdir(parents=True, exist_ok=True)
    external_path(parent)
    job = Path(tempfile.mkdtemp(prefix='hongguo-sign-', dir=parent))
    output, temp = job / 'signed', job / 'tmp'
    output.mkdir()
    temp.mkdir()
    command = signer_command(java, signer, unsigned, output, temp)
    environment = dict(os.environ, TMPDIR=str(temp), TMP=str(temp), TEMP=str(temp))
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors='replace', env=environment, cwd=job)
    (job / 'signer.log').write_text(result.stdout, encoding='utf-8')
    verified = validate_signer_output(result.returncode, result.stdout)
    external_path(output)
    signed = select_apk(output)
    payload = verify_payload(unsigned, signed)
    if sha256_file(unsigned) != input_hash or unsigned.stat().st_size != input_size:
        raise ValueError('Unsigned input changed during signing')
    report = {'status': 'signed_payload_verified', 'checked_at': datetime.now(timezone.utc).isoformat(),
              'input': {'path': str(unsigned), 'sha256': input_hash, 'bytes': input_size},
              'output': {'path': str(signed), 'sha256': sha256_file(signed), 'bytes': signed.stat().st_size},
              'signer': {'sha256': lock['sha256'], 'version': '1.3.0',
                         'official_stable_verified': signer_freshness, **verified},
              'verified_payload': payload, 'log': str(job / 'signer.log'),
              'publisher_baseline_verified': freshness, 'installed': False}
    receipt.parent.mkdir(parents=True, exist_ok=True)
    external_path(receipt)
    with receipt.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('unsigned', 'java', 'signer', 'output-parent', 'receipt'):
        parser.add_argument('--' + flag, type=Path, required=True)
    arguments = parser.parse_args()
    try:
        report = sign_candidate(arguments.unsigned, arguments.java, arguments.signer,
                                arguments.output_parent, arguments.receipt)
    except (ValueError, OSError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        parser.exit(1, 'Signing rejected: ' + str(error) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
