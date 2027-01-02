// SPDX-License-Identifier: GPL-3.0-or-later
// WebView2 sees the exposed device, which may be virtualized by Steam Input.
import { padArt, paintInputs } from './pad-art.js';
import { esc } from '../util.js';
import { t } from '../i18n.js';

export function layout(id) {
  const sony = /054c|dualsense|dualshock|playstation/i.test(id);
  if (sony) {
    const name = /0df2|dualsense edge/i.test(id) ? 'DualSense Edge'
      : /0ce6|dualsense/i.test(id) ? 'DualSense'
      : /05c4|09cc|dualshock 4/i.test(id) ? 'DualShock 4' : 'PlayStation';
    return {name, symmetric:true, keys:['×','○','□','△','L1','R1','L2','R2']};
  }
  if (/057e|nintendo|switch|joy-con/i.test(id))
    return {name:'Nintendo Switch', keys:['B','A','Y','X','L','R','ZL','ZR']};
  if (/045e|xbox|xinput/i.test(id))
    return {name:'Xbox', keys:['A','B','X','Y','LB','RB','LT','RT']};
  return {name:'Gamepad', keys:['0','1','2','3','4','5','6','7']};
}

// Compare snapshots, not the mutable Gamepad objects exposed by the browser.
// A held control cannot continually take focus from a second device.
export function selector() {
  let active;
  let previous = new Map();
  return pads => {
    const next = new Map();
    let press, motion;
    for (const pad of pads) {
      const old = previous.get(pad.index);
      const buttons = pad.buttons.map(b => b.pressed);
      const axes = pad.axes.map(v => Math.abs(v) > 0.25);
      if (buttons.some((down,i) => down && !old?.buttons[i])) press = pad.index;
      if (axes.some((moved,i) => moved && !old?.axes[i])) motion = pad.index;
      next.set(pad.index, {buttons, axes});
    }
    previous = next;
    active = press ?? motion ?? (next.has(active) ? active : pads[0]?.index);
    return active;
  };
}

export function preview(pad, active) {
  const type = layout(pad.id);
  const title = `<div class="device-caption"><div class="row wrap"><strong>${type.name}</strong>
    ${active ? '<span class="chip ok">'+esc(t('device.active'))+'</span>' : ''}</div>
    <p class="faint">${esc(pad.id)}</p></div>`;
  if (pad.mapping !== 'standard') {
    const down = pad.buttons.flatMap((b,i) => b.pressed ? [i] : []);
    return `<div class="device">${title}<div>${esc(t('device.raw'))}<br>${down.join(' · ')}</div></div>`;
  }
  return `<div class="device">${title}${padArt(pad, type)}</div>`;
}

export function monitor(host) {
  let last = '';
  const choose = selector();
  function poll() {
    if (!host.isConnected) return;
    if (!host.closest('[hidden]') && !document.hidden) {
      let pads;
      try { pads = [...navigator.getGamepads()].filter(p => p && p.connected); }
      catch { pads = null; }
      const active = choose(pads || []);
      const key = JSON.stringify([active, pads?.map(p => [p.index,p.id,p.mapping,
        p.mapping === 'standard' ? null : p.buttons.map(b => b.pressed)]) ?? null]);
      if (key !== last) {
        last = key;
        host.innerHTML = pads?.length ? pads.map(p => preview(p, p.index === active)).join('') :
          `<div class="device disconnected">
             <p class="dim">${esc(t(pads ? 'device.wait' : 'device.blocked'))}</p>
             <div aria-hidden="true">${padArt({buttons:[], axes:[]}, layout('Xbox'))}</div>
           </div>`;
      } else if (pads?.length) {
        pads.forEach((pad, i) => {
          if (pad.mapping === 'standard') paintInputs(host.children[i].querySelector('svg'), pad);
        });
      }
    }
    setTimeout(poll, 100);
  }
  poll();
}
