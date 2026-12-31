// SPDX-License-Identifier: GPL-3.0-or-later
import { invoke } from '@tauri-apps/api/core';
import { en } from './locales/en.js';
import { zh } from './locales/zh.js';
import { tw } from './locales/tw.js';
import { ja } from './locales/ja.js';
import { fr } from './locales/fr.js';
import { pt } from './locales/pt.js';
import { sv } from './locales/sv.js';
import { de } from './locales/de.js';

export const builtins = [en, zh, tw, ja, fr, pt, sv, de];
const langs = builtins.map(({code, name}) => ({code, name}));
let preference = 'auto';
let current = 'en';
let table = en.strings;

export const getLang = () => current;
export const getPreference = () => preference;
export const listLangs = () => [{code:'auto', name:t('settings.followSystem')}, ...langs];

export function t(key, vars) {
  let s = Object.hasOwn(table, key) ? table[key] : '';
  if (!s && Object.hasOwn(en.strings, key)) s = en.strings[key];
  if (!s) return key;
  if (vars) s = s.replace(/\{(\w+)\}/g, (m,k) => vars[k] === undefined ? m : String(vars[k]));
  return s;
}

const normalized = code => code.replaceAll('_','-').toLowerCase();
const lookup = code => langs.find(l => normalized(l.code) === normalized(code))?.code;

// Prefer exact regional packs. Explicit script takes precedence over region.
export function matchLanguages(candidates) {
  for (const candidate of candidates) {
    if (!candidate || typeof candidate !== 'string') continue;
    const exact = lookup(candidate);
    if (exact) return exact;
    try {
      const locale = new Intl.Locale(normalized(candidate));
      if (locale.language === 'zh') {
        return locale.maximize().script === 'Hant' ? 'zh-TW' : 'zh-CN';
      }
      const base = lookup(locale.language);
      if (base) return base;
    } catch { /* Skip malformed language tags. */ }
  }
  return 'en';
}

async function systemLanguage() {
  // WebView2 can have a different browser preference from the Windows UI.
  const display = await invoke('system_ui_language').catch(() => null);
  const nav = globalThis.navigator;
  return matchLanguages([display, ...(nav?.languages || []), nav?.language]);
}

export async function setLang(code, redraw) {
  const selected = code && normalized(code) !== 'auto' ? lookup(code) || 'en' : 'auto';
  let resolved = selected === 'auto' ? await systemLanguage() : selected;
  let strings = builtins.find(p => p.code === resolved)?.strings;
  if (!strings) {
    try {
      const pack = await invoke('read_locale', {code:resolved});
      strings = pack?.strings;
    } catch { /* A removed language pack must not prevent launch. */ }
    if (!strings) resolved = 'en';
  }
  preference = selected;
  current = resolved;
  table = strings || en.strings;
  document.documentElement.lang = resolved.replaceAll('_','-');
  document.documentElement.classList.toggle('cjk', /^(zh|ja|ko)/i.test(resolved));
  if (typeof redraw === 'function') redraw();
}

export async function initLang(redraw, saved) {
  langs.length = builtins.length;
  try {
    for (const pack of await invoke('list_locales')) {
      if (!pack?.code || normalized(pack.code) === 'auto' || lookup(pack.code)) continue;
      if (!/^[a-zA-Z0-9_-]+$/.test(pack.code)) continue;
      langs.push({code:pack.code, name:pack.name || pack.code});
    }
  } catch { /* Built-ins are available offline. */ }
  await setLang(saved || 'auto', redraw);
}
