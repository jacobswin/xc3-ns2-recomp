// SPDX-License-Identifier: GPL-3.0-or-later
import {layout} from './pages/device.js';
import {t} from './i18n.js';

// Only an explicit Menu/Options/+ press takes ownership. A reconnected device
// must release any held buttons first. Never repeat a click, tab switch or edit.
// Normalise the same spellings the runtime accepts, including pre-existing INIs.
export function confirmPreference(value) {
  const v = String(value ?? 'auto').trim().toLowerCase();
  if (['south','bottom','a','cross','x'].includes(v)) return 'south';
  if (['east','right','b','circle','o'].includes(v)) return 'east';
  return 'auto';
}
export function menuButtons(id, preference) {
  const choice = confirmPreference(preference);
  const east = choice === 'east' || (choice === 'auto' && layout(id).name === 'Nintendo Switch');
  return {confirm: east ? 1 : 0, back: east ? 0 : 1};
}
export function navigationReader(preference = () => 'auto') {
  let previous = new Map();
  let owner, repeating, nextRepeat;
  return (devices, now) => {
    const pads = devices.filter(p => p?.connected && p.mapping === 'standard');
    const next = new Map();
    let command;
    for (const pad of pads) {
      const key = [pad.index, pad.id].join(':');
      const old = previous.get(key);
      const down = pad.buttons.map(b => b.pressed);
      const edge = i => down[i] && !old?.down[i];
      const [x = 0, y = 0] = pad.axes;
      const cardinal = (neg, pos, value, last) => {
        if (down[neg] || down[pos]) return Number(!!down[pos]) - Number(!!down[neg]);
        const sign = Math.sign(value);
        return Math.abs(value) >= (last === sign ? 0.4 : 0.65) ? sign : 0;
      };
      const dx = cardinal(14,15,x,old?.dx);
      const dy = cardinal(12,13,y,old?.dy);
      const dir = dy ? (dy > 0 ? 'down' : 'up') : dx ? (dx > 0 ? 'right' : 'left') : null;
      next.set(key, {pad, down, dir, dx, dy});
      if (!old || command) continue;
      if (edge(9) && (!owner || owner === key)) {
        owner = owner ? undefined : key;
        command = owner ? 'enter' : 'leave';
        repeating = null;
        continue;
      }
      if (owner !== key) continue;
      const buttons = menuButtons(pad.id, preference());
      if (edge(buttons.back)) command = 'back';
      else if (edge(buttons.confirm)) command = 'confirm';
      else if (edge(4)) command = 'previous';
      else if (edge(5)) command = 'next';
      if (!dir || command) repeating = null;
      else if (dir !== old.dir) {
        command = dir;
        repeating = dir === 'down' || dir === 'up' ? dir : null;
        nextRepeat = now + 400;
      } else if (dir === repeating && now >= nextRepeat) {
        command = dir;
        nextRepeat = now + 125;
      }
    }
    previous = next;
    if (owner && !next.has(owner)) {
      owner = undefined;
      repeating = null;
      command = 'leave';
    }
    return {command, active: !!owner, pad: next.get(owner)?.pad ?? pads[0]};
  };
}

function focus(el) {
  if (!el) return;
  el.focus({preventScroll:true});
  el.scrollIntoView({block:'nearest',inline:'nearest'});
}

function adjust(el, step) {
  if (el.matches('select')) {
    const options = [...el.options].filter(o => !o.disabled);
    const target = options[options.indexOf(el.selectedOptions[0]) + step];
    if (!target) return;
    el.selectedIndex = target.index;
    el.dispatchEvent(new Event('change', {bubbles:true}));
  } else if (el.matches('input[type=number],input[type=range]')) {
    if (el.step === 'any' || el.readOnly) return;
    const before = el.value;
    el.stepUp(step);
    if (el.value !== before) el.dispatchEvent(new Event('input', {bubbles:true}));
  }
}

async function move(command, go) {
  const modal = document.querySelector('[aria-modal=true],dialog[open]');
  const nav = document.querySelector('#nav .active');
  const cur = document.activeElement;
  const inNav = !modal && cur.closest('#nav');
  if (command === 'back') {
    if (modal) modal.querySelector('[data-modal-cancel]')?.click();
    else focus(nav);
    return;
  }
  if (command === 'enter') {
    focus(modal ? modal.querySelector('[data-modal-cancel]') : nav);
    return;
  }
  if (cur.matches('[data-tab]') && (command === 'left' || command === 'right')) {
    command = command === 'left' ? 'previous' : 'next';
  }
  if (command === 'previous' || command === 'next') {
    if (modal || inNav) return;
    const tabs = [...document.querySelectorAll('#view [data-tab]')];
    if (!tabs.length) return;
    const index = cur.matches('[data-tab]') ? tabs.indexOf(cur) : tabs.findIndex(tab => tab.classList.contains('primary'));
    const tab = tabs[(index + (command === 'next' ? 1 : -1) + tabs.length) % tabs.length];
    tab.click();
    focus(tab);
    return;
  }
  const controls = root => [...root.querySelectorAll('button,input,select,textarea,a[href]')]
    .filter(el => el.getClientRects().length && !el.matches(':disabled,[hidden],[aria-disabled=true]') &&
      !el.closest('[inert],[hidden]') && getComputedStyle(el).visibility === 'visible');
  const view = document.querySelector('#view');
  const items = controls(modal || (inNav ? document.querySelector('#nav') : view));
  const index = items.indexOf(cur);
  if (index < 0) {
    focus(modal ? items[0] : nav);
    return;
  }
  if (command === 'up' || command === 'down') {
    const target = index + (command === 'down' ? 1 : -1);
    focus(items[target] || (target < 0 && !modal ? nav : cur));
  } else if (inNav && (command === 'confirm' || command === 'right')) {
    if (cur !== nav) await go(cur.dataset.page);
    // The destination may fetch its model asynchronously. Focus only after
    // its own render completes, never a control on the outgoing page.
    if (document.body.classList.contains('pad-nav') &&
        document.querySelector('#nav .active')?.dataset.page === cur.dataset.page) {
      focus(controls(view)[0] || document.querySelector('#nav .active'));
    }
  } else if (command === 'confirm' && cur.matches('[data-tab]')) {
    cur.click();
    focus(controls(view).find(el => el.closest('[data-panel]')));
  } else if (command === 'confirm' && !cur.matches('select,input[type=number],input[type=range]')) {
    cur.click();
  } else if (command === 'left' || command === 'right' || (command === 'confirm' && cur.matches('select'))) {
    adjust(cur, command === 'left' ? -1 : 1);
  }
  // Changing a setting can redraw the entire panel synchronously.
  if (!cur.isConnected && cur.dataset.f && !modal) {
    focus(controls(view).find(el => el.dataset.f === cur.dataset.f && el.dataset.part === cur.dataset.part));
  }
}

export function startNavigation(go, gameRunning, preference) {
  if (!navigator.getGamepads) return;
  const read = navigationReader(preference);
  const hint = document.createElement('small');
  hint.id = 'pad-hint';
  const reset = () => {
    read([], 0);
    hint.remove();
    document.body.classList.remove('pad-nav');
  };
  window.addEventListener('blur', reset);
  document.addEventListener('visibilitychange', reset);
  let busy = false;
  async function poll() {
    if (document.hidden || !document.hasFocus()) return;
    if (gameRunning()) { reset(); return; }
    let devices;
    try { devices = [...navigator.getGamepads()]; }
    catch { reset(); return; }
    const {command, pad, active} = read(devices, performance.now());
    document.body.classList.toggle('pad-nav', active);
    if (!pad) { hint.remove(); return; }
    const {name,keys} = layout(pad.id);
    const nintendo = name === 'Nintendo Switch';
    const menu = nintendo ? '+' : keys[0] === '×' ? 'Options' : 'Menu';
    const buttons = menuButtons(pad.id, preference());
    const caption = t(active ? 'padNav.active' : 'padNav.start', {
      menu, confirm: keys[buttons.confirm], back: keys[buttons.back], prev:keys[4], next:keys[5]
    });
    if (hint.textContent !== caption) hint.textContent = caption;
    if (!hint.isConnected) document.querySelector('#nav').append(hint);
    if (!command || !active || busy) return;
    busy = true;
    try { await move(command, go); }
    finally { busy = false; }
  }
  setInterval(poll, 40);
}
