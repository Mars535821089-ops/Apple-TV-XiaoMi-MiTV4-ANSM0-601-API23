'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const filename = path.resolve(__dirname, '../../src/hongguo/ui/mars-smooth-motion.js');
// Missing implementation is a deliberate assertion failure during the red phase.
function api() { assert.ok(fs.existsSync(filename), 'smooth-motion module must exist'); return require(filename); }
function native(enabled = false, state = enabled ? 'configured' : 'off') {
  const writes = [];
  return { writes, smoothMotionEnabled: () => enabled,
    setSmoothMotionEnabled(value) { writes.push(value); enabled = value; state = value ? 'configured' : 'off'; },
    smoothMotionStatus: () => JSON.stringify({ state, configured: enabled }), requestSmoothMotionStatus() {} };
}
function setup(bridge) {
  let current = bridge, visible = true; const renders = [], queue = [];
  const controller = api().create({ getBridge: () => current, visible: () => visible,
    render: value => renders.push(value), schedule: fn => { queue.push(fn); return queue.length; }, cancel() {} });
  return { controller, renders, queue, replace: b => { current = b; }, hide: () => { visible = false; } };
}
test('native default is off and reading/refreshing never writes a preference', () => {
  const bridge = native(); const s = setup(bridge); s.controller.refresh(); s.controller.refresh();
  assert.equal(s.renders.at(-1).enabled, false); assert.equal(s.renders.at(-1).state, 'off'); assert.deepEqual(bridge.writes, []);
});
test('one explicit user toggle causes exactly one native write and reports configured without claiming activation', () => {
  const bridge = native(); const s = setup(bridge); s.controller.refresh();
  assert.equal(s.controller.toggle(), true); assert.deepEqual(bridge.writes, [true]);
  const view = s.renders.at(-1); assert.equal(view.enabled, true); assert.match(view.message, /未确认/); assert.doesNotMatch(view.message, /60|120|MEMC|AI/);
});
test('configured but unavailable remains honestly unavailable and can be turned off', () => {
  const bridge = native(true, 'unavailable'); const s = setup(bridge); s.controller.refresh();
  assert.equal(s.renders.at(-1).enabled, true); assert.match(s.renders.at(-1).message, /不可用/);
  assert.equal(s.controller.toggle(), true); assert.deepEqual(bridge.writes, [false]);
});
test('malformed status and thrown native calls are displayed without inventing success', () => {
  const bridge = native(); bridge.smoothMotionStatus = () => '{'; const s = setup(bridge); s.controller.refresh();
  assert.equal(s.renders.at(-1).state, 'unavailable');
  bridge.setSmoothMotionEnabled = () => { throw Error('fail'); }; assert.equal(s.controller.toggle(), false);
  assert.match(s.renders.at(-1).message, /失败/); assert.equal(s.renders.at(-1).enabled, false);
});
test('missing native API is focusable but unavailable, with no writes', () => {
  const s = setup(null); s.controller.refresh(); assert.equal(s.controller.toggle(), false);
  assert.equal(s.renders.at(-1).supported, false); assert.match(s.renders.at(-1).message, /不可用/);
});
test('old poll callbacks cannot affect replaced native binding or disposed widget', () => {
  const s = setup(native()); s.controller.refresh(true); const old = s.queue.shift(); const count = s.renders.length;
  s.replace(native(true)); old(); assert.equal(s.renders.length, count);
  s.controller.refresh(true); const pending = s.queue.shift(); s.controller.dispose(); pending(); assert.equal(s.renders.length, count + 1);
});
test('polling stops when settings hides and is bounded', () => {
  const s = setup(native()); s.controller.refresh(true); const count = s.renders.length; s.hide();
  s.queue.shift()(); assert.equal(s.renders.length, count); assert.equal(s.queue.length, 0);
  const other = setup(native()); other.controller.refresh(true); let polls = 0;
  while (other.queue.length) { other.queue.shift()(); assert.ok(++polls <= 5); }
});

// Small DOM fixture only implements actual host operations; no browser dependencies.
class Element {
  constructor(tag = 'div') { this.tagName = tag.toUpperCase(); this.style = {}; this.children = []; this.attributes = {}; this.listeners = {}; this.textContent = ''; this.parentNode = null; }
  setAttribute(k, v) { this.attributes[k] = String(v); }
  getAttribute(k) { return this.attributes[k] || null; }
  appendChild(child) { child.parentNode = this; this.children.push(child); return child; }
  removeChild(child) { this.children.splice(this.children.indexOf(child), 1); child.parentNode = null; }
  contains(child) { return child === this || this.children.some(c => c.contains(child)); }
  addEventListener(k, cb) { (this.listeners[k] ||= []).push(cb); }
  removeEventListener(k, cb) { this.listeners[k] = (this.listeners[k] || []).filter(f => f !== cb); }
  querySelector(selector) { return this.children.flatMap(c => [c, ...c.all()]).find(c => selector[0] === '#' ? c.id === selector.slice(1) : (c.className || '').split(' ').includes(selector.slice(1))) || null; }
  all() { return this.children.flatMap(c => [c, ...c.all()]); }
}
function dom() {
  const page = new Element(), card = page.appendChild(new Element()), actions = card.appendChild(new Element());
  card.id = 'app-update-card'; actions.className = 'app-update-actions';
  const prior = actions.appendChild(new Element('button')); prior.id = 'app-check-update';
  const doc = { hidden: false, getElementById: id => id === 'settings-page' ? page : page.querySelector('#' + id), createElement: tag => new Element(tag) };
  const observers = []; let locale;
  const host = { document: doc, HongguoNativePlayer: native(), HongguoI18n: { onChange(cb) { locale = cb; } },
    MutationObserver: class { constructor(cb) { this.callback = cb; observers.push(this); } observe(node, options) { this.node = node; this.options = options; } disconnect() {} },
    setTimeout() { throw Error('Hidden settings must not poll'); }, clearTimeout() {} };
  page.className = 'is-hidden';
  return { host, page, card, actions, prior, observers, locale: () => locale() };
}
test('repeated mount and locale changes keep one widget/listener and preserve existing settings controls', () => {
  const d = dom(); const first = api().install(d.host); const second = api().install(d.host); d.locale();
  assert.equal(first, second); assert.equal(d.actions.children[0], d.prior);
  const buttons = d.page.all().filter(n => n.id === 'mars-smooth-motion-toggle'); assert.equal(buttons.length, 1);
  const toggle = buttons[0]; assert.equal(toggle.getAttribute('data-focus'), toggle.id); assert.match(toggle.className, /app-update-action/);
  assert.equal(toggle.getAttribute('role'), 'switch'); assert.equal(toggle.getAttribute('aria-checked'), 'false');
  assert.equal(toggle.listeners.click.length, 1); assert.equal(d.observers.length, 1); assert.equal(d.observers[0].node, d.page);
  toggle.listeners.click[0](); assert.deepEqual(d.host.HongguoNativePlayer.writes, [true]);
});
test('settings child rerender replaces stale widget without duplicate listener or automatic writes', () => {
  const d = dom(); api().install(d.host); const old = d.page.querySelector('#mars-smooth-motion-toggle');
  old.parentNode.removeChild(old); d.observers[0].callback([{ type: 'childList' }]);
  const fresh = d.page.querySelector('#mars-smooth-motion-toggle'); assert.notEqual(old, fresh); assert.equal(fresh.listeners.click.length, 1);
  old.listeners.click?.forEach(fn => fn()); assert.deepEqual(d.host.HongguoNativePlayer.writes, []);
});
test('an existing enabled preference is preserved on first render without enabling it again', () => {
  const bridge = native(true); const s = setup(bridge); s.controller.refresh();
  assert.equal(s.renders.at(-1).enabled, true); assert.deepEqual(bridge.writes, []);
});
test('stale playback off status cannot override a newly saved enabled preference', () => {
  const bridge = native(); bridge.smoothMotionStatus = () => JSON.stringify({ configured: false, state: 'off' });
  const s = setup(bridge); s.controller.refresh(); s.controller.toggle();
  assert.equal(s.renders.at(-1).enabled, true); assert.match(s.renders.at(-1).message, /尚未同步/);
});
test('frame counters and display refresh rate never become a fabricated output FPS claim', () => {
  const bridge = native(true); bridge.smoothMotionStatus = () => JSON.stringify({ configured: true, state: 'configured', display_sync_active: true, display_fps: 120, interpolated_frames: 60 });
  const s = setup(bridge); s.controller.refresh(); assert.match(s.renders.at(-1).message, /报告显示同步/);
  assert.doesNotMatch(s.renders.at(-1).message, /120|60|FPS/);
});
test('native save rejection stays off with an explicit failure', () => {
  const bridge = native(); bridge.setSmoothMotionEnabled = value => bridge.writes.push(value);
  const s = setup(bridge); s.controller.refresh(); assert.equal(s.controller.toggle(), false);
  assert.equal(s.renders.at(-1).enabled, false); assert.match(s.renders.at(-1).message, /保存失败/);
});
test('a native setter that fails after committing still displays the actual preference', () => {
  const bridge = native(); const setter = bridge.setSmoothMotionEnabled;
  bridge.setSmoothMotionEnabled = value => { setter.call(bridge, value); throw Error('reply failed'); };
  const s = setup(bridge); s.controller.refresh(); assert.equal(s.controller.toggle(), false);
  assert.equal(s.renders.at(-1).enabled, true); assert.match(s.renders.at(-1).message, /失败/);
});
test('native unavailability is visible even while its preference is off', () => {
  const s = setup(native(false, 'unavailable')); s.controller.refresh();
  assert.equal(s.renders.at(-1).enabled, false); assert.equal(s.renders.at(-1).state, 'unavailable');
  assert.match(s.renders.at(-1).message, /不可用/);
});
test('developer experiment has its own headed full-width subsection while retaining appUpdates focus contract', () => {
  const d = dom(); api().install(d.host);
  const section = d.page.querySelector('#mars-smooth-motion-experiment'); assert.ok(section);
  assert.equal(section.parentNode, d.card); assert.equal(section.style.width, '100%');
  assert.equal(section.querySelector('#mars-smooth-motion-heading').textContent, '开发版实验');
  const button = section.querySelector('#mars-smooth-motion-toggle'); assert.ok(button);
  assert.match(button.className, /app-update-action/); assert.equal(button.getAttribute('data-focus'), button.id);
  assert.equal(d.actions.children.length, 1); assert.equal(d.actions.children[0], d.prior);
});
test('restore_failed explicitly reports incomplete restoration even when preference is off', () => {
  const bridge = native(false);
  bridge.smoothMotionStatus = () => JSON.stringify({ state: 'unavailable', configured: false, error: 'restore_failed' });
  const s = setup(bridge); s.controller.refresh();
  assert.equal(s.renders.at(-1).enabled, false); assert.equal(s.renders.at(-1).state, 'unavailable');
  assert.match(s.renders.at(-1).message, /原播放参数恢复失败，请退出并重新打开开发版/);
  assert.doesNotMatch(s.renders.at(-1).message, /已关闭/);
});
test('disable reply or status request failure cannot hide an incomplete restoration', () => {
  for (const failure of ['setter', 'request']) {
    const bridge = native(true); const setter = bridge.setSmoothMotionEnabled;
    bridge.smoothMotionStatus = () => JSON.stringify({ state: 'unavailable', configured: false, error: 'restore_failed' });
    if (failure === 'setter') bridge.setSmoothMotionEnabled = value => { setter.call(bridge, value); throw Error('reply failed'); };
    else bridge.requestSmoothMotionStatus = () => { throw Error('request failed'); };
    const s = setup(bridge); s.controller.refresh(); s.controller.toggle();
    assert.equal(s.renders.at(-1).enabled, false);
    assert.match(s.renders.at(-1).message, /原播放参数恢复失败，请退出并重新打开开发版/);
  }
});
test('saved OFF preference waits for actor restoration while native configuration remains active', () => {
  const bridge = native(true);
  let status = { state: 'configured', configured: true, display_sync_active: true };
  bridge.smoothMotionStatus = () => JSON.stringify(status);
  const s = setup(bridge); s.controller.refresh(); s.controller.toggle();
  const pending = s.renders.at(-1);
  assert.equal(pending.enabled, false); assert.equal(pending.state, 'pending');
  assert.equal(pending.message, '关闭请求已保存；正在等待原播放参数恢复确认，尚未确认关闭完成。');
  assert.doesNotMatch(pending.message, /已关闭帧混合平滑/);
  assert.deepEqual(bridge.writes, [false]);
  status = { state: 'off', configured: false }; s.controller.refresh();
  assert.equal(s.renders.at(-1).state, 'off'); assert.equal(s.renders.at(-1).message, '已关闭帧混合平滑。');
  assert.deepEqual(bridge.writes, [false]);
});
test('native pending with OFF preference remains unconfirmed without automatic writes', () => {
  const bridge = native(false);
  bridge.smoothMotionStatus = () => JSON.stringify({ state: 'pending', configured: false });
  const s = setup(bridge); s.controller.refresh();
  assert.equal(s.renders.at(-1).enabled, false); assert.equal(s.renders.at(-1).state, 'pending');
  assert.equal(s.renders.at(-1).message, '关闭请求已保存；正在等待原播放参数恢复确认，尚未确认关闭完成。');
  assert.deepEqual(bridge.writes, []);
});

test('native notification updates late OFF and configured confirmations without requests, writes or timers', () => {
  for (const enabled of [false, true]) {
    const d = dom(); d.page.className = '';
    const bridge = d.host.HongguoNativePlayer = native(enabled);
    let status = { state: 'pending', configured: enabled }, requests = 0, schedules = 0;
    const queue = [];
    bridge.smoothMotionStatus = () => JSON.stringify(status);
    bridge.requestSmoothMotionStatus = () => { requests++; };
    d.host.setTimeout = fn => { schedules++; queue.push(fn); return schedules; };
    const installation = api().install(d.host);
    installation.refresh();
    while (queue.length) queue.shift()();
    const button = d.page.querySelector('#mars-smooth-motion-toggle');
    const message = d.page.querySelector('#mars-smooth-motion-status');
    assert.equal(button.getAttribute('data-smooth-state'), 'pending');
    const before = { requests, schedules };
    status = { state: enabled ? 'configured' : 'off', configured: enabled, display_sync_active: true };
    assert.equal(typeof installation.update, 'function');
    installation.update();
    assert.equal(button.getAttribute('data-smooth-state'), enabled ? 'configured' : 'off');
    assert.equal(button.getAttribute('aria-checked'), String(enabled));
    assert.match(message.textContent, enabled ? /报告显示同步/ : /已关闭帧混合平滑/);
    assert.deepEqual({ requests, schedules }, before);
    assert.deepEqual(bridge.writes, []); assert.equal(queue.length, 0);
  }
});

test('native notification does no work while settings is hidden or the installation is disposed', () => {
  for (const hiddenBy of ['class', 'aria', 'document', 'disposed']) {
    const d = dom(); const installation = api().install(d.host);
    d.page.className = '';
    if (hiddenBy === 'class') d.page.className = 'is-hidden';
    if (hiddenBy === 'aria') d.page.setAttribute('aria-hidden', 'true');
    if (hiddenBy === 'document') d.host.document.hidden = true;
    if (hiddenBy === 'disposed') installation.dispose();
    d.page.querySelector = () => { throw Error('Inactive notification must not reconcile DOM'); };
    d.host.HongguoNativePlayer.smoothMotionEnabled = () => { throw Error('Inactive notification must not read native'); };
    assert.equal(typeof installation.update, 'function');
    installation.update();
    assert.deepEqual(d.host.HongguoNativePlayer.writes, []);
  }
});

test('an old notification handle cannot update a replacement installation', () => {
  const d = dom(); const old = api().install(d.host);
  old.dispose(); const replacement = api().install(d.host); d.page.className = '';
  const button = d.page.querySelector('#mars-smooth-motion-toggle');
  d.host.HongguoNativePlayer = native(true);
  assert.equal(typeof old.update, 'function');
  old.update(); assert.equal(button.getAttribute('aria-checked'), 'false');
  replacement.update(); assert.equal(button.getAttribute('aria-checked'), 'true');
});

test('a notification handle that no longer owns the host does no work', () => {
  const d = dom(); const old = api().install(d.host); d.page.className = '';
  d.host.__marsSmoothMotionInstallation = { update() {} };
  d.page.querySelector = () => { throw Error('Superseded notification must not reconcile DOM'); };
  assert.equal(typeof old.update, 'function');
  old.update();
});
