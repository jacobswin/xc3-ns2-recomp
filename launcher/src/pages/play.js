import { api, esc, icon, refreshIcons, toast, errText } from '../util.js';
import { getLang, t } from '../i18n.js';
import { layout } from './device.js';
import { statusText, stepTitle } from '../rusttext.js';

const hex = (c) => '0x' + (c >>> 0).toString(16).toUpperCase().padStart(8, '0');

function statusChip(s) {
  if (s.state === 'running') return `<span class="chip warn">${icon('loader-circle', 'spin')}${esc(t('play.running'))}</span>`;
  if (s.state === 'exited') {
    const code = s.code === null || s.code === undefined ? t('play.noExitCode') : t('play.codeWithHex', { code: s.code, hex: hex(s.code) });
    return s.crashed
      ? `<span class="chip danger">${icon('circle-alert')}${esc(t('play.crashed', { code }))}</span>`
      : `<span class="chip ok">${icon('circle-check')}${esc(t('play.exited', { code }))}</span>`;
  }
  return `<span class="chip">${esc(t('play.ready'))}</span>`;
}

/* The line a run ends with comes from play.rs in English; rusttext.js translates it. */
const statusMsg = (s) => statusText(s);

function reportHtml(s) {
  if (s.state !== 'exited') return '';
  const files = s.files.filter((f) => s.crashed || f.name === 'nxrt.log');
  return `
    <div class="card">
      <h2>${icon(s.crashed ? 'circle-alert' : 'file-text')}${esc(t(s.crashed ? 'play.reportCrashed' : 'play.reportClean'))}</h2>
      <p class="dim">${esc(statusMsg(s))}</p>
      ${files.length ? `<div class="row wrap" style="margin-top: var(--space-4)">${files
        .map((f) => `<button class="btn" data-open="${esc(f.name)}">${icon('file-text')}${esc(f.name)}${f.fresh && f.name !== 'nxrt.log' ? esc(t('play.fileNew')) : ''}</button>`)
        .join('')}</div>` : ''}
    </div>`;
}

function shortcut(page, glyph, label, value, detail) {
  return `<button class="card shortcut" data-shortcut="${page}">
    <span>${icon(glyph)}${esc(t(label))}${icon('chevron-right')}</span>
    <strong>${esc(value)}</strong><small>${esc(detail)}</small>
  </button>`;
}

function showDevice(card) {
  if (!card.isConnected) return;
  let device;
  try { device = [...navigator.getGamepads()].find(p => p?.connected); }
  catch { /* Device information may be unavailable to a webview. */ }
  const name = device ? layout(device.id).name : t('device.none');
  const title = card.querySelector('strong');
  if (title.textContent !== name) title.textContent = name;
  setTimeout(() => showDevice(card), 800);
}

export async function render(el, ctx) {
  const [cfg, ov, prefs] = await Promise.all([api('get_config'), api('get_overview'), api('read_settings').catch(() => null)]);
  const resolution = prefs?.game?.['am.resolution'] ?? (prefs ? '1920x1080' : t('common.notSet'));
  const upscaler = prefs?.game?.['dlss.upscaler'] ?? (prefs ? 'taau' : '');
  const algorithm = new Map([['taau','TAAU'], ['dlss','NVIDIA DLSS'], ['fsr3','AMD FSR 3'], ['auto',t('settings.upscaler.auto')]]).get(upscaler) || upscaler;
  const prompts = prefs?.controls?.['prompts.style'] || 'auto';
  const setup = ov.repo_ok ? await api('setup_status') : null;
  const report = cfg.dump_dir && ov.repo_ok ? await api('validate_dump', { path: cfg.dump_dir }) : null;
  const chosen = report && report.chosen;
  let status = await api('game_status');

  function draw() {
    const running = status.state === 'running';
    const problems = [];
    let upgradeNeeded = false;
    if (!ov.repo_ok) problems.push(t('play.problemRepo'));
    else if (!cfg.dump_dir) problems.push(t('play.problemNoDump'));
    else if (!chosen) problems.push(t('play.problemBadDump', { path: cfg.dump_dir, errors: report.errors.join(' ') }));
    else if (setup && setup.progress.state === 'running') problems.push(t('play.problemSetupRunning'));
    else if (setup && !setup.complete && setup.upgrade_needed) upgradeNeeded = true;
    else if (!setup || !setup.complete || ov.exe_exists === false) problems.push(t('play.problemSetupUnfinished'));
    const ready = problems.length === 0 && !upgradeNeeded;
    const state = ready ? 'play.ready' : upgradeNeeded ? 'play.upgradePending'
      : setup?.progress.state === 'running' ? 'nav.installing' : !cfg.dump_dir ? 'common.notStarted' : 'nav.incomplete';
    ctx.availability(state);
    const left = setup ? setup.steps.filter((x) => x.state !== 'done').map((x) => stepTitle(x)) : [];
    const upgradeReason = (setup && setup.upgrade_reason) || '';
    const upgradeBanner = upgradeNeeded
      ? `<div class="banner warn">${icon('circle-arrow-up')}<div>${esc(
          upgradeReason ? t('play.upgradeBannerWithReason', { reason: upgradeReason }) : t('play.upgradeBanner'),
        )}</div></div>`
      : '';

    el.innerHTML = `
      <div class="page home">
        <div class="hero game-hero play-hero">
          <div class="hero-status">
            ${ready || running || status.state === 'exited' ? statusChip(status) : `<span class="chip warn">${esc(t(state))}</span>`}
            <small>NS2 &nbsp; / &nbsp; v3.0.0</small>
          </div>
          <h1>Xenoblade Chronicles <em>3</em></h1>
          <div class="row wrap play-actions">
            ${upgradeNeeded && !running
              ? `<button class="btn primary big" id="finish-upgrade">${icon('hammer')}${esc(t('play.finishUpgrade'))}</button>`
              : `<button class="btn primary big" id="play" ${ready && !running ? '' : 'disabled'}>${icon('play')}${esc(t(running ? 'play.running' : 'play.title'))}</button>`}
            <button class="btn" data-shortcut="settings">${icon('monitor')}${esc(t('nav.graphics'))}</button>
            <button class="btn ${!ready && !upgradeNeeded ? 'primary' : ''}" id="to-setup" data-shortcut="setup">${icon('folder-open')}${esc(t('nav.install'))}</button>
          </div>
        </div>
        <div class="overview-cards">
          ${shortcut('setup','hard-drive','nav.install', t(state), ov.exe_exists ? t('common.built') : t('common.notBuiltYet'))}
          ${shortcut('controls','gamepad-2','nav.controls', t('device.none'),
            t('Button icons') + ' · ' + (prompts === 'auto' ? t('settings.upscaler.auto') : t(prompts)))}
          ${shortcut('settings','monitor','nav.graphics', resolution.replace('x',' × ') || t('settings.resolution.auto'), algorithm)}
        </div>
        ${problems.map((p) => `<div class="banner danger">${icon('circle-x')}<div>${esc(p)}</div></div>`).join('')}
        ${upgradeBanner}

        ${reportHtml(status)}

        <div class="card install-card">
          <h2>${icon('hard-drive')}${esc(t('play.install'))}</h2>
          <dl class="kv">
            <dt>${esc(t('play.gameFiles'))}</dt>
            <dd>${chosen ? `${esc(chosen.kind === 'base' ? t('common.baseGame') : t('common.folder'))}<div class="path">${esc(chosen.path)}</div>` : `<span class="faint">${esc(t('common.notSet'))}</span>`}</dd>
            <dt>${esc(t('play.dlc'))}</dt>
            <dd>${report && report.dlc && report.dlc.length ? `${esc(t(report.dlc.length === 1 ? 'play.dlcFound' : 'play.dlcFoundMany', { count: report.dlc.length }))}<div class="path">${esc(report.dlc_dir)}</div>` : `<span class="faint">${esc(t('play.dlcNone'))}</span>`}</dd>
            <dt>${esc(t('play.setup'))}</dt>
            <dd>${setup && setup.complete ? esc(t('common.complete')) : `<span class="faint">${esc(upgradeNeeded ? t('common.upgradeNeeded', { list: left.join(', ') }) : left.length ? t('common.todo', { list: left.join(', ') }) : t('common.notStarted'))}</span>`}</dd>
            <dt>${esc(t('play.exe'))}</dt>
            <dd>${ov.exe_exists ? esc(t('common.built')) : `<span class="faint">${esc(t('common.notBuiltYet'))}</span>`}<div class="path">${esc(ov.exe)}</div></dd>
            <dt>${esc(t('play.runFolder'))}</dt>
            <dd><span class="faint">${esc(t('play.runFolderContents'))}</span><div class="path">${esc(ov.game_dir)}</div></dd>
          </dl>
          <div class="row wrap" style="margin-top: var(--space-4)">
            <button class="btn" id="open-dir" ${ov.repo_ok ? '' : 'disabled'}>${icon('folder-open')}${esc(t('play.openRunFolder'))}</button>
          </div>
        </div>
        <p class="faint note">${esc(t('play.footer'))}</p>
      </div>`;
    refreshIcons();
    el.querySelector('#play')?.addEventListener('click', () => api('play', { menuLanguage: getLang() }).catch((e) => toast(errText(e), 'error')));
    el.querySelector('#finish-upgrade')?.addEventListener('click', () => ctx.go('setup'));
    el.querySelectorAll('[data-shortcut]').forEach(b => b.onclick = () => ctx.go(b.dataset.shortcut));
    showDevice(el.querySelector('[data-shortcut=controls]'));
    el.querySelector('#open-dir')?.addEventListener('click', () => api('open_game_dir').catch((e) => toast(errText(e), 'error')));
    el.querySelectorAll('[data-open]').forEach((b) =>
      b.addEventListener('click', () => api('open_game_file', { name: b.dataset.open }).catch((e) => toast(errText(e), 'error'))),
    );
  }

  ctx.onSetup(p => {
    if (p.state !== 'running' || setup?.progress.state !== 'running') ctx.go('play');
  });
  ctx.onStatus((s) => {
    status = s;
    draw();
  });
  draw();
}
