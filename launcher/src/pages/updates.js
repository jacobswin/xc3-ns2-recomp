// SPDX-License-Identifier: GPL-3.0-or-later
import { getVersion } from '@tauri-apps/api/app';
import { api, esc, errText, toast } from '../util.js';

let latest = null;
let message = 'Not checked yet.';
let busy = false;
let notify;
const pref = 'xc3.checkLauncher';
const enabled = () => localStorage.getItem(pref) !== 'off';

async function check(selected = null) {
  if (busy) return;
  busy = true;
  message = selected ? 'Downloading and verifying…' : 'Checking stable releases…';
  notify?.();
  try {
    latest = await api('launcher_update', {selected});
    message = latest ? 'Launcher '+latest+' is available.' : 'No newer stable launcher found.';
    if (latest && !selected) toast(message, 'ok');
  } catch(e) {
    latest = null;
    message = errText(e);
  } finally {
    busy = false;
    notify?.();
  }
}

export function autoCheck() {
  if (enabled() && /Windows/.test(navigator.userAgent)) void check();
}

export async function render(el) {
  const version = await getVersion();
  const page = document.createElement('div');
  page.className = 'page';
  el.replaceChildren(page);
  function draw() {
    if (!page.isConnected) return;
    page.innerHTML = `<div class="hero"><h1>Launcher updates</h1><p class="dim">Windows x64 · Stable channel</p></div>
      <div class="card">
        <h2>Installed version · ${esc(version)}</h2>
        <p role="status">${esc(message)}</p>
        <div class="row wrap">
          <button class="btn" id="check" ${busy?'disabled':''}>Check now</button>
          ${latest ? `<button class="btn primary" id="upgrade" ${busy?'disabled':''}>Download and restart</button>` : ''}
        </div>
        <label class="row"><input type="checkbox" id="auto" ${enabled()?'checked':''}> Check automatically on startup</label>
      </div>
      <div class="card"><h2>Before updating</h2>
        <p>Use PowerShell 7 and GitHub CLI signed in to an account with access to jacobswin/xc3-ns2-recomp. No access token is stored by the launcher.</p>
        <p>Only the signed launcher is replaced. The previous executable stays beside it as a .bak file. The runtime, settings, saves and game files stay in place.</p>
      </div>`;
    page.querySelector('#check').onclick = () => check();
    page.querySelector('#auto').onchange = e => localStorage.setItem(pref,e.target.checked?'on':'off');
    page.querySelector('#upgrade')?.addEventListener('click', () => {
      if (window.confirm('Install launcher '+latest+' and restart? Save any changes first.')) void check(latest);
    });
  }
  notify = draw;
  draw();
}
