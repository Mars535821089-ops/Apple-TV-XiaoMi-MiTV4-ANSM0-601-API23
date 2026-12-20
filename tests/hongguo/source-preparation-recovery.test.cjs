const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { test } = require('node:test');
const path = require('node:path');
const ui = process.argv[2];
const app = fs.readFileSync(path.join(ui, 'app.js'), 'utf8');
const start = app.indexOf('  function recoverPlaybackPreparation(');
const body = app.slice(start, app.indexOf('  function preparationFailureMessage(', start));
const recoveryCode = fs.readFileSync(path.join(ui, 'playback-recovery.js'), 'utf8');

function fixture(changes = {}) {
  const context = { module: { exports: {} } };
  vm.runInNewContext(recoveryCode, context);
  const playback = { generation: 7, owner: 3, episode: 12, position: 0, timing: { automatic_next: true } };
  const calls = [];
  Object.assign(context, {
    webosShell: false, androidShell: true, activePlayback: playback,
    feedGeneration: 7, accountEpoch: 3, feedIndex: 0, applicationInBackground: false,
    applicationHidden: () => false, isPlaybackPage: () => true,
    playbackEngineName: () => 'mpv', playbackRecovery: context.module.exports.create({ maxAttempts: 1 }),
    playFeedItem: (...args) => calls.push(args), ...changes,
  });
  vm.runInNewContext(body, context);
  return { context, playback, calls, run: (error = { code: 'VIDEO_MODEL_EMPTY' }) => context.recoverPlaybackPreparation(playback, error, 7) };
}

test('automatic MPV preparation retries the pending episode at zero once', () => {
  const f = fixture();
  assert.equal(f.run(), true);
  assert.deepEqual(Array.from(f.calls[0].slice(0, 3)), [0, 12, 0]);
  assert.equal(f.calls[0][5].recoveryAttempts, 1);
  assert.equal(f.calls[0][5].automaticNext, true);
  assert.equal(f.run(), false);
  assert.equal(f.calls.length, 1);
});

for (const [name, changes, error, mutate] of [
  ['manual selection', {}, undefined, p => { p.timing.automatic_next = false; }],
  ['denied source', {}, { code: 'FORBIDDEN', status: 403 }],
  ['upstream recovery already exhausted', {}, { code: 'VIDEO_MODEL_EMPTY', recoveryComplete: true }],
  ['cancelled', {}, { code: 'VIDEO_MODEL_EMPTY', name: 'AbortError' }],
  ['retired generation', { feedGeneration: 8 }],
  ['retired account', { accountEpoch: 4 }],
  ['background', { applicationInBackground: true }],
  ['non-Android MPV', { androidShell: false }],
]) {
  test(name + ' does not start automatic preparation', () => {
    const f = fixture(changes);
    if (mutate) mutate(f.playback);
    assert.equal(f.run(error), false);
    assert.equal(f.calls.length, 0);
  });
}

test('normal MPV decoder errors remain stopped', () => {
  const f = fixture();
  assert.equal(f.context.playbackRecovery.next({ native: 'mpv' }), 'stop');
});
