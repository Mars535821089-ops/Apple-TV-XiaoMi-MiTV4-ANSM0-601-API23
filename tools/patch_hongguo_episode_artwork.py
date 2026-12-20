"""Retain same-drama artwork behind the native Android MPV handoff."""

OLD = """      // Same-drama navigation must not reveal the drama poster when a frame
      // capture or native replacement is unavailable. Those capabilities only
      // choose the video handoff; they do not choose the navigation artwork.
      if (transitionKind === 'episode') clearBackdrop(backdrop, poster);"""
NEW = """      // Android MPV uses the same-drama poster if native output is interrupted.
      var mpvEpisodePoster = transitionKind === 'episode' && androidShell && playbackEngineName() === 'mpv';
      document.getElementById('hero').classList.toggle('is-mars-episode-poster', mpvEpisodePoster);
      if (mpvEpisodePoster) setBackdrop(backdrop, item, poster, false);
      else if (transitionKind === 'episode') clearBackdrop(backdrop, poster);"""

ANCHOR = ".hero.is-preparing-video.is-episode-transition .hero-backdrop, .hero.is-preparing-video.is-episode-transition .hero-loading-poster { visibility: hidden; }"
RULE = """
/* The regular poster stays below any captured frame or decoded episode cover. */
.hero.is-mars-episode-poster.is-preparing-video.is-episode-transition:not(.is-native-frame-revealing):not(.is-range-transition):not(.is-native-mpv-episode-transition) .hero-loading-poster,
.hero.is-mars-episode-poster.is-preparing-video.is-episode-transition.is-range-source-reset:not(.is-native-frame-revealing) .hero-loading-poster { visibility: visible; }"""


def patch(app, css):
    if app.count(NEW) == 1 and css.count(ANCHOR + RULE) == 1:
        return app, css
    if "is-mars-episode-poster" in app or "is-mars-episode-poster" in css:
        raise ValueError("Episode artwork integration is only partially applied")
    if app.count("\n" + OLD + "\n") != 1 or css.count(ANCHOR) != 1:
        raise ValueError("Unexpected upstream episode artwork entry points")
    return app.replace(OLD, NEW, 1), css.replace(ANCHOR, ANCHOR + RULE, 1)
