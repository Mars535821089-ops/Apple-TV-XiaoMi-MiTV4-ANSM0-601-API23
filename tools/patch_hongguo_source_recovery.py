"""Allow one pending automatic episode preparation retry on Android MPV."""

ENTRY = """  function recoverPlaybackPreparation(playback, error, generation) {
    if (typeof webosShell === 'undefined' || !webosShell || !playback || activePlayback !== playback ||"""
REPLACEMENT = """  function recoverPlaybackPreparation(playback, error, generation) {
    var androidPreparation = typeof androidShell !== 'undefined' && androidShell && playbackEngineName() === 'mpv' &&
      playback && playback.timing && playback.timing.automatic_next && error && error.code === 'VIDEO_MODEL_EMPTY';
    if (!(typeof webosShell !== 'undefined' && webosShell || androidPreparation) || !playback || activePlayback !== playback ||"""
CALL = "    if (playbackRecovery.next({ native: playbackEngineName() }) !== 'refresh') return false;"
NEW_CALL = "    if (playbackRecovery.next({ native: playbackEngineName(), sourcePreparation: !!androidPreparation }) !== 'refresh') return false;"
GUARD = "if (context.native === 'mpv' && context.resumeAfterLongPause !== true) return 'stop';"
NEW_GUARD = "if (context.native === 'mpv' && context.resumeAfterLongPause !== true && context.sourcePreparation !== true) return 'stop';"


def patch(app, policy):
    if REPLACEMENT in app and NEW_CALL in app and NEW_GUARD in policy:
        return app, policy
    if 'sourcePreparation' in app or 'sourcePreparation' in policy:
        raise ValueError('Source preparation recovery is partially applied')
    if app.count(ENTRY) != 1 or app.count(CALL) != 1 or policy.count(GUARD) != 1:
        raise ValueError('Unexpected source preparation recovery contract')
    return app.replace(ENTRY, REPLACEMENT).replace(CALL, NEW_CALL), policy.replace(GUARD, NEW_GUARD)
