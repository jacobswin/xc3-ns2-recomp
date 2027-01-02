// SPDX-License-Identifier: GPL-3.0-or-later
import { builtins } from '../i18n.js';
import { confirmPreference } from '../pad-navigation.js';

function menuPreference(value) {
  const code = String(value).trim().toLowerCase().replaceAll('_','-');
  if (code === 'english') return 'en';
  if (/^zh(-|$)/.test(code)) return !code.includes('-hans') && /-(hant|tw|hk|mo)/.test(code) ? 'zh-TW' : 'zh-CN';
  return builtins.find(l => l.code === code.split('-')[0])?.code || 'auto';
}

// Mirror the NS2 runtime's play_config.cpp. Never write Switch 1 addresses or xc3.ini.
const field = (sec,key,label,def,type) => ({id:sec+'_'+key,sec,key,label,def,type});
const select = (s,k,l,values) => ({
  ...field(s,k,l,values.split(' ')[0],'select'),
  options: values.split(' ').map(v => [v,v.replaceAll('_',' ')]),
});
const toggle = (s,k,l,d='0') => field(s,k,l,d,'toggle');
const range = (s,k,l,d='0',limit=100) => ({...field(s,k,l,d,'range'),limit});
const number = (s,k,l,d,min,max) => ({...field(s,k,l,d,'number'),min,max});
const buttons = 'south east west north left_shoulder right_shoulder left_trigger right_trigger start back left_stick right_stick dpad_up dpad_down dpad_left dpad_right';
export const extraSections = [
  {title:'Rendering',icon:'sparkles',file:'game',fields:[
    select('upscale','render_quality','Scene quality','native quality balanced performance ultra_performance console'),
    select('dlss','preset','DLSS model','default J K L M'),
    range('dlss','sharpness','FSR 3 sharpening'),
    toggle('xc3','engine_scale','Engine render scaling (experimental)'),
    toggle('nvn','live_translate','Translate missing shaders during play','1'),
  ]},
  {title:'Display and latency',icon:'monitor',file:'controls',fields:[
    select('display','window_mode','Window mode','windowed borderless exclusive'),
    toggle('display','keep_aspect','Keep aspect ratio','1'),
    select('latency','mode','Low latency','off auto on boost'),
    number('latency','frames_ahead','Frames ahead','1',-1,3),
    toggle('latency','log_timings','Log frame timings'),
    select('hdr','format','HDR signal','auto hdr10 scrgb'),
    select('hdr','style','Tone mapping','accurate vivid'),
    select('hdr','peak_nits','Peak nits (0 = auto)','0 400 600 800 1000 1200 1500 2000 4000'),
    select('hdr','paper_white_nits','Paper white (nits)','0 80 100 120 160 200 250 300 400 500'),
    select('hdr','ui_white_nits','UI white (nits)','0 80 100 120 160 200 250 300 400 500'),
    toggle('hdr','deband','Reduce colour banding'),
    range('audio','volume','Master volume','1'),
    toggle('audio','mute_unfocused','Mute in background'),
  ]},
  {title:'Overlay',icon:'gauge',file:'controls',fields:[
    toggle('fps','show','Show performance counter'),
    select('fps','detail','Detail level','1 0 2 3'),
    select('fps','corner','Placement','top_left top_right bottom_left bottom_right'),
    toggle('fps','in_screenshots','Include in captures'),
    {...field('fps','menu_lang','F1 language','auto','select'), normalize:menuPreference,
     options:[['auto','settings.followLauncher'], ...builtins.map(({code,name}) => [code,name])]},
  ]},
  {title:'Controls',icon:'gamepad-2',file:'controls',fields:[
    select('prompts','style','Button icons','auto switch xbox playstation keyboard'),
    {...field('prompts','menu_confirm','Menu confirm (Launcher / F1)','auto','select'), normalize:confirmPreference,
     options:[['auto','Auto (Cross / A / Switch A)'],['south','South (Cross / Xbox A / Switch B)'],['east','East (Circle / Xbox B / Switch A)']]},
    {...field('prompts','confirm','Game confirm','auto','select'), normalize:confirmPreference,
     options:[['auto','Auto (Circle / Xbox A / Switch A)'],['south','South (Cross / Xbox A / Switch unchanged)'],['east','East (Circle / Xbox B / Switch unchanged)']]},
    range('pad','deadzone','Left stick dead zone','0.10',50),
    range('pad','right_deadzone','Right stick dead zone','0.10',50),
    toggle('pad','invert_y','Invert right stick'),
    select('pad','look_sens','Stick sensitivity','1 0.25 0.5 0.75 1.25 1.5 2 2.5 3'),
    toggle('pad','rumble','Rumble','1'),
    range('pad','rumble_scale','Rumble strength','1'),
    toggle('pad','gyro','Gyroscope','1'),
    toggle('mouse','invert_x','Invert mouse X'),
    toggle('mouse','invert_y','Invert mouse Y'),
    toggle('mouse','camera_capture','Capture mouse for camera','1'),
    toggle('mouse','menu_cursor','Menu cursor','1'),
    number('mouse','stick_scale','Mouse counts at full stick','8',1,200),
  ]},
  {title:'Controller mapping',icon:'gamepad-2',file:'controls',fields:
    buttons.split(' ').map(key=>select('padmap',key,key.replaceAll('_',' '),'default none A B X Y L R ZL ZR PLUS MINUS UP DOWN LEFT RIGHT LSTICK RSTICK'))},
];
