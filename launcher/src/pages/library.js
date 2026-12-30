// SPDX-License-Identifier: GPL-3.0-or-later
import { api, esc, icon, toast, errText, refreshIcons } from '../util.js';

const run = (action, name, extra) => api('manage_library', {action, name, ...extra});
const button = (action,label,i='') => `<button class="btn" data-action="${action}" data-index="${i}">${label}</button>`;
const date = id => new Date(Number(id.split('-')[1].slice(0,13))).toLocaleString();
export async function render(el, ctx) {
  const type = ctx.section;
  const mods = type === 'mods';
  const advanced = type === 'advanced';
  const title = advanced ? 'Configuration files' : mods ? 'Mods' : 'Save data';
  const page = document.createElement('div');
  page.className = 'page';
  el.replaceChildren(page);
  let file = 'nxrt.ini', original = '', items = [];
  async function draw() {
    page.innerHTML = `<div class="hero"><h1>${title}</h1></div>`;
    if (advanced) {
      page.insertAdjacentHTML('beforeend', `<div class="row wrap">${['nxrt.ini','controls.ini'].map(n=>button(n,n)).join('')}</div>
        <p class="dim">Existing files only. A copy is saved in config-backups before each edit.</p>`);
      original = await run('read',file);
      page.insertAdjacentHTML('beforeend', `<div class="card"><h2>${file}</h2><textarea aria-label="${file}" spellcheck="false"></textarea>
        ${button('edit','Save file')}</div>`);
      page.querySelector('textarea').value = original;
      return;
    }
    page.insertAdjacentHTML('beforeend',mods ?
      `<p class="dim">Highest priority first. Import an unpacked v3.0.0 folder containing romfs. Changes take effect on launch. Run Setup again after changing code patches.</p>
       <div class="row wrap">${button('import_mod','Import folder')} ${button('refresh','Refresh')}</div>` :
      `<p class="dim">Local snapshots of the default save folder. Import adds a snapshot without changing the current save. Restoring preserves the previous folder. Manage custom save paths separately.</p>
       <div class="row wrap">${button('backup','Back up now')} ${button('import_save','Import folder')} ${button('refresh','Refresh')}</div>`);
    items = await run(mods ? 'mods' : 'backups');
    const rows = items.map((entry,i)=>{
      if (!mods) return `<div class="field"><span>${esc(date(entry))} · ${esc(entry.split('-')[0])}</span>${button('restore','Restore',i)}</div>`;
      const [name,on] = entry;
      return `<div class="field"><span class="name">${esc(name)} <small class="dim">${on?'Enabled':'Disabled'}</small></span><div class="row">
         ${i ? button('up',icon('chevron-up')+' Up',i):''}
         ${i < items.length-1 ? button('down',icon('chevron-down')+' Down',i):''}
         ${button(on?'disable':'enable',on?'Disable':'Enable',i)}</div></div>`;
    });
    page.insertAdjacentHTML('beforeend',`<div class="card">${rows.join('') || (mods?'No mods installed.':'No snapshots yet.')}</div>`);
    refreshIcons();
  }
  const fail = e => {
    page.querySelector('.danger')?.remove();
    page.insertAdjacentHTML('beforeend',`<div class="banner danger">${esc(errText(e))}</div>`);
  };
  page.onclick = async ev => {
    const b = ev.target.closest('[data-action]');
    if (!b || page.inert) return;
    page.inert = true;
    try {
      const {action,index} = b.dataset;
      const entry = items[index];
      if (action.endsWith('.ini')) file = action;
      else if (action === 'edit') {
        await run(action,file,{original,text:page.querySelector('textarea').value});
        toast('Configuration saved.', 'ok');
      } else if (action !== 'refresh') {
        if (action === 'restore' && !window.confirm('Restore '+date(entry)+'? The current folder will be kept as a separate snapshot.')) return;
        await run(action,mods ? entry?.[0] : entry);
      }
      await draw();
    } catch(e){fail(e)} finally {page.inert = false}
  };
  await draw().catch(fail);
}
