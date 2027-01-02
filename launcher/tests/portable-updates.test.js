// SPDX-License-Identifier: GPL-3.0-or-later
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { render } from '../src/pages/updates.js';
import { reportRows } from '../src/pages/portable-updates-text.js';

test('portable Updates page previews before a separate confirmation and does not self-update', async () => {
  const calls = [];
  let approve = false;
  const plan = rollback => ({
    rollback, bundle: 'official.zip', sha256: 'a'.repeat(64),
    report: {old:'0.1.0',new:'0.2.0',added:1,replaced:0,removed:0,
      changes:[{name:'app/runtime/<unsafe>.dll',old:null,new:'b'.repeat(64)}],
      potential_rebuild:['link']}
  });
  globalThis.window = {
    confirm: () => approve,
    __TAURI_INTERNALS__: {invoke: async (cmd,args) => {
      calls.push([cmd,args]);
      if (cmd === 'plugin:app|version') return '0.1.0';
      if (cmd === 'portable_preview') return plan(args.rollback);
      if (cmd === 'portable_handoff') return 'bridge';
      throw Error(cmd);
    }}
  };
  globalThis.localStorage = {getItem:() => null};
  const page = {
    isConnected: true, html:'', nodes:new Map(),
    set innerHTML(value) { this.html=value; this.nodes.clear(); },
    querySelector(selector) {
      if (!this.html.includes('id="' + selector.slice(1) + '"')) return null;
      if (!this.nodes.has(selector)) this.nodes.set(selector, {
        addEventListener(_, handler) { this.click=handler; }
      });
      return this.nodes.get(selector);
    }
  };
  globalThis.document = {createElement:() => page};
  const el = {replaceChildren(){}};
  const tick = () => new Promise(resolve => setImmediate(resolve));
  try {
    await render(el,{isolated:true});
    assert.ok(page.html.includes('portable-preview'));
    assert.ok(!page.html.includes('id="upgrade"'));
    page.querySelector('#portable-preview').click();
    await tick();
    assert.equal(calls.at(-1)[0], 'portable_preview');
    assert.equal(calls.at(-1)[1].rollback, false);
    assert.ok(page.html.includes('SHA-256'));
    assert.ok(page.html.includes('&lt;unsafe&gt;'));
    assert.ok(page.html.includes('Preserved'));
    page.querySelector('#portable-confirm').click();
    await tick();
    assert.equal(calls.at(-1)[0], 'portable_preview');
    approve = true;
    page.querySelector('#portable-confirm').click();
    await tick();
    assert.deepEqual(calls.at(-1), ['portable_handoff',{rollback:false}]);
    assert.ok(page.html.includes('No automatic install'));
    page.querySelector('#portable-rollback').click();
    await tick();
    assert.deepEqual(calls.at(-1), ['portable_preview',{rollback:true}]);
    page.querySelector('#portable-confirm').click();
    await tick();
    assert.deepEqual(calls.at(-1), ['portable_handoff',{rollback:true}]);
    assert.ok(!calls.some(([cmd]) => cmd === 'launcher_update'));
    await render(el,{isolated:false});
    assert.ok(!page.html.includes('portable-preview'));
    assert.ok(page.html.includes('id="auto"'));
  } finally {
    delete globalThis.window;
    delete globalThis.localStorage;
    delete globalThis.document;
  }
});

test('preview rows classify changes and cap displayed count', () => {
  const report = {changes:[{name:'a',old:null,new:'x'}, {name:'b',old:'x',new:null},
    {name:'c',old:'x',new:'y'}]};
  const result = reportRows({report},2);
  assert.equal(result.total,3);
  assert.deepEqual(result.rows,[{action:'ADD',name:'a'},{action:'REMOVE',name:'b'}]);
});
