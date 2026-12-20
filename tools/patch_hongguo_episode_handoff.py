#!/usr/bin/env python3
"""Keep the full-media prefetch alive through an automatic episode handoff."""
import re


CALL = "waitForPlaybackPrefetch(handoff, generation, request.signal)"
SIGNATURE = "function waitForPlaybackPrefetch(handoff, generation, signal)"
TIMEOUT = """      }, 1200);"""
PATCHED_SIGNATURE = "function waitForPlaybackPrefetch(handoff, generation, signal, automaticContinuation)"
PATCHED_CALL = "waitForPlaybackPrefetch(handoff, generation, request.signal, fastContinuation)"
PATCHED_TIMEOUT = """      }, automaticContinuation && handoff.prefetchMode === 'full' ? 6500 : 1200);"""


def patch(source):
    patched = (PATCHED_SIGNATURE in source, PATCHED_CALL in source, PATCHED_TIMEOUT in source)
    if all(patched):
        return source
    if any(patched):
        raise ValueError("Episode handoff patch is only partially applied")
    if source.count(SIGNATURE) != 1 or source.count(CALL) != 1:
        raise ValueError("Unexpected upstream episode handoff entry points")
    block = re.search(
        r"function waitForPlaybackPrefetch\(handoff, generation, signal\) \{.*?\n  \}",
        source,
        re.DOTALL,
    )
    if not block or block.group(0).count(TIMEOUT) != 1:
        raise ValueError("Unexpected upstream prefetch handoff timeout")
    next_block = block.group(0).replace(SIGNATURE, PATCHED_SIGNATURE, 1).replace(TIMEOUT, PATCHED_TIMEOUT, 1)
    source = source[:block.start()] + next_block + source[block.end():]
    return source.replace(CALL, PATCHED_CALL, 1)
