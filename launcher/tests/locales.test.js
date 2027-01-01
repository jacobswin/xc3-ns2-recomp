// SPDX-License-Identifier: GPL-3.0-or-later
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import { builtins, getLang, getPreference, initLang, listLangs, matchLanguages, setLang, t } from '../src/i18n.js';
import { extraSections } from '../src/pages/fields.js';

test('all language tables cover English placeholders and extra controls', () => {
  const params = s => (s.match(/\{\w+\}/g) || []).sort();
  const [en] = builtins;
  const template = JSON.parse(readFileSync(new URL('../locales/template.json',import.meta.url)));
  const keys = Object.keys(en.strings).sort();
  assert.deepEqual(Object.keys(template.strings).sort(),keys);
  for (const {code, strings} of builtins.slice(1)) {
    assert.deepEqual(Object.keys(strings).sort(),keys,code);
    for (const [key, value] of Object.entries(en.strings)) {
      assert.ok(strings[key]?.trim(), code+' '+key);
      assert.deepEqual(params(strings[key]), params(value), code+' '+key);
    }
    for (const {title, fields} of extraSections) {
      assert.ok(strings[title], title);
      for (const {label} of fields) assert.ok(strings[label], label);
    }
  }
});

test('system locale matching respects regional preferences and Chinese scripts', () => {
  for (const [tag, code] of Object.entries({
    zh:'zh-CN','zh-SG':'zh-CN','zh-Hant':'zh-TW','zh-HK':'zh-TW','zh-MO':'zh-TW',
    'zh-Hans-HK':'zh-CN','zh-Hant-CN':'zh-TW','JA_jp':'ja','en-GB':'en',
    'fr-CA':'fr','pt-BR':'pt','pt-PT':'pt','sv-FI':'sv','de-AT':'de','de-CH':'de'
  })) assert.equal(matchLanguages([tag]),code,tag);
  assert.equal(matchLanguages([null,'bad!','it-IT','fr-FR']),'fr');
  assert.equal(matchLanguages([]),'en');
});

test('manual language selection works offline without external packs', async () => {
  globalThis.document = { documentElement: { classList: { toggle() {} } } };
  try {
    assert.deepEqual(listLangs().map(l => l.code), ['auto','en','zh-CN','zh-TW','ja','fr','pt','sv','de']);
    await setLang('zh-CN');
    assert.equal(t('common.unsavedMany', {count: 3}), '有 3 项未保存');
    assert.equal(t('constructor'), 'constructor');
    await setLang('unknown');
    assert.equal(t('nav.settings'), 'Settings');
  } finally {
    delete globalThis.document;
  }
});

test('system preference is separate from resolved language and external packs cannot shadow auto', async () => {
  globalThis.document = { documentElement: { classList: { toggle() {} } } };
  let system = 'sv-SE';
  globalThis.window = {__TAURI_INTERNALS__: {invoke: async cmd => {
    if (cmd === 'system_ui_language') return system;
    if (cmd === 'list_locales') return [{code:'AUTO'},{code:'DE'},{code:'fr-CA',name:'Français canadien'}];
    if (cmd === 'read_locale') return {strings:{'nav.play':'Partir', 'nav.settings':''}};
    throw Error(cmd);
  }}};
  try {
    await initLang(null, '');
    assert.equal(getPreference(),'auto');
    assert.equal(getLang(),'sv');
    assert.equal(listLangs().length,10);
    await setLang('sv');
    system = 'de-DE';
    assert.equal(getPreference(),'sv');
    await initLang(null, getPreference());
    assert.equal(getLang(),'sv');
    await setLang('auto');
    assert.equal(getLang(),'de');
    system = 'fr-CA';
    await initLang(null,'auto');
    assert.equal(getLang(),'fr-CA');
    assert.equal(t('nav.play'),'Partir');
    assert.equal(t('nav.settings'),'Settings');
  } finally {
    delete globalThis.window;
    delete globalThis.document;
  }
});

test('F1 follows the launcher by default and preserves explicit language choices', () => {
  const field = extraSections.flatMap(s => s.fields).find(f => f.key === 'menu_lang');
  assert.equal(field.def, 'auto');
  assert.deepEqual(field.options.map(([code]) => code), ['auto', ...builtins.map(l => l.code)]);
  for (const [code] of field.options) assert.equal(field.normalize(code), code);
  for (const [raw, expected] of Object.entries({
    zh:'zh-CN', English:'en', 'zh_Hant_HK':'zh-TW', 'pt-BR':'pt', 'de-AT':'de', unknown:'auto'
  })) assert.equal(field.normalize(raw), expected);
});

test('setup exit reports the failed step and only current, numeric Windows errors', async ctx => {
  globalThis.document = { documentElement: { classList: { toggle() {} } } };
  ctx.after(() => { delete globalThis.document; });
  const {setupFailure} = await import('../src/rusttext.js');
  const msg = 'Setting up... failed (exit code: 1). The full log is private.';
  const steps = [{id:'link',state:'error'}];
  const latest = ['[01:02:03] STEP: link', 'OSError: [WinError 5] private'];
  for (const {code} of builtins) {
    await setLang(code);
    const result = setupFailure(msg, steps, latest);
    assert.ok(result.includes(t('setup.step.link')));
    assert.ok(result.includes('WinError 5'));
    assert.ok(!result.includes('private'));
    assert.ok(!setupFailure(msg, steps, [...latest, '--- setup: next']).includes('WinError'));
    assert.equal(setupFailure('custom error', steps, latest), 'custom error');
  }
});
