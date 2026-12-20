// Temporary A/B/A compositor experiment in the authorized developer WebView.
// Replays an overlapping segment and restores visibility and the prior position.
// Records software counters only; it does not capture images or physical FPS.
(function (minimumPixels) {
  if (window.marsCompositorProbe && /waiting|running/.test(window.marsCompositorProbe.state)) {
    return {already_running: true};
  }
  var root = document.documentElement, originalVisibility = root.style.visibility;
  var originalFetch = window.fetch, readyOwner = '', owner = '', poll, deadline, restored = false;
  var result = {state: 'waiting', samples: [], requests: [], polls: 0,
    original_visibility: originalVisibility, minimum_pixels: minimumPixels};
  window.marsCompositorProbe = result;
  function snapshot() {
    var n = window.HongguoNativePlaybackAdapter.nativeDiagnostics();
    var video = document.getElementById('hero-video');
    return {at: performance.now(), id: n.diagnostic_id, state: n.state, paused: n.actual_pause,
      speed: n.actual_speed, width: n.width, height: n.height, output: n.video_output,
      hw: n.hwdec_current, codec: n.video_decoder, fps: n.source_fps,
      surface_width: n.surface_width, surface_height: n.surface_height,
      surface_visible: n.surface_visible, surface_attached: n.surface_attached,
      drops: n.frame_drop_count, decoder_drops: n.decoder_frame_drop_count,
      avsync: n.avsync, cache: n.demuxer_cache_duration, position: video.currentTime,
      duration: video.duration, hidden: document.hidden};
  }
  function restore() {
    if (restored) return;
    restored = true;
    root.style.visibility = originalVisibility;
    if (window.fetch === observedFetch) window.fetch = originalFetch;
    clearInterval(poll); clearTimeout(deadline);
    var current = snapshot();
    if (owner && current.id === owner && isFinite(result.original_position)) {
      document.getElementById('hero-video').currentTime = result.original_position;
      result.position_restore_requested = true;
    }
  }
  result.stop = function () {
    if (result.state !== 'waiting' && result.state !== 'running') return;
    restore(); result.state = 'aborted'; result.reason = 'probe stopped by caller';
  };
  function observedFetch(input) {
    var path = typeof input === 'string' ? input : String(input && input.url || '');
    var before = snapshot(), watched = path.indexOf('/api/v1/play/info?') === 0;
    var isPrefetch = /[?&]prefetch=1(?:&|$)/.test(path), started = performance.now();
    return originalFetch.apply(this, arguments).then(function (response) {
      if (watched) response.clone().json().then(function (j) {
        var current = snapshot();
        result.requests.push({prefetch: isPrefetch, ok: j.ok, http: response.status,
          mode: j.data && j.data.mode, before_state: before.state,
          same_owner: !!before.id && before.id === current.id,
          initial_remaining: (before.duration - before.position) / before.speed,
          elapsed_ms: performance.now() - started});
        if (result.requests.length > 20) result.requests.shift();
        if (isPrefetch && before.state === 'playing' && j.ok && j.data && j.data.mode === 'full' && before.id === current.id) readyOwner = before.id;
      }, function () { result.observer_parse_errors = (result.observer_parse_errors || 0) + 1; });
      return response;
    });
  }
  function valid(s) {
    return result.state === 'running' && s.id === owner && s.state === 'playing' && !s.paused && !s.hidden &&
      typeof s.drops === 'number' && isFinite(s.drops) &&
      s.width > 0 && s.height > 0 && s.surface_visible && s.surface_attached &&
      s.speed === 2 && s.output === 'mediacodec_embed' && s.hw === 'mediacodec';
  }
  function delay(ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); }
  function phase(name, visibility) {
    if (result.state !== 'running') return Promise.reject(Error('probe stopped'));
    root.style.visibility = visibility;
    document.getElementById('hero-video').currentTime = 5;
    return delay(2000).then(function () {
      var before = snapshot();
      if (!valid(before)) throw Error('playback changed before ' + name);
      return delay(5000).then(function () {
        var after = snapshot();
        if (!valid(after) || before.width !== after.width || before.height !== after.height ||
            before.surface_width !== after.surface_width || before.surface_height !== after.surface_height ||
            after.drops < before.drops || after.position <= before.position) {
          throw Error('playback changed during ' + name);
        }
        var rate = (after.position - before.position) / ((after.at - before.at) / 1000);
        if (rate < 1.5 || rate > 2.5) throw Error('playback clock changed during ' + name);
        result.samples.push({phase: name, before: before, after: after,
          elapsed_ms: after.at - before.at, drops: after.drops - before.drops});
      });
    });
  }
  window.fetch = observedFetch;
  deadline = setTimeout(function () {
    restore(); result.state = 'expired'; result.reason = 'eligible sample waiting timeout';
  }, 120000);
  poll = setInterval(function () {
    if (result.state !== 'waiting') return;
    var s = snapshot();
    result.polls++;
    result.candidate = {pixels: s.width * s.height, remaining: s.duration - s.position,
      ready: !!s.id && s.id === readyOwner, state: s.state, speed: s.speed,
      surface_visible: s.surface_visible, surface_attached: s.surface_attached};
    if (!s.id || s.id !== readyOwner || !isFinite(s.duration) || !isFinite(s.position) ||
        s.duration < 30 || s.duration - s.position < 5 || s.width * s.height < minimumPixels ||
        s.state !== 'playing' || s.speed !== 2 || s.hidden || originalVisibility === 'hidden') return;
    owner = s.id;
    result.state = 'running';
    if (!valid(s)) { result.state = 'waiting'; return; }
    clearInterval(poll);
    clearTimeout(deadline);
    deadline = setTimeout(function () {
      restore(); result.state = 'expired'; result.reason = 'phase execution timeout';
    }, 25000);
    window.fetch = originalFetch;
    result.state = 'running'; result.owner = owner;
    result.original_position = s.position;
    phase('visible_before', originalVisibility)
      .then(function () { return phase('overlay_hidden', 'hidden'); })
      .then(function () { return phase('visible_after', originalVisibility); })
      .then(function () { restore(); result.state = 'complete'; }, function (error) {
        restore(); if (result.state === 'running') result.state = 'aborted';
        if (!result.reason) result.reason = String(error);
      });
  }, 500);
  return {state: result.state, max_wait_seconds: 120, max_sample_seconds: 25};
})(1900000)
