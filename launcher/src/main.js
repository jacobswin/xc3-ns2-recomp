import './theme.css';
import { version } from '../package.json';
import {loadWallpaper} from './wallpaper.js';
import { startNavigation } from './pad-navigation.js';
import './layout.css';
import './components.css';
import { listen } from '@tauri-apps/api/event';
import { api, esc, icon, refreshIcons, errText, toast } from './util.js';
import { t, initLang } from './i18n.js';
import * as play from './pages/play.js';
import * as settings from './pages/settings.js';
import * as setup from './pages/setup.js';
import * as library from './pages/library.js';
import * as updates from './pages/updates.js';
import * as about from './pages/about.js';

const PAGES = {
  play: { mod: play, key: 'nav.play', icon: 'play' },
  setup: { mod: setup, key: 'nav.setup', icon: 'hammer' },
  backups: {mod: library, key: 'Save data', icon:'save'},
  mods: {mod: library, key: 'Mods', icon:'package'},
  settings: { mod: settings, key: 'nav.settings', icon: 'settings' },
  advanced: {mod: library, key:'Advanced', icon:'terminal'},
  updates: {mod: updates, key:'Updates', icon:'download'},
  about: { mod: about, key: 'nav.about', icon: 'info' },
};

const nav = document.getElementById('nav');
// The launcher's own configuration (boot() fills it in).
let cfg = { dump_dir: '' };
const view = document.getElementById('view');
let current = null;
let gameRunning = false;
let statusHandler = null;
let setupHandler = null;
let logHandler = null;

const ctx = {
  go,
  onStatus(fn) { statusHandler = fn; },
  onSetup(fn) { setupHandler = fn; },
  onLog(fn) { logHandler = fn; },
  /** Repaints the surrounding chrome only: window title, nav labels, language attribute. The open page keeps its state. */
  shell() { drawShell(); },
  /** Repaints the chrome and renders the open page again from disk. */
  redraw() { redrawForLang(); },
};

function drawNav() {
  nav.innerHTML =
    `<div class="brand">
      <svg class="app-symbol" viewBox="0 0 44 44" aria-hidden="true" fill="none">
        <defs><linearGradient id="ice" x1="0" y1="0" x2="0.75" y2="1"><stop stop-color="#56c5ff"/><stop offset="1" stop-color="#234ef4"/></linearGradient></defs>
        <rect x="1" y="1" width="42" height="42" rx="12" fill="url(#ice)"/>
        <path d="M6.5 31.5 20 10a2 2 0 0 1 3.4 0l4.3 7-4.6 7-2.1-3.4-6.8 10.9Z" fill="white"/>
        <path d="m18.5 31.5 10.2-16 9.5 16h-7.4l-2.3-4.1-2.6 4.1Z" fill="#b6e9ff"/>
      </svg>
      <div class="name"><strong>XC3</strong><small>Recomp</small></div>
    </div>` +
    Object.entries(PAGES)
      .map(([id, p]) => `<button class="nav-item ${id === current ? 'active' : ''}" aria-label="${esc(t(p.key))}" data-page="${id}">${icon(p.icon)}<span class="label">${esc(t(p.key))}</span></button>`)
      .join('') +
    `<div class="build-tag"><span>v${esc(version)}</span><code>${esc(__XC3_REVISION__ || 'dev')}</code></div>`;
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
  current = page;
  statusHandler = null;
  setupHandler = null;
  logHandler = null;
  drawNav();
  view.scrollTop = 0;
  try {
    await PAGES[page].mod.render(view, { ...ctx, isolated: !!cfg.isolated, section: page, active: () => current === page, ...opts });
  } catch (e) {
    view.innerHTML = `<div class="page"><div class="banner danger">${icon('circle-x')}<div>${esc(errText(e))}</div></div></div>`;
    toast(errText(e), 'error');
  }
  refreshIcons();
}

async function boot() {
  await listen('game-status', (ev) => {
    gameRunning = ev.payload.state === 'running';
    statusHandler?.(ev.payload);
  });
  await listen('setup-status', (ev) => setupHandler && setupHandler(ev.payload));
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
  if (!cfg.isolated) updates.autoCheck();
  gameRunning = (await api('game_status').catch(() => null))?.state === 'running';
  startNavigation(go, () => gameRunning);
  go(cfg.dump_dir ? 'play' : 'setup', { firstRun: !cfg.dump_dir });
}

boot();

export { redrawForLang };
