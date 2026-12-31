// SPDX-License-Identifier: GPL-3.0-or-later
// WebView2 sees the exposed device, which may be virtualized by Steam Input.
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
  const {name, symmetric, keys} = layout(pad.id);
  const title = `<div><strong>${name}</strong> ${active ? '<span class="chip ok">'+esc(t('device.active'))+'</span>' : ''}
    <p class="dim" style="overflow-wrap:anywhere">${esc(pad.id)}</p></div>`;
  if (pad.mapping !== 'standard') {
    const down = pad.buttons.flatMap((b,i) => b.pressed ? [i] : []);
    return `<div class="field">${title}<div>${esc(t('device.raw'))}<br>${down.join(' · ')}</div></div>`;
  }
  const color = i => pad.buttons[i]?.pressed ? '#ff8293' : '#adf9ec';
  const stick = (i,x,y) => {
    const axis = n => Math.round(6*(pad.axes[n]||0));
    return `<circle cx="${x}" cy="${y}" r="16" fill="#071422"/><circle cx="${x+axis(i)}" cy="${y+axis(i+1)}" r="10" fill="${color(10+i/2)}"/>`;
  };
  const label = (i,x,y,txt) => `<text x="${x}" y="${y}" fill="${color(i)}">${txt}</text>`;
  const dx = symmetric ? 42 : 78, dy = symmetric ? 70 : 103;
  return `<div class="field">${title}
    <svg viewBox="0 0 260 154" width="290" style="max-width:100%" role="img" aria-label="${name}"
      font-size="15" font-weight="bold" text-anchor="middle">
      <path fill="#30495e" d="M5 130 Q3 34 46 34 H214 Q257 34 255 130 Q252 160 225 140 L194 117 H66 L35 140 Q8 160 5 130"/>
      ${symmetric ? '<rect x="95" y="42" width="70" height="34" rx="6" fill="#122437"/>' : ''}
      ${stick(0,symmetric?86:45,symmetric?102:68)}${stick(2,174,102)}
      ${keys.map((key,i)=>label(i,[213,233,193,213,48,212,48,212][i],[94,74,74,54,31,31,14,14][i],key)).join('')}
      ${label(8,81,54,'−')}${label(9,179,54,'+')}
      ${label(12,dx,dy-9,'▲')}${label(13,dx,dy+17,'▼')}
      ${label(14,dx-14,dy+4,'◀')}${label(15,dx+14,dy+4,'▶')}
    </svg></div>`;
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
      const html = pads?.map(p => preview(p, p.index === active)).join('') ||
        `<p class="dim">${esc(t(pads ? 'device.wait' : 'device.blocked'))}</p>`;
      if (last !== html) host.innerHTML = last = html;
    }
    setTimeout(poll,100);
  }
  poll();
}
