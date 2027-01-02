// SPDX-License-Identifier: GPL-3.0-or-later
import { t, getLang } from '../i18n.js';
import { api, esc, icon, toast, errText, refreshIcons } from '../util.js';

const label = key => esc(t('library.' + key));
const run = (action, name, extra) => api('manage_library', {action, name, ...extra});
const button = (action,label,i='') => `<button class="btn" data-action="${action}" data-index="${i}">${label}</button>`;
const date = id => {
  const time = new Date(Number(id.split('-')[1].slice(0,13)));
  try { return time.toLocaleString(getLang().replaceAll('_','-')); }
  catch { return time.toLocaleString('en'); }
};
export async function render(el, ctx) {
  const type = ctx.section;
  const mods = type === 'mods';
  const advanced = type === 'advanced';
  const title = advanced ? esc(t('nav.diagnostics')) : esc(t(mods ? 'Mods' : 'Save data'));
  const page = document.createElement('div');
  page.className = 'page library-page';
  el.replaceChildren(page);
  let file = 'nxrt.ini', original = '', items = [];
  async function draw() {
    page.innerHTML = `<div class="hero"><h1>${title}</h1></div>`;
    if (advanced) {
      page.insertAdjacentHTML('beforeend', `<div class="card stack">
        <h2>${icon('file-text')}${esc(t('setup.log'))}</h2>
        <div class="row wrap">
          ${button('open_setup_log', icon('file-text') + 'setup.log')}
          ${button('open_game_file', icon('file-text') + 'nxrt.log')}
          ${button('open_game_dir', icon('folder-open') + esc(t('play.openRunFolder')))}
        </div>
      </div>
      <h2>${label('config')}</h2>
      <div class="row wrap tabs">${['nxrt.ini','controls.ini'].map(n=>button(n,n)).join('')}</div>
      <p class="dim">${label("editHint")}</p>`);
      page.querySelector(`[data-action="${file}"]`).classList.add('primary');
      refreshIcons();
      original = await run('read',file);
      page.insertAdjacentHTML('beforeend', `<div class="card"><h2>${file}</h2><textarea aria-label="${file}" spellcheck="false"></textarea>
        ${button('edit',label('save'))}</div>`);
      page.querySelector('textarea').value = original;
      return;
    }
    page.insertAdjacentHTML('beforeend',mods ?
      `<p class="dim">${label("modsHint")}</p>
       <div class="row wrap">${button('import_mod',icon('folder-open') + label('import'))} ${button('overlaps',label('scan'))} ${button('refresh',label('refresh'))}</div>` :
      `<p class="dim">${label("savesHint")}</p>
       <div class="row wrap">${button('backup',icon('save') + label('backup'))} ${button('import_save',label('import'))} ${button('refresh',label('refresh'))}</div>`);
    page.querySelector('[data-action]').classList.add('primary');
    items = await run(mods ? 'mods' : 'backups');
    const rows = items.map((entry,i)=>{
      if (!mods) return `<div class="field"><span>${esc(date(entry))} · ${label(entry.startsWith('import-') ? 'imported' : entry.split('-')[0])}</span>${button('restore',label('restore'),i)}</div>`;
      const [name,on] = entry;
      return `<div class="field"><span class="name">${esc(name)} <small class="dim">${on?label('enabled'):label('disabled')}</small></span><div class="row wrap">
         ${i ? button('up',icon('chevron-up')+label('up'),i):''}
         ${i < items.length-1 ? button('down',icon('chevron-down')+label('down'),i):''}
         ${button(on?'disable':'enable',on?label('disable'):label('enable'),i)}</div></div>`;
    });
    page.insertAdjacentHTML('beforeend',`<div class="card">${rows.join('') || (mods?label('emptyMods'):label('emptySaves'))}</div>`);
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
      if (advanced && ['open_game_dir','open_setup_log','open_game_file'].includes(action)) {
        await api(action, action === 'open_game_file' ? {name:'nxrt.log'} : undefined);
        return;
      }
      if (action === 'overlaps') {
        page.querySelector('#overlaps')?.remove();
        const {count, examples} = await run('overlaps');
        const rows = examples.map(([path, winner, other]) =>
          `<li><code>${esc(path)}</code> · ${esc(t('library.priority', {winner, other}))}</li>`).join('');
        page.querySelector('.row').insertAdjacentHTML('afterend',
          `<div class="card" id="overlaps" role="status" style="overflow-wrap:anywhere">
            <strong>${esc(t('library.result', {count}))}</strong>
            ${count ? `<p class="dim">${label('limit')}</p><ol>${rows}</ol>` : ''}
          </div>`);
        return;
      }
      if (action.endsWith('.ini')) file = action;
      else if (action === 'edit') {
        await run(action,file,{original,text:page.querySelector('textarea').value});
        toast(t('library.saved'), 'ok');
      } else if (action !== 'refresh') {
        if (action === 'restore' && !window.confirm(t('library.confirm', {date: date(entry)}))) return;
        await run(action,mods ? entry?.[0] : entry);
      }
      await draw();
    } catch(e){fail(e)} finally {page.inert = false}
  };
  await draw().catch(fail);
}
