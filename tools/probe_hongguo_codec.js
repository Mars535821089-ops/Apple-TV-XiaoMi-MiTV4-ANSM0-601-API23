// One immutable, complete local file; NDK -> JNI -> NDK, full UI and 2x.
(function () {
  var bridge = window.HongguoNativePlayer, video = document.getElementById('hero-video');
  if (!bridge.requestNativeCodecProbe) throw Error('Codec probe API unavailable');
  if (window.marsCodecProbe && /waiting|running|restoring/.test(window.marsCodecProbe.state)) return {already_running: true};
  var originalFetch = window.fetch, readyOwner = '', source = '', originalPosition;
  var reference, poll, deadline, ending = false, finishPromise;
  var result = {state: 'waiting', samples: []};
  window.marsCodecProbe = result;
  function snapshot() {
    var n = window.HongguoNativePlaybackAdapter.nativeDiagnostics();
    return {at: performance.now(), id: n.diagnostic_id, state: n.state, paused: n.actual_pause,
      source: video.src, position: video.currentTime, duration: video.duration,
      speed: n.actual_speed, width: n.width, height: n.height, fps: n.source_fps,
      codec: n.video_decoder, output: n.video_output, hw: n.hwdec_current,
      decoder_known: n.mediacodec_decoder_known, decoder_name: n.mediacodec_decoder_name,
      options: n.actual_decoder_options, drops: n.frame_drop_count,
      decoder_drops: n.decoder_frame_drop_count, avsync: n.avsync,
      surface_width: n.surface_width, surface_height: n.surface_height,
      surface_visible: n.surface_visible, surface_attached: n.surface_attached,
      audio: n.audio_output, audio_rate: n.audio_rate, mute: n.actual_mute};
  }
  function delay(ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); }
  function shape(s) {
    return s.source === source && s.state === 'playing' && !s.paused && s.speed === 2 &&
      s.output === 'mediacodec_embed' && s.hw === 'mediacodec' &&
      s.width === reference.width && s.height === reference.height && s.fps === reference.fps &&
      s.codec === reference.codec && s.audio === reference.audio && s.audio_rate === reference.audio_rate &&
      s.mute === reference.mute && s.surface_width === reference.surface_width &&
      s.surface_height === reference.surface_height && s.surface_visible && s.surface_attached;
  }
  function select(javaBackend) {
    var n = snapshot(), started = performance.now(), expected = 'ndk_codec=' + (javaBackend ? '0' : '1');
    if (n.source !== source || !n.id) return Promise.reject(Error('source changed before codec selection'));
    bridge.requestNativeCodecProbe(n.id, javaBackend);
    function wait() {
      var s = snapshot();
      if (shape(s) && s.options && s.options.indexOf(expected) >= 0) return s;
      if (s.source !== source || performance.now() - started > 6000) throw Error('codec selection failed: ' + expected);
      return delay(200).then(wait);
    }
    return delay(200).then(wait);
  }
  function finish(state, reason) {
    if (ending) return finishPromise;
    ending = true; result.state = 'restoring'; result.reason = reason || null;
    clearInterval(poll); clearTimeout(deadline);
    if (window.fetch === observedFetch) window.fetch = originalFetch;
    finishPromise = Promise.resolve().then(function () {
      if (!source) return;
      if (video.src !== source) { result.restore_skipped_source_changed = true; return; }
      return select(false).then(function () {
        video.currentTime = originalPosition;
        return delay(1000);
      });
    }).then(function () {
      var s = snapshot(); result.default_restored = !!(s.options && s.options.indexOf('ndk_codec=1') >= 0);
      if (source && !result.default_restored) {
        result.state = 'cleanup_failed'; result.cleanup_error = 'default backend not confirmed';
      } else result.state = state;
    }, function (error) { result.state = 'cleanup_failed'; result.cleanup_error = String(error); });
    return finishPromise;
  }
  result.stop = function () { return finish('aborted', 'probe stopped by caller'); };
  function observedFetch(input) {
    var path = typeof input === 'string' ? input : String(input && input.url || '');
    var before = snapshot();
    return originalFetch.apply(this, arguments).then(function (r) {
      if (path.indexOf('/api/v1/play/info?') === 0 && /[?&]prefetch=1(?:&|$)/.test(path)) {
        r.clone().json().then(function (j) {
          if (j.ok && j.data && j.data.mode === 'full' && before.id && before.id === snapshot().id) readyOwner = before.id;
        }, function () { result.observer_parse_error = true; });
      }
      return r;
    });
  }
  function phase(name, javaBackend) {
    if (result.state !== 'running') return Promise.reject(Error('probe no longer running'));
    var expected = 'ndk_codec=' + (javaBackend ? '0' : '1');
    return select(javaBackend).then(function (s) {
      if (result.state !== 'running') throw Error('probe stopped');
      bridge.requestPacingDiagnostics(s.id);
      video.currentTime = 5;
      return delay(2000);
    }).then(function () {
      var before = snapshot(), pacing = JSON.parse(bridge.pacingDiagnostics());
      if (result.state !== 'running' || !shape(before) || !before.options || before.options.indexOf(expected) < 0 ||
          !pacing || pacing.diagnostic_id !== before.id ||
          pacing.pacing_video_sync !== 'audio' || pacing.pacing_framedrop !== 'vo') throw Error('phase contract changed');
      return delay(5000).then(function () {
        var after = snapshot(), rate = (after.position - before.position) / ((after.at - before.at) / 1000);
        if (result.state !== 'running' || !shape(after) || !after.options || after.options.indexOf(expected) < 0 || before.id !== after.id ||
            after.drops < before.drops || rate < 1.5 || rate > 2.5) throw Error('sample contract changed');
        delete before.source; delete after.source;
        result.samples.push({phase: name, before: before, after: after, pacing: pacing,
          same_file: true, elapsed_ms: after.at - before.at, drops: after.drops - before.drops});
      });
    });
  }
  window.fetch = observedFetch;
  deadline = setTimeout(function () { finish('expired', 'eligible file waiting timeout'); }, 120000);
  var checking = false;
  poll = setInterval(function () {
    if (result.state !== 'waiting' || checking) return;
    var s = snapshot();
    if (!s.id || s.id !== readyOwner || s.width * s.height < 1900000 || s.speed !== 2 ||
        s.state !== 'playing' || s.duration < 30 || s.duration - s.position < 5) return;
    checking = true;
    var url = new URL(s.source, location.href);
    if (url.origin !== location.origin) { finish('aborted', 'nonlocal media source'); return; }
    fetch('/api/v1/player/diagnostics?media=' + encodeURIComponent(url.pathname)).then(function (r) { return r.json(); }).then(function (j) {
      checking = false;
      if (result.state !== 'waiting') return;
      if (snapshot().id !== s.id || !j.ok || !j.data.media_prepared || j.data.media_mode !== 'full') return;
      source = s.source; originalPosition = s.position; reference = s;
      result.original_position = originalPosition; result.media_bytes = j.data.media_bytes;
      clearInterval(poll); clearTimeout(deadline); window.fetch = originalFetch;
      result.state = 'running';
      deadline = setTimeout(function () { finish('expired', 'phase execution timeout'); }, 45000);
      phase('ndk_before', false).then(function () { return phase('java', true); })
        .then(function () { return phase('ndk_after', false); })
        .then(function () { finish('complete'); }, function (error) { finish('aborted', String(error)); });
    }, function (error) { checking = false; finish('aborted', String(error)); });
  }, 500);
  return {state: result.state, max_wait_seconds: 120, max_sample_seconds: 45};
})()
