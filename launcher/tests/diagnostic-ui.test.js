// SPDX-License-Identifier: GPL-3.0-or-later
// Exercise the actual About renderer with synthetic DOM and native command stubs.
// No real GPU, filesystem dialog, game process or network is touched.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {createDiagnosticSession, issueDraft, TEXT_LIMIT} from '../src/diagnostic-report.js';

class Element {
  constructor(){this.events={};this.value='';this.disabled=false;this.hidden=false;}
  addEventListener(type,callback){this.events[type]=callback;}
  async fire(type){if(!this.disabled) await this.events[type]?.();}
}
class Host {
  set innerHTML(html) {
    this.html=html;this.nodes={};
    for (const m of html.matchAll(/id="([^"]+)"/g)) this.nodes[m[1]]=new Element();
    if (this.nodes['diagnostic-report']) this.nodes['diagnostic-report']=new Host();
  }
  querySelector(s){return this.nodes?.[s.slice(1)] || null;}
}
const src=readFileSync(new URL('../src/pages/about.js',import.meta.url),'utf8')
  .replace(/^\s*import.*$/gm,'').replace('export async function render','async function render');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function mount(lang) {
  const calls=[], diagnostics=createDiagnosticSession(), root=new Host();
  const render=vm.runInNewContext(src+'\nrender;',{
    diagnostics, issueDraft,TEXT_LIMIT,getVersion:async()=>'0.1.0',__XC3_REVISION__:'abcd123',__XC3_UI_PREVIEW__:false,
    getLang:()=>lang,t:k=>k,esc,icon:()=>'',refreshIcons:()=>{},toast:()=>{},confirm:()=>true,
    fetch:()=>{throw Error('Network forbidden')},
    api:async (cmd,args)=>{
      calls.push({cmd,args});
      if(cmd==='diagnostic_environment')return {platform:'windows',gpu_adapters:[{model:'NVIDIA GeForce RTX 5080',driver_version:'32.0.15.1234'}]};
      if(cmd==='diagnostic_export')return true;
      throw Error('Unexpected command '+cmd);
    }
  });
  await render(root);
  return {host:root.querySelector('#diagnostic-report'),calls,diagnostics};
}
test('actual About renderer lifecycle offers preview, gated export and draft; no external request',async()=>{
  const {host,calls,diagnostics}=await mount('zh-CN');
  const q=id=>host.querySelector('#'+id);
  assert.ok(host.html.includes('开始记录'));assert.equal(calls.length,0);
  await q('diag-start').fire('click');
  diagnostics.setup({state:'running',step:'link',message:'private raw log'});
  diagnostics.game({state:'exited',code:1,crashed:true});
  assert.ok(host.html.includes('停止并预览'));
  await q('diag-stop').fire('click');
  assert.ok(host.html.includes('报告预览'));assert.ok(host.html.includes('NVIDIA GeForce RTX 5080'));
  q('diag-repro').value='Open menu';await q('diag-repro').fire('input');
  assert.equal(q('diag-export').disabled,true);assert.equal(q('diag-draft').disabled,true);
  assert.equal(q('diag-json').hidden,true);
  await q('diag-preview').fire('click');
  assert.ok(host.html.includes('Open menu'));assert.equal(q('diag-export').disabled,false);
  assert.ok(host.html.includes('可编辑 GitHub Issue 草稿'));
  assert.ok(!host.html.includes('private raw log'));
  await q('diag-export').fire('click');
  assert.deepEqual(calls.map(x=>x.cmd),['diagnostic_environment','diagnostic_export']);
  assert.deepEqual(JSON.parse(calls[1].args.report),diagnostics.report());
  assert.ok(host.html.includes(esc(issueDraft(diagnostics.report()))));
  await q('diag-discard').fire('click');
  assert.equal(q('diag-export'),null);assert.equal(diagnostics.report(),null);
});
test('all eight languages expose actual controls and no undefined labels',async()=>{
  for (const lang of ['en','zh-CN','zh-TW','ja','fr','pt','sv','de']) {
    const {host}=await mount(lang);
    assert.ok(host.querySelector('#diag-start'),lang);
    await host.querySelector('#diag-start').fire('click');
    assert.ok(host.querySelector('#diag-stop'),lang);
    await host.querySelector('#diag-stop').fire('click');
    for(const id of ['diag-driver','diag-frame','diag-repro','diag-expect','diag-preview','diag-json','diag-draft','diag-export','diag-discard'])
      assert.ok(host.querySelector('#'+id),lang+' '+id);
    assert.ok(!host.html.includes('undefined'),lang);
  }
});
