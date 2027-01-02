import './theme.css';
import appIcon from "../src-tauri/icons/128x128@2x.png";
import { version } from '../package.json';
import {loadWallpaper} from './wallpaper.js';
import { startNavigation } from './pad-navigation.js';
import './layout.css';
import './components.css';
import './workspace.css';
import { listen } from '@tauri-apps/api/event';
import { api, esc, icon, refreshIcons, errText, toast } from './util.js';
import { t, initLang } from './i18n.js';
import * as play from './pages/play.js';
import * as settings from './pages/settings.js';
import * as setup from './pages/setup.js';
import * as library from './pages/library.js';
import * as updates from './pages/updates.js';
import * as about from './pages/about.js';
import { diagnostics } from './diagnostic-report.js';

const PAGES = {
  play: { mod: play, key: 'nav.home', icon: 'house' },
  setup: { mod: setup, key: 'nav.install', icon: 'download' },
  settings: { mod: settings, key: 'nav.graphics', icon: 'monitor' },
  performance: { mod: settings, key: 'nav.performance', icon: 'gauge' },
  controls: { mod: settings, key: 'nav.controls', icon: 'gamepad-2' },
  audio: { mod: settings, key: 'settings.sec.sound', icon: 'volume-2' },
  language: { mod: settings, key: 'nav.language', icon: 'languages' },
  mods: { mod: library, key: 'Mods', icon: 'package' },
  backups: { mod: library, key: 'Save data', icon: 'save' },
  updates: { mod: updates, key: 'Updates', icon: 'refresh-cw' },
  preferences: { mod: settings, key: 'settings.sec.launcher', icon: 'settings' },
  advanced: { mod: library, key: 'nav.diagnostics', icon: 'terminal' },
  about: { mod: about, key: 'nav.about', icon: 'info' },
};

const nav = document.getElementById('nav');
// The launcher's own configuration (boot() fills it in).
let cfg = { dump_dir: '' };
const view = document.getElementById('view');
let current = null;
let gameRunning = false;
let menuPreference = 'auto', menuPreferenceEpoch = 0;
async function refreshMenuPreference() {
  const revision = ++menuPreferenceEpoch;
  try {
    const data = await api('read_settings');
    if (revision === menuPreferenceEpoch) menuPreference = data.controls?.['prompts.menu_confirm'] ?? 'auto';
  } catch { /* Keep the last preference on a transient read error. */ }
}
let statusHandler = null;
let setupHandler = null;
let logHandler = null;
let editor = null;
let availability = 'common.notStarted';

function updateStatus() {
  const badge = nav.querySelector('#install-state');
  if (!badge) return;
  badge.dataset.state = gameRunning ? 'running' : availability === 'play.ready' ? 'ready' : 'pending';
  badge.textContent = t(gameRunning ? 'play.running' : availability);
}

const ctx = {
  go,
  /** Repaints the surrounding chrome only: window title, nav labels, language attribute. The open page keeps its state. */
  shell() { drawShell(); },
  /** Repaints the chrome and renders the open page again from disk. */
  redraw() { redrawForLang(); },
};

function drawNav() {
  const offset = nav.scrollTop;
  nav.innerHTML =
    `<div class="brand">
      <img class="app-symbol" src="${appIcon}" alt="" />
      <div class="name"><strong>XC3 Recomp</strong><small>NS2 · v3.0.0</small></div>
    </div>` +
    Object.entries(PAGES)
      .map(([id, p]) => `<button class="nav-item ${id === current ? 'active' : ''}" aria-current="${id === current ? 'page' : 'false'}" title="${esc(t(p.key))}" aria-label="${esc(t(p.key))}" data-page="${id}">${icon(p.icon)}<span class="label">${esc(t(p.key))}</span></button>`)
      .join('') +
    `<footer class="install-state"><div id="install-state" role="status"></div>
      ${__XC3_UI_PREVIEW__ ? `<small class="preview-label">${esc(t('nav.preview'))}</small>` : ''}
      <div class="build-tag"><span>v${esc(version)}</span><code>${esc(__XC3_REVISION__ || 'dev')}</code></div></footer>`;
  updateStatus();
  nav.scrollTop = offset;
  nav.querySelector('.active')?.scrollIntoView({ block: 'nearest' });
  nav.querySelectorAll('[data-page]').forEach((b) => b.addEventListener('click', () => go(b.dataset.page)));
  refreshIcons();
}

/** Repaints the chrome. Translations come from a language pack, so they are escaped like any other text. */
function drawShell() {
  document.title = t('window.title');
  nav.setAttribute('aria-label', t('nav.main'));
  drawNav();
}

/** Redraws the shell and the open page after the interface language changed. */
function redrawForLang() {
  // Switching the language re-renders the page, which would otherwise throw the reader back to the top. Keep both
  // scroll positions (the window and the page container) and put them back after the render, and again on the next
  // frame because some pages fill themselves in asynchronously.
  const y = window.scrollY || document.scrollingElement?.scrollTop || 0;
  const view = document.getElementById('view');
  const viewY = view ? view.scrollTop : 0;
  drawShell();
  if (current) go(current);
  const restore = () => {
    window.scrollTo(0, y);
    if (view) view.scrollTop = viewY;
  };
  restore();
  requestAnimationFrame(restore);
}

async function go(page, opts = {}) {
  const target = PAGES[page];
  const reuseEditor = target.mod === settings && editor && !opts.reload;
  current = page;
  drawNav();
  view.scrollTop = 0;
  if (reuseEditor) {
    editor.show(page);
    return;
  }
  statusHandler = setupHandler = logHandler = editor = null;
  // Give late IPC replies their own detached host. A slow page must never
  // replace the destination or subscribe to events for a later visit.
  const host = document.createElement('div');
  view.replaceChildren(host);
  const active = () => host.isConnected;
  try {
    const result = await target.mod.render(host, {
      ...ctx, isolated: !!cfg.isolated, section: page, active, ...opts,
      availability(key) {
        if (!active()) return;
        availability = key;
        updateStatus();
      },
      onStatus(fn) { if (active()) statusHandler = fn; },
      onSetup(fn) { if (active()) setupHandler = fn; },
      onLog(fn) { if (active()) logHandler = fn; },
    });
    if (active() && target.mod === settings) editor = result;
  } catch (e) {
    if (!active()) return;
    host.innerHTML = `<div class="page"><div class="banner danger">${icon('circle-x')}<div>${esc(errText(e))}</div></div></div>`;
    toast(errText(e), 'error');
  }
  if (active()) refreshIcons();
}

async function boot() {
  await listen('game-status', (ev) => {
    diagnostics.game(ev.payload);
    gameRunning = ev.payload.state === 'running';
    if (!gameRunning) void refreshMenuPreference();
    updateStatus();
    statusHandler?.(ev.payload);
  });
  await listen('setup-status', (ev) => {
    const progress = ev.payload;
    diagnostics.setup(progress);
    availability = progress.state === 'running' ? 'nav.installing'
      : progress.state === 'done' ? 'common.complete' : 'nav.incomplete';
    updateStatus();
    setupHandler?.(progress);
  });
  await listen('setup-log', (ev) => logHandler && logHandler(ev.payload));
  try {
    cfg = await api('get_config');
  } catch (e) {
    toast(errText(e), 'error');
  }
  await initLang(() => redrawForLang(), cfg.lang);
  drawShell();
  await loadWallpaper();
  // first run: no game files chosen yet
  await listen('portable-download-progress', ev => updates.downloadProgress(ev.payload));
  void updates.autoCheck(!!cfg.isolated);
  gameRunning = (await api('game_status').catch(() => null))?.state === 'running';
  await refreshMenuPreference();
  window.addEventListener('focus', refreshMenuPreference);
  window.addEventListener('controls-saved', refreshMenuPreference);
  startNavigation(go, () => gameRunning, () => menuPreference);
  go(cfg.dump_dir ? 'play' : 'setup', { firstRun: !cfg.dump_dir });
}

boot();

export { redrawForLang };
