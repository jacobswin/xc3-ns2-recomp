// SPDX-License-Identifier: GPL-3.0-or-later
// Original SVG for the launcher's read-only hardware monitor. The indices
// below refer to the browser's standard physical layout, never padmap.
import { esc } from '../util.js';

const unit = v => Math.max(-1, Math.min(1, Number(v) || 0));
const travel = v => Math.round(14 * unit(v));
const pressure = button => Math.max(0, unit(button?.value ?? (button?.pressed ? 1 : 0)));
const triggerY = button => 48 - Math.round(38 * pressure(button));
const stickMotion = (axes, i) => `translate(${travel(axes[i])} ${travel(axes[i + 1])})`;

export function padArt(pad, {name, keys, symmetric}) {
  const id = 'pad-' + (Number.isInteger(pad.index) ? pad.index : 'sample');
  const paint = part => `url(#${id}-${part})`;
  const button = (i, body, transform = '') =>
    `<g data-button="${i}" class="pad-control${pad.buttons[i]?.pressed ? ' pressed' : ''}" transform="${transform}">${body}</g>`;
  const shoulder = (side) => {
    const x = side ? 469 : 171;
    const i = 6 + side;
    return `<g transform="translate(${x} 0)">
      ${button(i, `<rect class="surface" fill="${paint('edge')}" x="-33" y="8" width="66" height="47" rx="15"/>
        <rect data-pressure="${i}" x="-27" y="${triggerY(pad.buttons[i])}" width="54" height="${48 - triggerY(pad.buttons[i])}" rx="6" fill="#56c9fe" opacity=".55"/>
        <text y="36">${esc(keys[i])}</text>`)}
      ${button(i - 2, `<rect class="surface" fill="${paint('edge')}" x="-56" y="59" width="112" height="34" rx="14"/>
        <text y="80">${esc(keys[i - 2])}</text>`)}
    </g>`;
  };
  const stick = (i, x, y) => `<g transform="translate(${x} ${y})">
    <circle r="57" fill="${paint('edge')}" stroke="#52647a" stroke-width="2"/>
    <circle r="52" fill="#080d14" stroke="#0f1722" stroke-width="3"/>
    <g data-stick="${i}" transform="${stickMotion(pad.axes, i)}">
      ${button(10 + i/2, `<circle r="43" cy="4" fill="#03070b" opacity=".83"/>
        <circle class="surface" r="41" fill="${paint('cap')}" stroke-width="2.5"/>
        <circle r="34" stroke="#8595aa" stroke-width="2" stroke-dasharray="1 4" opacity=".75" fill="none"/>
        <circle r="29" stroke="#0d1622" fill="${paint('socket')}" opacity=".83"/>`)}
    </g>
  </g>`;
  const arrows = (x, y) => `<g transform="translate(${x} ${y})">
    <circle r="53" fill="#0a1018" stroke="#354558" stroke-width="2"/>
    ${[0,180,-90,90].map((angle, i) => button(12 + i,
      `<path class="surface" d="M-14 -15V-39Q-14 -45 -8 -45H8Q14 -45 14 -39V-15L0 -2Z" fill="${paint('edge')}"/>
       <path d="M-6 -30 0 -36 6 -30" stroke="#afbbcb" stroke-width="2.5" fill="none"/>`, `rotate(${angle})`)).join('')}
    <circle r="14" fill="#263649"/>
  </g>`;
  const colors = symmetric ? ['#72b7ff','#ff8196','#f3a2cb','#65e3c2'] :
    name === 'Xbox' ? ['#85dd92','#ff747b','#61b4ff','#ffd275'] : Array(4).fill('#f1f5fc');
  const face = [[472,226],[517,181],[427,181],[472,136]].map(([x,y],i) =>
    button(i, `<circle cy="2" r="25" fill="#090e15"/>
      <circle class="surface" r="22" fill="${paint('cap')}"/>
      <text y="8" font-size="24" fill="${colors[i]}">${esc(keys[i])}</text>`, `translate(${x} ${y})`)).join('');
  return `<svg class="pad-art" viewBox="0 0 640 420" role="img" aria-label="${esc(name)}" xmlns="http://www.w3.org/2000/svg"
       text-anchor="middle" font-weight="650" font-size="16" fill="#d7e4f3" stroke-linejoin="round" stroke-linecap="round">
    <defs>
      <linearGradient id="${id}-shell" x2="0" y2="1">
        <stop stop-color="#465a72"/><stop offset=".09" stop-color="#2a394b"/><stop offset=".64" stop-color="#1c2735"/><stop offset="1" stop-color="#0e141d"/>
      </linearGradient>
      <linearGradient id="${id}-edge" x2="0" y2="1"><stop stop-color="#39495e"/><stop offset="1" stop-color="#141b28"/></linearGradient>
      <radialGradient id="${id}-cap" cy="23%" r="78%"><stop stop-color="#394a5f"/><stop offset="1" stop-color="#101823"/></radialGradient>
      <radialGradient id="${id}-socket" cy="88%" r="75%"><stop stop-color="#35495f"/><stop offset="1" stop-color="#0f1723"/></radialGradient>
      <pattern id="${id}-mesh" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#9dadc0" opacity=".15"/></pattern>
    </defs>
    ${shoulder(0)}${shoulder(1)}
    <path d="M173 89Q320 100 467 89C532 82 565 145 587 223Q628 371 592 396C550 427 504 366 470 325Q457 319 432 322H208Q183 319 170 325C136 366 90 427 48 396Q12 371 53 223C75 145 108 82 173 89Z"
      fill="${paint('shell')}" stroke="#536277" stroke-width="2"/>
    <path fill="${paint('mesh')}" d="M70 192Q24 342 49 380Q75 410 119 359L168 301Q90 271 70 192M570 192Q616 342 591 380Q565 410 521 359L472 301Q550 271 570 192"/>
    ${symmetric ? `<rect x="235" y="110" width="170" height="58" rx="10" fill="${paint('edge')}" stroke="#7893b6" stroke-width="2"/>` : ''}
    ${button(16, `<circle class="surface" r="20" fill="${paint('cap')}"/>
      <path d="M-9 0H9M0 -9V9" stroke="#c5ddf7" stroke-width="3"/>`, `translate(320 ${symmetric ? 207 : 136})`)}
    ${button(8, `<circle class="surface" r="16" fill="${paint('edge')}"/><path d="M-6 0H6" stroke="#d8e7fa" stroke-width="2.5"/>`, 'translate(266 190)')}
    ${button(9, `<circle class="surface" r="16" fill="${paint('edge')}"/><path d="M-6 -4H6M-6 0H6M-6 4H6" stroke="#d8e7fa" stroke-width="2"/>`, 'translate(374 190)')}
    ${stick(0, symmetric ? 235 : 166, symmetric ? 266 : 171)}
    ${stick(2,405,266)}${arrows(symmetric ? 166 : 236, symmetric ? 171 : 266)}
    ${face}
  </svg>`;
}

// Retain the SVG across samples. Replacing the device tree on every stick
// movement is expensive in WebView2 and interrupts assistive technology.
export function paintInputs(svg, pad) {
  function set(el, attr, value) {
    if (el.getAttribute(attr) !== String(value)) el.setAttribute(attr, value);
  }
  for (const key of svg.querySelectorAll('[data-button]')) {
    key.classList.toggle('pressed', !!pad.buttons[key.dataset.button]?.pressed);
  }
  for (const sensor of svg.querySelectorAll('[data-pressure]')) {
    const y = triggerY(pad.buttons[sensor.dataset.pressure]);
    set(sensor, 'y', y);
    set(sensor, 'height', 48 - y);
  }
  for (const stick of svg.querySelectorAll('[data-stick]')) {
    set(stick, 'transform', stickMotion(pad.axes, Number(stick.dataset.stick)));
  }
}
