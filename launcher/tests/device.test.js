// SPDX-License-Identifier: GPL-3.0-or-later
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {layout, preview, selector} from '../src/pages/device.js';

test('identify Sony variants by vendor and product, never by product alone', () => {
  for (const [id,name] of [['0df2','DualSense Edge'],['0ce6','DualSense'],['05c4','DualShock 4'],['09cc','DualShock 4']]) {
    const pad = layout('Wireless Controller (Vendor: 054c Product: '+id+')');
    assert.equal(pad.name, name);
    assert.equal(pad.keys[0], '×');
    assert.equal(layout('Vendor: 1234 Product: '+id).name, 'Gamepad');
  }
  assert.deepEqual(layout('Nintendo Switch Pro').keys.slice(0,4), ['B','A','Y','X']);
  assert.deepEqual(layout('XInput').keys.slice(0,4), ['A','B','X','Y']);
});

test('active device follows presses, stick edges, order changes and unplug', () => {
  const choose = selector();
  const a = {index:0, buttons:[{pressed:false}], axes:[0.1]};
  const b = {index:3, buttons:[{pressed:true}], axes:[0]};
  assert.equal(choose([a,b]), 3);
  a.buttons[0].pressed = true;
  assert.equal(choose([a,b]), 0);
  assert.equal(choose([b,a]), 0);
  b.axes[0] = -0.5;
  assert.equal(choose([a,b]), 3);
  assert.equal(choose([a]), 0);
  assert.equal(choose([]), undefined);
});

test('preview escapes the name and only labels standard gamepad mappings', () => {
  const pad = {id:'DualSense <img>',buttons:[{pressed:true}],axes:[]};
  assert.doesNotMatch(preview(pad,true), /<img>|<svg/);
  pad.mapping = 'standard';
  const html = preview(pad,true);
  assert.match(html,/&lt;img&gt;/);
  assert.match(html,/data-button="0" class="pad-control pressed"[^]*?>×<\/text>/);
  assert.match(html,/>L2</);
});

test('standard previews retain distinct SVG definitions, axes and analog trigger depth', () => {
  const pad = {index:2, id:'Xbox', mapping:'standard', buttons:Array(17).fill({pressed:false}), axes:[-1,0.5,2,NaN]};
  pad.buttons[6] = {pressed:true,value:0.5};
  const html = preview(pad,true);
  assert.equal(html.match(/data-button=/g).length, 17);
  assert.match(html,/data-pressure="6"[^>]*height="19"/);
  assert.match(html,/data-stick="0" transform="translate\(-14 7\)"/);
  assert.match(html,/data-stick="2" transform="translate\(14 0\)"/);
  assert.doesNotMatch(html,/NaN/);
  assert.match(html,/id="pad-2-shell"/);
  assert.match(preview({...pad,index:3},false),/id="pad-3-shell"/);
});
