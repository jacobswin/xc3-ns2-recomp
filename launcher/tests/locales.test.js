// SPDX-License-Identifier: GPL-3.0-or-later
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { en } from '../src/locales/en.js';
import { zh } from '../src/locales/zh.js';
import { listLangs, setLang, t } from '../src/i18n.js';
import { extraSections } from '../src/pages/fields.js';

test('built-in Chinese covers English placeholders and extra settings', () => {
  const params = s => (s.match(/\{\w+\}/g) || []).sort();
  for (const [key, value] of Object.entries(en.strings)) {
    assert.ok(zh.strings[key], key);
    assert.deepEqual(params(zh.strings[key]), params(value), key);
  }
  for (const {title, fields} of extraSections) {
    assert.ok(zh.strings[title], title);
    for (const {label} of fields) assert.ok(zh.strings[label], label);
  }
});

test('offline language selection needs no external packs or backend', async () => {
  globalThis.document = { documentElement: { classList: { toggle() {} } } };
  try {
    assert.deepEqual(listLangs().map(l => l.code), ['en', 'zh-CN']);
    await setLang('zh-CN');
    assert.equal(t('common.unsavedMany', {count: 3}), '有 3 项未保存');
    assert.equal(t('constructor'), 'constructor');
    await setLang('unknown');
    assert.equal(t('nav.settings'), 'Settings');
  } finally {
    delete globalThis.document;
  }
});
