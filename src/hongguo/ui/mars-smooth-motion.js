/* Optional mpv frame blending preference. No account, playback or network hooks. */
(function (root) {
  'use strict';
  var TITLE = '帧混合平滑（实验）';
  var WARNING = '默认关闭。可能产生重影并增加性能开销；开启后是否生效取决于播放与显示条件。';

  function create(options) {
    var disposed = false, generation = 0, timer = null;
    var schedule = options.schedule || function (fn) { return setTimeout(fn, 250); };
    var cancel = options.cancel || function (id) { clearTimeout(id); };
    var view = { enabled: false, supported: false, state: 'unavailable', message: '当前播放器不可用。' };
    function stop() { generation++; if (timer !== null) cancel(timer); timer = null; }
    function available(bridge) {
      return bridge && typeof bridge.smoothMotionEnabled === 'function' && typeof bridge.setSmoothMotionEnabled === 'function' &&
        typeof bridge.smoothMotionStatus === 'function' && typeof bridge.requestSmoothMotionStatus === 'function';
    }
    function read(bridge) {
      view = { enabled: false, supported: false, state: 'unavailable', restoreFailed: false, message: '当前播放器不提供帧混合平滑，功能不可用。' };
      if (!available(bridge)) return;
      try {
        var enabled = bridge.smoothMotionEnabled();
        if (typeof enabled !== 'boolean') throw new Error('Invalid preference');
        view.enabled = enabled; view.supported = true;
      } catch (ignoredPreference) { view.message = '读取帧混合设置失败，状态不可用。'; return; }
      try {
        var status = JSON.parse(bridge.smoothMotionStatus());
        if (!status || ['off', 'configured', 'pending', 'unavailable'].indexOf(status.state) < 0 || typeof status.configured !== 'boolean') throw new Error('Invalid status');
        if (status.error === 'restore_failed') {
          view.restoreFailed = true; view.state = 'unavailable';
          view.message = '原播放参数恢复失败，请退出并重新打开开发版。';
          return;
        }
        // Native preference is authoritative; lagging playback status never changes the switch.
        if (status.state === 'unavailable') {
          view.state = 'unavailable'; view.message = (view.enabled ? '设置已开启' : '设置已关闭') + '，但当前播放条件下帧混合不可用。';
        } else if (!view.enabled && status.state === 'off' && !status.configured) {
          view.state = 'off'; view.message = '已关闭帧混合平滑。';
        } else if (!view.enabled || status.state === 'pending') {
          view.state = 'pending'; view.message = view.enabled ? '开启请求已保存；正在等待播放器确认，帧混合生效未确认。' :
            '关闭请求已保存；正在等待原播放参数恢复确认，尚未确认关闭完成。';
        }
        else if (!status.configured || status.state === 'off') {
          view.state = 'configured'; view.message = '设置已开启；播放器状态尚未同步，实际生效未确认。';
        } else {
          view.state = 'configured';
          view.message = status.display_sync_active === true ? '设置已开启；播放器报告显示同步已启用，帧混合效果仍需实际观察。' :
            status.display_sync_active === false ? '设置已开启；当前显示同步未启用，帧混合生效未确认。' : '设置已开启；实际帧混合生效未确认。';
        }
      } catch (ignoredStatus) { view.state = 'unavailable'; view.message = '播放器状态读取失败，帧混合生效情况不可用。'; }
    }
    function render() { if (!disposed) options.render({ enabled: view.enabled, supported: view.supported, state: view.state, message: view.message }); }
    function poll(bridge, token, remaining) {
      if (remaining <= 0 || disposed || !options.visible()) return;
      timer = schedule(function () {
        if (disposed || token !== generation || bridge !== options.getBridge() || !options.visible()) return;
        timer = null;
        read(bridge); render(); poll(bridge, token, remaining - 1);
      });
    }
    function refresh(request) {
      if (disposed) return;
      stop(); var bridge = options.getBridge(); read(bridge); render();
      if (request && view.supported && options.visible()) {
        try { bridge.requestSmoothMotionStatus(); } catch (ignoredRequest) { view.state = 'unavailable'; if (!view.restoreFailed) view.message = '播放器状态请求失败，生效情况未确认。'; render(); return; }
        poll(bridge, generation, 4);
      }
    }
    return {
      refresh: refresh,
      toggle: function () {
        if (disposed) return false;
        stop(); var bridge = options.getBridge(); read(bridge);
        if (!view.supported) { render(); return false; }
        var desired = !view.enabled;
        try {
          bridge.setSmoothMotionEnabled(desired); read(bridge);
          if (!view.supported || view.enabled !== desired) throw new Error('Preference not saved');
        } catch (ignoredSave) { read(bridge); if (!view.restoreFailed) view.message = '帧混合设置保存失败，请核对当前开关状态后重试。'; render(); return false; }
        render();
        if (options.visible()) {
          try { bridge.requestSmoothMotionStatus(); poll(bridge, generation, 4); }
          catch (ignoredRequest) { view.state = 'unavailable'; if (!view.restoreFailed) view.message = '设置已保存；播放器状态请求失败，生效情况未确认。'; render(); }
        }
        return true;
      },
      stop: stop,
      dispose: function () { stop(); disposed = true; }
    };
  }

  function install(host) {
    if (host.__marsSmoothMotionInstallation) return host.__marsSmoothMotionInstallation;
    var document = host.document, page = document && document.getElementById('settings-page');
    if (!page) return null; // app.js must already have rendered the settings host.
    var widget = null, observer = null, disposed = false, wasVisible = false;
    function visible() {
      return !disposed && !document.hidden && !/(^|\s)is-hidden(\s|$)/.test(page.className || '') && page.getAttribute('aria-hidden') !== 'true';
    }
    function add(parent, tag, id, className, text) {
      var element = document.createElement(tag); element.id = id;
      if (className) element.className = className;
      if (text) element.textContent = text;
      parent.appendChild(element); return element;
    }
    function destroyWidget() {
      if (!widget) return;
      widget.controller.dispose(); widget.button.removeEventListener('click', widget.click);
      [widget.section].forEach(function (node) { if (node.parentNode) node.parentNode.removeChild(node); });
      widget = null;
    }
    function mount(request) {
      if (disposed) return;
      var card = page.querySelector('#app-update-card'), actions = card && card.querySelector('.app-update-actions');
      if (!actions) { destroyWidget(); return; }
      if (widget && (!card.contains(widget.section) || !widget.section.contains(widget.button) || !widget.section.contains(widget.warning) || !widget.section.contains(widget.status))) destroyWidget();
      if (!widget) {
        var section = add(card, 'section', 'mars-smooth-motion-experiment');
        section.setAttribute('aria-labelledby', 'mars-smooth-motion-heading');
        section.style.width = '100%'; section.style.boxSizing = 'border-box';
        section.style.marginTop = '1.25em'; section.style.paddingTop = '1em';
        section.style.borderTop = '1px solid currentColor';
        add(section, 'h3', 'mars-smooth-motion-heading', '', '开发版实验');
        var experimentActions = add(section, 'div', 'mars-smooth-motion-actions', 'app-update-actions');
        var button = add(experimentActions, 'button', 'mars-smooth-motion-toggle', 'app-update-action account-action');
        button.setAttribute('type', 'button'); button.setAttribute('data-focus', button.id);
        button.setAttribute('role', 'switch'); button.setAttribute('aria-label', TITLE);
        button.setAttribute('aria-describedby', 'mars-smooth-motion-warning mars-smooth-motion-status');
        var warning = add(section, 'p', 'mars-smooth-motion-warning', '', WARNING);
        var status = add(section, 'p', 'mars-smooth-motion-status');
        status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite');
        var local = { section: section, button: button, warning: warning, status: status };
        local.controller = create({ getBridge: function () { return host.HongguoNativePlayer; }, visible: visible,
          schedule: function (fn) { return host.setTimeout(fn, 250); }, cancel: function (id) { host.clearTimeout(id); },
          render: function (value) {
            if (widget !== local) return;
            button.textContent = TITLE + '：' + (value.supported ? (value.enabled ? '已开启' : '已关闭') : '不可用');
            button.setAttribute('aria-checked', String(value.enabled)); button.setAttribute('aria-disabled', String(!value.supported));
            button.setAttribute('data-smooth-state', value.state); status.textContent = value.message;
          }
        });
        local.click = function () { if (widget === local) local.controller.toggle(); };
        button.addEventListener('click', local.click); widget = local;
      }
      widget.controller.refresh(request && visible());
    }
    function reconcile(records) {
      var nowVisible = visible();
      var removed = widget && (!page.contains(widget.button) || !page.contains(widget.warning) || !page.contains(widget.status));
      var visibilityChange = nowVisible !== wasVisible;
      // Ignore all writes within the widget itself, and unrelated settings status updates.
      if (removed || !widget || visibilityChange) mount(visibilityChange && nowVisible);
      if (!nowVisible && widget) widget.controller.stop();
      wasVisible = nowVisible;
    }
    var installation = { refresh: function () { mount(true); }, update: function () {
      if (!disposed && host.__marsSmoothMotionInstallation === installation && visible()) mount(false);
    }, dispose: function () {
      disposed = true; if (observer) observer.disconnect(); destroyWidget();
      if (host.__marsSmoothMotionInstallation === installation) delete host.__marsSmoothMotionInstallation;
    } };
    host.__marsSmoothMotionInstallation = installation;
    mount(false); wasVisible = visible();
    if (typeof host.MutationObserver === 'function') {
      observer = new host.MutationObserver(reconcile);
      observer.observe(page, { childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'aria-hidden'] });
    }
    if (host.HongguoI18n && typeof host.HongguoI18n.onChange === 'function') host.HongguoI18n.onChange(function () { if (!disposed) mount(visible()); });
    return installation;
  }
  var api = { create: create, install: install };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else { root.MarsSmoothMotion = api; install(root); }
}(this));
