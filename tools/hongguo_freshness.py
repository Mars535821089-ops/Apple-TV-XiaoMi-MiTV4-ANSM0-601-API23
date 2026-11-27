"""Fail closed before expensive builds if the publisher's stable baseline changed."""
import json
import urllib.request

MANIFEST = 'https://raw.githubusercontent.com/aston314/hongguo-tv-releases/main/update-mpv.json'
FIELDS = ('variant', 'package_name', 'version_name', 'version_code', 'min_sdk', 'size', 'sha256')


def validate(candidate, current):
    if current.get('variant') != 'mpv' or current.get('package_name') != 'rocks.aston.hongguotv.mpv':
        raise ValueError('Publisher stable manifest is not the MPV edition')
    if any(candidate.get(k) != current.get(k) for k in FIELDS):
        raise ValueError('Publisher stable baseline changed; migrate and verify before building')
    return current


def require_current(candidate):
    try:
        request = urllib.request.Request(MANIFEST, headers={'User-Agent': 'Hongguo-source-maintenance'})
        with urllib.request.urlopen(request, timeout=20) as response:
            current = json.load(response)
        return validate(candidate, current)
    except Exception as error:
        raise SystemExit('Stable version freshness not confirmed: ' + str(error)) from error
