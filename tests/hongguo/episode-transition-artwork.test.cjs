const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const app = fs.readFileSync(process.argv[2], 'utf8');
const backdropHelpers = app.slice(app.indexOf('  function clearBackdrop('), app.indexOf('  function updateHeroRankBadge('));
const featured = app.slice(app.indexOf('  function setFeatured('));
const artwork = featured.slice(featured.indexOf("    if (backdrop && transitionKind"), featured.indexOf('    setContentText(title,'));
assert.ok(backdropHelpers.length && artwork.length, 'Could not locate the upstream artwork implementation');

for (const [name, androidShell, engine, kind, expected, enabled, cover = 'ready'] of [
  ['Android MPV retains a ready poster during an episode switch', true, 'mpv', 'episode', 'url(ready)', true],
  ['Android Media3 retains its original episode behavior', true, 'media3', 'episode', 'none', false],
  ['non-Android MPV retains its original episode behavior', false, 'mpv', 'episode', 'none', false],
  ['a different drama never retains the previous poster', true, 'mpv', 'series', 'none', false, 'not-yet-loaded'],
  ['new artwork never displays the stale poster while loading', true, 'mpv', 'episode', 'none', true, 'not-yet-loaded'],
]) {
  test(name, () => {
    const classes = new Set();
    const layer = () => ({ style: { backgroundImage: 'url(ready)' }, classList: new Set() });
    const backdrop = Object.assign(layer(), { __coverSource: 'ready' });
    const poster = layer();
    const hero = { classList: { toggle: (name, on) => on ? classes.add(name) : classes.delete(name) } };
    const elements = { hero, 'hero-loading-poster': poster };
    vm.runInNewContext(backdropHelpers + artwork, {
      backdrop, document: { getElementById: id => elements[id] }, androidShell,
      playbackEngineName: () => engine, transitionKind: kind,
      item: { cover },
      Image: function () {},
    });
    assert.equal(poster.style.backgroundImage, expected);
    assert.equal(classes.has('is-mars-episode-poster'), enabled);
  });
}
