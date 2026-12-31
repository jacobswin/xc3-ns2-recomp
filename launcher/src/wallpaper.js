// SPDX-License-Identifier: GPL-3.0-or-later
import {api, esc, icon, toast} from './util.js';
import {t} from './i18n.js';

const prefix = 'data:image/jpeg;base64,';
let busy = false;
let canReset = false;

function updateControls() {
  const choose = document.getElementById('art-choose');
  if (!choose) return;
  choose.disabled = busy;
  document.getElementById('art-reset').disabled = busy || !canReset;
}

function display(jpeg) {
  const style = document.documentElement.style;
  if (jpeg) style.setProperty('--art', 'url("' + prefix + jpeg + '")');
  else style.removeProperty('--art');
  document.documentElement.classList.toggle('has-wallpaper', !!jpeg);
  canReset = !!jpeg;
  updateControls();
}

export async function loadWallpaper() {
  try {
    const jpeg = await api('load_wallpaper');
    if (!jpeg) return;
    if (!/^[/]9j[/][A-Za-z0-9+/]*={0,2}$/.test(jpeg)) throw new Error();
    const image = new Image();
    image.src = prefix + jpeg;
    await image.decode();
    display(jpeg);
  } catch {
    // The CSS fallback stays visible even if storage or decoding fails.
    canReset = true;
    toast(t('art.fallback'), 'error');
  }
}

// Never send a user path, metadata, remote reference or an untrusted file to Rust.
async function normalize(file) {
  if (!file.size || file.size > 16 * 1024 * 1024) throw new Error();
  const header = new Uint8Array(await file.slice(0,12).arrayBuffer());
  const matches = (at, bytes) => bytes.every((b,i) => header[at+i] === b);
  const isRaster = matches(0,[255,216,255]) || matches(0,[137,80,78,71,13,10,26,10]) ||
    (matches(0,[82,73,70,70]) && matches(8,[87,69,66,80]));
  if (!isRaster) throw new Error();
  const image = await createImageBitmap(file);
  try {
    const {width, height} = image;
    if (!width || !height || width * height > 40000000) throw new Error();
    const factor = Math.min(1, 2048 / Math.max(width,height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1,Math.round(width * factor));
    canvas.height = Math.max(1,Math.round(height * factor));
    const ctx = canvas.getContext('2d', {alpha:false});
    ctx.fillStyle = '#0c1520';
    ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(image,0,0,canvas.width,canvas.height);
    const url = canvas.toDataURL('image/jpeg', 0.9);
    if (!url.startsWith(prefix)) throw new Error();
    return url.slice(prefix.length);
  } finally {
    image.close();
  }
}

async function change(file) {
  if (busy) return;
  busy = true;
  updateControls();
  try {
    let jpeg = null;
    if (file) {
      try { jpeg = await normalize(file); }
      catch { toast(t('art.invalid'), 'error'); return; }
    }
    await api('save_wallpaper', {jpeg});
    display(jpeg);
    toast(t(jpeg ? 'art.saved' : 'art.restored'));
  } catch {
    toast(t('art.failed'), 'error');
  } finally {
    busy = false;
    updateControls();
  }
}

export function wallpaperField() {
  return `<div class="field art-field">
    <div class="art-preview" role="img" aria-label="${esc(t('art.title'))}"></div>
    <div class="stack">
      <div class="name">${esc(t('art.title'))}<span class="hint">${esc(t('art.hint'))}</span></div>
      <input hidden type="file" id="art-file" accept="image/jpeg,image/png,image/webp">
      <div class="row wrap">
        <button class="btn" id="art-choose">${icon('image')}${esc(t('art.choose'))}</button>
        <button class="btn quiet" id="art-reset">${icon('rotate-cw')}${esc(t('art.reset'))}</button>
      </div>
    </div>
  </div>`;
}

export function bindWallpaper(el) {
  const input = el.querySelector('#art-file');
  el.querySelector('#art-choose').onclick = () => input.click();
  el.querySelector('#art-reset').onclick = () => change(null);
  input.onchange = () => {
    const file = input.files?.[0];
    input.value = '';
    if (file) change(file);
  };
  updateControls();
}
