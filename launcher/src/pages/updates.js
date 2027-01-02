// SPDX-License-Identifier: GPL-3.0-or-later
import { t } from '../i18n.js';
import { getVersion } from '@tauri-apps/api/app';
import { api, esc, errText, toast } from '../util.js';

let latest = null;
let state = 'idle';
let failure = '';
const message = () => failure || t('update.' + state, {version: latest});
let busy = false;
let notify;
const pref = 'xc3.checkLauncher';
const enabled = () => localStorage.getItem(pref) !== 'off';

async function check(selected = null) {
  if (busy) return;
  busy = true;
  failure = '';
  state = selected ? 'download' : 'checking';
  notify?.();
  try {
    latest = await api('launcher_update', {selected});
    state = latest ? 'available' : 'current';
    if (latest && !selected) toast(message(), 'ok');
  } catch(e) {
    latest = null;
    failure = errText(e);
  } finally {
    busy = false;
    notify?.();
  }
}

export function autoCheck() {
  if (enabled() && /Windows/.test(navigator.userAgent)) void check();
}

export async function render(el, { isolated = false } = {}) {
  const version = await getVersion();
  const page = document.createElement('div');
  page.className = 'page';
  el.replaceChildren(page);
  function draw() {
    if (!page.isConnected) return;
    page.innerHTML = `<div class="hero"><h1>${esc(t('update.title'))}</h1><p class="dim">${esc(t('update.channel'))}</p></div>
      <div class="card stack">
        <h2>${esc(t('update.version'))} · ${esc(version)}</h2>
        <p role="status">${esc(message())}</p>
        <div class="row wrap">
          <button class="btn ${latest ? '' : 'primary'}" id="check" ${busy?'disabled':''}>${esc(t('update.check'))}</button>
          ${latest && isolated ? `<button class="btn primary" id="release" ${busy?'disabled':''}>GitHub · v${esc(latest)} ↗</button>` : ''}
          ${latest && !isolated ? `<button class="btn primary" id="upgrade" ${busy?'disabled':''}>${esc(t('update.restart'))}</button>` : ''}
        </div>
        ${isolated ? '' : `<label class="row"><input type="checkbox" id="auto" ${enabled()?'checked':''}> ${esc(t('update.auto'))}</label>`}
      </div>
      <div class="card stack"><h2>${esc(t('update.before'))}</h2>
        ${isolated ? `<p>${esc(t('update.portable'))}</p>` :
          `<p>${esc(t('update.requirements'))}</p><p>${esc(t('update.scope'))}</p>`}
      </div>`;
    page.querySelector('#check').onclick = () => check();
    page.querySelector('#auto')?.addEventListener('change', e => localStorage.setItem(pref,e.target.checked?'on':'off'));
    page.querySelector('#release')?.addEventListener('click', async () => {
      try { await api('open_stable_release'); }
      catch(e) { failure = errText(e); draw(); }
    });
    page.querySelector('#upgrade')?.addEventListener('click', () => {
      if (window.confirm(t('update.confirm', {version: latest}))) void check(latest);
    });
  }
  notify = draw;
  draw();
}
