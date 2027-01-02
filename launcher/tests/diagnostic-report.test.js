// SPDX-License-Identifier: GPL-3.0-or-later
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createDiagnosticSession, issueDraft, redactText, TEXT_LIMIT} from '../src/diagnostic-report.js';

test('opt-in recording, bounded status projection, stop and discard',()=>{
  const s=createDiagnosticSession();
  s.game({state:'exited',code:12});
  assert.equal(s.report(),null);
  assert.equal(s.start({version:'0.1.0',revision:'abcdef1',platform:'windows',user:'Alice'}),true);
  assert.equal(s.start({}),false);
  s.setup({state:'running',step:'link',message:'C:\\Users\\Alice\\token.txt'});
  s.setup({state:'error',message:'ghp_SUPERSECRET',log:['raw']});
  s.game({state:'running',message:'pid 1234',files:['save']});
  s.game({state:'exited',code:-2147483647,crashed:true,message:'raw crash dump'});
  s.stop();
  s.game({state:'exited',code:7});
  assert.deepEqual(s.report(),{
    schema_version:1,version:'0.1.0',revision:'abcdef1',platform:'windows',gpu_adapters:[],gpu_adapter_source:'unknown',
    gpu_driver_version:null,frame_time_ms:null,frame_time_source:null,
    events:[
      {type:'setup',state:'running',stage:'link'},
      {type:'setup',state:'error',stage:'link',error_code:'SETUP_FAILED'},
      {type:'game',state:'running'},
      {type:'game',state:'exited',exit_code:-2147483647,crashed:true}
    ],reproduction:'',expected:''
  });
  s.discard();assert.equal(s.phase,'idle');assert.equal(s.report(),null);
  s.start({});s.stop();assert.deepEqual(s.report().events,[]);
});

test('hostile structured fields are excluded and invalid values become unknown',()=>{
  const s=createDiagnosticSession();
  s.start({version:'C:\\Users\\Alice',revision:'ghp_SECRET',platform:'machine-identity'});
  s.setup({state:'running',step:'/home/Alice/private',message:'private',done:10,total:99});
  s.setup({state:'C:\\Users\\Alice',step:'link'});
  s.game({state:'exited',code:'password',crashed:'true',files:['rom.nup']});
  s.stop();
  s.edit({driver:'token=Secret',frame:'NaN',repro:'Open menu',expected:'No crash'});
  const r=s.report();
  assert.equal(r.version,'unknown');assert.equal(r.revision,'unknown');assert.equal(r.platform,'unknown');
  assert.equal(r.gpu_driver_version,null);assert.equal(r.frame_time_ms,null);
  assert.deepEqual(r.events,[{type:'setup',state:'running',stage:null},{type:'game',state:'exited',exit_code:null,crashed:false}]);
  assert.ok(!JSON.stringify(r).match(/Alice|SECRET|password|rom\.nup|private/));
});

test('redact common identifiers and bound voluntary text',()=>{
  const secrets=['alice@example.com','/custom/private/path','secret.rom.nup','C:\\Users\\Alice\\test.nup','/home/alice/secret','https://host.example/private?token=secret','ghp_aabbccddeeff','password=secret','123.4.5.6','aa:bb:cc:dd:ee:ff','aabbccddeeff1234567890','12345678-1234-1234-1234-123456789012'];
  for(const secret of secrets) assert.ok(!redactText(secret).includes(secret),secret);
  assert.equal(redactText('x'.repeat(10000)).length,TEXT_LIMIT);
  assert.equal(redactText('Open menu\nPress A'),'Open menu\nPress A');
});

test('manual observations are bounded, draft is local and markdown-safe; event count capped',()=>{
  const s=createDiagnosticSession();s.start({version:'0.1.0',platform:'linux'});
  for(let i=0;i<200;i++)s.game({state:'exited',code:i});
  s.stop();
  s.edit({driver:'32.0.15.1234',frame:'16.67',repro:'Open [link](https://host/x)',expected:'No crash'});
  const r=s.report();
  assert.equal(r.events.length,64);assert.equal(r.events[0].exit_code,136);
  assert.equal(r.gpu_driver_version,'32.0.15.1234');assert.equal(r.frame_time_ms,16.67);
  assert.equal(r.frame_time_source,'user_observed');
  const draft=issueDraft(r);
  assert.ok(draft.includes('## Reproduction steps'));
  assert.ok(!draft.includes('https://host/x'));
  assert.ok(draft.includes('16.67'));
});

test('GPU inventory is projected only during active matching recording',()=>{
  const s=createDiagnosticSession();
  s.start({version:'0.1.0'});
  const old=s.sessionId;
  s.discard();s.start({version:'0.1.0'});
  s.enrich(old,{platform:'windows',gpu_adapters:[{model:'NVIDIA RTX 9999',driver_version:'99.9'}]});
  s.enrich(s.sessionId,{platform:'windows',gpu_adapters:[
    {model:'NVIDIA GeForce RTX 5080',driver_version:'32.0.15.1234',pnp_id:'SECRET'},
    {model:'NVIDIA GeForce RTX 5080',driver_version:'32.0.15.1234'},
    {model:'C:\\Users\\Alice',driver_version:'9.9'},
    {model:'NVIDIA token=secret',driver_version:'9.9'},
    {model:'AMD Radeon Graphics',driver_version:'ghp_SECRET'}]});
  s.stop();
  s.enrich(s.sessionId,{platform:'linux',gpu_adapters:[]});
  assert.deepEqual(s.report().gpu_adapters,[{model:'NVIDIA GeForce RTX 5080',driver_version:'32.0.15.1234'}]);
  assert.equal(s.report().platform,'windows');
  assert.equal(s.report().gpu_adapter_source,'local_system_inventory');
  assert.ok(!JSON.stringify(s.report()).match(/SECRET|Alice|9999|token=/));
});