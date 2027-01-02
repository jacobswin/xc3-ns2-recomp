// SPDX-License-Identifier: GPL-3.0-or-later
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {navigationReader, menuButtons, confirmPreference} from '../src/pad-navigation.js';

const pad = (index = 0, id = 'Xbox', ...down) => ({
  index, id, connected:true, mapping:'standard', axes:[0,0],
  buttons:Array.from({length:16}, (_,i) => ({pressed:down.includes(i)}))
});

function enter(read, name = 'Xbox') {
  read([pad(0,name)], 0);
  assert.equal(read([pad(0,name,9)], 10).command, 'enter');
  read([pad(0,name)], 20);
}

test('ignore raw pads, missing slots, held buttons at connection and unarmed input', () => {
  const read = navigationReader();
  const raw = {...pad(), mapping:''};
  assert.equal(read([null,raw],0).pad, undefined);
  assert.equal(read([pad(0,'Xbox',9)],1).active,false);
  assert.equal(read([pad(0,'Xbox',0)],2).command,undefined);
  assert.equal(read([pad(0,'Xbox',9)],3).command,'enter');
  assert.equal(read([pad(0,'Xbox',9)],4).command,undefined);
  read([pad()],5);
  assert.equal(read([pad(0,'Xbox',9)],6).command,'leave');
});

test('only the owner drives navigation and replacement in the same slot disarms it', () => {
  const read = navigationReader();
  enter(read);
  read([pad(1),pad()],30);
  assert.equal(read([pad(1,'Xbox',9,0),pad()],40).command,undefined);
  assert.equal(read([pad(0,'DualSense',0)],50).command,'leave');
  assert.equal(read([pad(0,'DualSense',0)],60).active,false);
  enter(read);
  assert.equal(read([],100).active,false);
});

test('confirm and back follow Sony, Xbox and Nintendo face labels without repeat', () => {
  for (const [name,ok,back] of [['DualSense',0,1],['DualShock 4',0,1],['Xbox',0,1],['Switch Pro',1,0]]) {
    const read = navigationReader();
    enter(read,name);
    const held = pad(0,name,ok);
    assert.equal(read([held],30).command,'confirm');
    assert.equal(read([held],3000).command,undefined);
    assert.equal(read([pad(0,name,back)],3050).command,'back');
  }
});

test('stick hysteresis and vertical repeat never repeat a setting or tab change', () => {
  const read = navigationReader();
  enter(read);
  const stick = pad();
  stick.axes[1] = 0.55;
  assert.equal(read([stick],30).command,undefined);
  stick.axes[1] = 0.7;
  assert.equal(read([stick],40).command,'down');
  stick.axes[1] = 0.43;
  assert.equal(read([stick],439).command,undefined);
  assert.equal(read([stick],440).command,'down');
  assert.equal(read([stick],565).command,'down');
  stick.axes[1] = 0.1;
  assert.equal(read([stick],800).command,undefined);
  for (const [button,command] of [[12,'up'],[13,'down'],[14,'left'],[15,'right'],[4,'previous'],[5,'next']]) {
    const held = pad(0,'Xbox',button);
    assert.equal(read([held],1000*button).command,command);
    if (button !== 12 && button !== 13) assert.equal(read([held],1000*button+900).command,undefined);
  }
});

test('shared menu preference accepts legacy aliases and changes only new input edges', () => {
  let pref = 'auto';
  const read = navigationReader(() => pref);
  enter(read,'DualSense');
  assert.equal(read([pad(0,'DualSense',0)],30).command,'confirm');
  pref = 'circle';
  assert.equal(read([pad(0,'DualSense',0)],40).command,undefined);
  read([pad(0,'DualSense')],50);
  assert.equal(read([pad(0,'DualSense',0)],60).command,'back');
  assert.equal(read([pad(0,'DualSense',1)],70).command,'confirm');
  assert.deepEqual(menuButtons('Switch Pro','auto'),{confirm:1,back:0});
  assert.deepEqual(menuButtons('Xbox','auto'),{confirm:0,back:1});
  assert.equal(confirmPreference('CROSS'),'south');
  assert.equal(confirmPreference('broken'),'auto');
});
