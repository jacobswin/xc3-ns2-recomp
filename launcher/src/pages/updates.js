// SPDX-License-Identifier: GPL-3.0-or-later
import { t, getLang } from '../i18n.js';
import { getVersion } from '@tauri-apps/api/app';
import { api, esc, errText, toast } from '../util.js';
import { portableText, reportRows } from './portable-updates-text.js';

let latest = null;
let state = 'idle';
let failure = '';
const message = () => failure || t('update.' + state, {version: latest});
let busy = false;
let notify;
let plan = null;
let archiveView = null;
let portableMessage = '';
const pref = 'xc3.checkLauncher';
const enabled = () => localStorage.getItem(pref) !== 'off';

const autoPortable = 'xc3.portableDownload';
const downloadEnabled = () => localStorage.getItem(autoPortable) === 'on';
let transferring = false;
let cancelling = false;
let transfer = null;
let paintProgress;

export function downloadProgress(event) {
  if (!transferring) return;
  transfer = event;
  paintProgress?.();
}

async function download() {
  if (busy || !latest) return;
  busy = transferring = true;
  cancelling = false;
  transfer = plan = archiveView = null;
  portableMessage = '';
  notify?.();
  try {
    plan = await api('portable_download', {selected:latest});
    const text = portableText(getLang());
    portableMessage = plan.cached ? text.cached : text.ready;
    toast(portableMessage, 'ok');
  } catch(e) {
    portableMessage = errText(e);
  } finally {
    busy = transferring = cancelling = false;
    notify?.();
  }
}

async function cancelDownload() {
  if (!transferring || cancelling) return;
  cancelling = true;
  notify?.();
  try { await api('portable_cancel_download'); }
  catch(e) {
    cancelling = false;
    portableMessage = errText(e);
    notify?.();
  }
}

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

async function portablePreview(rollback) {
  if (busy) return;
  busy = true;
  plan = null;
  archiveView = null;
  portableMessage = portableText(getLang()).loading;
  notify?.();
  try {
    plan = await api('portable_preview', {rollback});
    portableMessage = '';
  } catch(e) {
    portableMessage = errText(e);
  } finally {
    busy = false;
    notify?.();
  }
}

async function portableHandoff() {
  if (busy || !plan || !plan.report?.changes?.length || (!plan.rollback && plan.report.transaction_pending)) return;
  const text = portableText(getLang());
  if (!window.confirm(text.confirmation)) return;
  const rollback = Boolean(plan.rollback);
  busy = true;
  portableMessage = text.loading;
  notify?.();
  try {
    await api('portable_handoff', {rollback});
    plan = null;
    portableMessage = text.handoff;
  } catch(e) {
    plan = null; // A rejected/consumed backend plan needs a fresh preview.
    portableMessage = errText(e);
  } finally {
    busy = false;
    notify?.();
  }
}


async function archivePreview() {
  if (busy) return;
  busy = true;
  plan = null;
  archiveView = null;
  portableMessage = portableText(getLang()).loading;
  notify?.();
  try {
    archiveView = await api('portable_archive_preview');
    portableMessage = '';
  } catch(e) {
    portableMessage = errText(e);
  } finally {
    busy = false;
    notify?.();
  }
}

async function archiveConfirm() {
  if (busy || !archiveView?.can_archive) return;
  const text = portableText(getLang());
  if (!window.confirm(text.archiveQuestion)) return;
  busy = true;
  portableMessage = text.loading;
  notify?.();
  try {
    const result = await api('portable_archive_confirm');
    plan = null;
    archiveView = null;
    portableMessage = text.archiveDone(result.archived);
  } catch(e) {
    archiveView = null;
    portableMessage = errText(e);
  } finally {
    busy = false;
    notify?.();
  }
}


function portableCard() {
  const text = portableText(getLang());
  const report = plan?.report;
  const {rows,total} = reportRows(plan);
  const disabled = busy ? 'disabled' : '';
  const blocked = Boolean(report?.transaction_pending && !plan?.rollback);
  const list = rows.map(r => '<li><strong>' + esc(r.action) + '</strong> <code>' + esc(r.name) + '</code></li>').join('');
  const summary = report ? (
    '<div class="update-foot">' +
      (plan.rollback ? '<p>' + esc(text.rollbackNote) + '</p>' :
        '<p><strong>' + esc(report.old) + ' → ' + esc(report.new) + '</strong></p>' +
        '<p>' + esc(plan.bundle) + '</p><p>SHA-256: <code style="overflow-wrap:anywhere">' + esc(plan.sha256) + '</code></p>') +
      '<p><strong>' + esc(text.counts(report.added, report.replaced, report.removed)) + '</strong></p>' +
      '<p>' + esc(text.preserved) + '</p>' +
      (!plan.rollback ? '<p><strong>' + esc(text.snapshotNote) + '</strong></p>' : '') +
      (!plan.rollback && report.potential_rebuild?.length ? '<p>' + esc(text.potential) + ' ' + esc(report.potential_rebuild.join(', ')) + '</p>' : '') +
      (total ? '<details><summary>' + esc(text.list(rows.length,total)) + '</summary><ul style="overflow-wrap:anywhere;max-height:18em;overflow:auto">' + list + '</ul></details>' +
        (blocked ? '<p role="status">' + esc(text.archiveBlocked) + '</p>' : '<button class="btn primary" id="portable-confirm" ' + disabled + '>' + esc(plan.rollback ? text.undo : text.apply) + '</button>') :
        '<p>' + esc(text.none) + '</p>') + '</div>'
  ) : '';
  const archiveSummary = archiveView ? (
    '<div class="update-foot"><p role="status">' + esc(text.archiveStates[archiveView.state] || archiveView.state) + '</p>' +
    (archiveView.entries !== undefined ? '<p>Managed files / 受管文件: ' + esc(archiveView.entries) + '</p>' : '') +
    (archiveView.can_archive ? '<button class="btn primary" id="portable-archive-confirm" ' + disabled + '>' + esc(text.archiveConfirm) + '</button>' : '') +
    '</div>'
  ) : '';

  return '<div class="card"><h2>' + esc(text.title) + '</h2><p>' + esc(text.note) + '</p>' +
    '<div class="row wrap"><button class="btn" id="portable-preview" ' + disabled + '>' + esc(text.choose) + '</button>' +
    '<button class="btn" id="portable-rollback" ' + disabled + '>' + esc(text.rollback) + '</button>' +
    '<button class="btn" id="portable-archive" ' + disabled + '>' + esc(text.archive) + '</button></div>' +
    (portableMessage ? '<p role="status">' + esc(portableMessage) + '</p>' : '') +
    summary + archiveSummary + '<p class="dim">' + esc(text.caveat) + '</p><p class="dim">' + esc(text.pending) + '</p></div>';
}

export async function autoCheck(isolated = false) {
  if (!/Windows/.test(navigator.userAgent) || (isolated ? !downloadEnabled() : !enabled())) return;
  await check();
  if (isolated && latest && downloadEnabled()) await download();
}

export async function render(el, { isolated = false } = {}) {
  const version = await getVersion();
  const page = document.createElement('div');
  page.className = 'page';
  el.replaceChildren(page);
  const text = portableText(getLang());
  paintProgress = () => {
    if (!page.isConnected || !transferring) return;
    const meter = page.querySelector('#portable-meter');
    const status = page.querySelector('#portable-status');
    if (!meter || !status) return;
    const fraction = transfer?.total ? Math.min(1, transfer.received / transfer.total) : null;
    if (fraction === null) meter.removeAttribute('value');
    else meter.value = fraction;
    const mib = n => (n / 1048576).toFixed(1);
    status.textContent = transfer?.verifying ? text.loading : !transfer?.total ? t('update.download') :
      Math.floor(fraction * 100) + '% · ' + mib(transfer.received) + ' / ' + mib(transfer.total) + ' MiB';
  };
  function draw() {
    if (!page.isConnected) return;
    page.innerHTML = `<div class="hero"><h1>${esc(t('update.title'))}</h1><p class="dim">${esc(t('update.channel'))}</p></div>
      <div class="card stack">
        <h2>${esc(t('update.version'))} · ${esc(version)}</h2>
        <p role="status">${esc(message())}</p>
        <div class="row wrap">
          <button class="btn ${latest ? '' : 'primary'}" id="check" ${busy?'disabled':''}>${esc(t('update.check'))}</button>
          ${latest && isolated ? `<button class="btn primary" id="portable-download" ${busy?'disabled':''}>${esc(text.download)} · v${esc(latest)}</button>
            <button class="btn" id="release" ${busy?'disabled':''}>GitHub · v${esc(latest)} ↗</button>` : ''}
          ${latest && !isolated ? `<button class="btn primary" id="upgrade" ${busy?'disabled':''}>${esc(t('update.restart'))}</button>` : ''}
        </div>
        ${isolated ? `<label class="row"><input type="checkbox" id="auto-portable" ${downloadEnabled()?'checked':''}> ${esc(text.auto)}</label>
          ${transferring ? `<div class="row wrap"><progress id="portable-meter" max="1" aria-label="${esc(text.download)}"></progress>
            <span id="portable-status" role="status"></span>
            <button class="btn" id="cancel-download" ${cancelling?'disabled':''}>${esc(text.cancel)}</button></div>` : ''}` : `<label class="row"><input type="checkbox" id="auto" ${enabled()?'checked':''}> ${esc(t('update.auto'))}</label>`}
      </div>
      ${isolated ? portableCard() : `<div class="card stack"><h2>${esc(t('update.before'))}</h2>
        <p>${esc(t('update.requirements'))}</p><p>${esc(t('update.scope'))}</p></div>`}`;
    paintProgress();
    page.querySelector('#auto-portable')?.addEventListener('change', e => localStorage.setItem(autoPortable,e.target.checked?'on':'off'));
    page.querySelector('#portable-download')?.addEventListener('click', () => void download());
    page.querySelector('#cancel-download')?.addEventListener('click', () => void cancelDownload());
    page.querySelector('#check').onclick = () => check();
    page.querySelector('#auto')?.addEventListener('change', e => localStorage.setItem(pref,e.target.checked?'on':'off'));
    page.querySelector('#release')?.addEventListener('click', async () => {
      try { await api('open_stable_release'); }
      catch(e) { failure = errText(e); draw(); }
    });
    page.querySelector('#upgrade')?.addEventListener('click', () => {
      if (window.confirm(t('update.confirm', {version: latest}))) void check(latest);
    });
    page.querySelector('#portable-preview')?.addEventListener('click', () => void portablePreview(false));
    page.querySelector('#portable-rollback')?.addEventListener('click', () => void portablePreview(true));
    page.querySelector('#portable-confirm')?.addEventListener('click', () => void portableHandoff());
    page.querySelector('#portable-archive')?.addEventListener('click', () => void archivePreview());
    page.querySelector('#portable-archive-confirm')?.addEventListener('click', () => void archiveConfirm());
  }
  notify = draw;
  draw();
}
