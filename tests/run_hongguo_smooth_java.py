#!/usr/bin/env python3
"""Java8/API23-safe controller, transport and release policy tests; no Android/JNI.

All class files, process temporary files and receipts stay on the verified
external volume. Does not download tools or change any system defaults.
"""
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VOLUME = Path('/Volumes/Mars-私人服务器')
OUTPUT = VOLUME / '内置盘写入统一管理/01-编译与构建/Android/Hongguo/2026-11-27/controller-tests'


def main():
    if not VOLUME.is_mount() or VOLUME.stat().st_dev == Path('/').stat().st_dev:
        raise SystemExit('External volume not mounted; refusing internal fallback')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if OUTPUT.stat().st_dev != VOLUME.stat().st_dev:
        raise SystemExit('Output is not on the mounted external device')
    java_home = Path('/opt/homebrew/opt/openjdk@21/bin')
    javac = str(java_home / 'javac') if (java_home / 'javac').exists() else shutil.which('javac')
    java = str(Path(javac).parent / 'java') if javac else None
    if not javac or not java:
        raise SystemExit('Existing JDK required; no installation is performed')
    # New directory prevents old successful bytecode masking a failed compile.
    with tempfile.TemporaryDirectory(prefix='run-', dir=OUTPUT) as work:
        work = Path(work)
        classes = work / 'classes'
        classes.mkdir()
        env = dict(os.environ, TMPDIR=str(work), TMP=str(work), TEMP=str(work))
        sources = sorted((ROOT / 'tests/hongguo/java').rglob('*.java'))
        names = ('MarsSmoothMotionController', 'MarsPlaybackTransport', 'MarsOfficialUpdatePolicy')
        sources.extend(ROOT / ('src/hongguo/java/rocks/aston/hongguotv/' + name + '.java')
                       for name in names)
        compilation = subprocess.run([javac, '--release', '8', '-Xlint:-options', '-d', str(classes)]
                                    + [str(p) for p in sources], env=env, check=False,
                                    text=True, capture_output=True)
        if compilation.returncode:
            failure = compilation.stdout + compilation.stderr
            (OUTPUT / 'latest-failed-test-result.txt').write_text(failure)
            raise SystemExit(failure)
        outputs = []
        for name in names:
            bytecode = classes / ('rocks/aston/hongguotv/' + name + '.class')
            if struct.unpack('>H', bytecode.read_bytes()[6:8])[0] != 52:
                raise AssertionError(name + ' must target Java8 bytecode')
            result = subprocess.run([java, '-Djava.io.tmpdir=' + str(work), '-cp', str(classes),
                                     'rocks.aston.hongguotv.' + name + 'Test'],
                                    env=env, check=False, text=True, capture_output=True)
            if result.returncode:
                failure = result.stdout + result.stderr
                (OUTPUT / 'latest-failed-test-result.txt').write_text(failure)
                raise SystemExit(failure)
            for line in result.stdout.splitlines():
                if line.startswith('JSON:'):
                    payload = json.loads(line[5:])
                    assert payload['state'] == 'off' and payload['configured'] is False
                    assert payload['video_sync'] == '"\\\n\t\x01\ud800'
                    assert payload['display_sync_active'] is None
                    assert payload['override_display_fps'] == 0.0
                else:
                    print(line)
            if result.stderr:
                raise AssertionError(result.stderr)
            outputs.append(result.stdout)
        receipt = ('Java --release 8; all production classes major 52; '
                   'JSON escaping parsed by Python\n' + ''.join(outputs))
        (OUTPUT / 'latest-test-result.txt').write_text(receipt)
        print('Receipt:', OUTPUT / 'latest-test-result.txt')


if __name__ == '__main__':
    main()
