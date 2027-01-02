# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the built UI offline with synthetic state, including the minimum window size."""
import sys
from launcher_smoke import MOCK, ORIGIN, route_local, sync_playwright, expect, shutil

WORKSPACE = r"""
window.synthetic = [];
window.controls = {'prompts.confirm':'south'};
const fallback = window.__TAURI_INTERNALS__.invoke;
window.__TAURI_INTERNALS__.invoke = async (cmd, args) => {
  if (cmd === 'get_config') return {lang:localStorage.lang, dump_dir:'input', isolated:true};
  if (cmd === 'get_overview') return {repo_ok:true, exe_exists:true, game_dir:'test', exe:'test/xc3_boot.exe'};
  if (cmd === 'validate_dump') return {chosen:{path:'input',kind:'base'}, errors:[], candidates:[], dlc:[]};
  if (cmd === 'setup_status') return {package:true, complete:true, jobs:8, progress:{state:'done'}, log:[],
    steps:['doctor','ingest','lift','link','shaders','done'].map(id => ({id,state:'done'}))};
  if (cmd === 'read_settings') return {game_dir:'test',game:{'am.resolution':'2560x1440','dlss.upscaler':'fsr3'},controls:window.controls,controls_exists:true};
  if (cmd === 'write_settings') {
    for (const edit of args.edits) if (edit.file === 'controls') window.controls = {...window.controls,[edit.section+'.'+edit.key]:edit.value};
    return;
  }
  if (cmd === 'plugin:app|version' && window.delayVersion) await new Promise(r => window.finishVersion=r);
  if (cmd.startsWith('open_')) { window.synthetic.push([cmd,args?.name]); return; }
  return fallback(cmd,args);
};
"""


def suite(browser):
    page = browser.new_page(viewport={"width": 860, "height": 560})
    page.set_default_timeout(5000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route('**/*', route_local)
    page.add_init_script(MOCK + WORKSPACE)
    page.goto(ORIGIN)
    page.wait_for_selector('#play')
    for lang in ['zh-CN', 'zh-TW', 'ja', 'en', 'de', 'fr', 'pt', 'sv']:
        page.evaluate('code => localStorage.lang=code', lang)
        page.reload()
        expect(page.locator('html')).to_have_attribute('lang', lang)
        expect(page.locator('#play')).to_be_enabled()
        expect(page.locator('.shortcut[data-shortcut=settings]')).to_contain_text('2560 × 1440')
        expect(page.locator('.shortcut[data-shortcut=settings]')).to_contain_text('AMD FSR 3')
        routes = page.locator('#nav [data-page]').evaluate_all('nodes => nodes.map(n=>n.dataset.page)')
        assert len(routes) == 13
        seen = []
        for item in routes:
            page.click(f'[data-page={item}]')
            page.wait_for_selector('#view h1')
            expect(page.locator('#nav [aria-current=page]')).to_have_attribute('data-page',item)
            if item == 'setup':
                expect(page.locator('#setup-track li.done')).to_have_count(6)
                expect(page.locator('#setup-run')).to_have_count(1)
            if item == 'advanced':
                page.wait_for_selector('textarea')
            tabs = page.locator('[data-tab]').evaluate_all('nodes => nodes.map(n=>n.dataset.tab)')
            for tab in tabs or [None]:
                if tab:
                    page.click(f'[data-tab={tab}]')
                seen.extend(page.locator('[data-f]:visible').evaluate_all('nodes => nodes.map(n=>n.dataset.f)'))
                width = page.locator('#view').evaluate('v=>v.scrollWidth-v.clientWidth')
                assert width <= 1, (lang, item, tab, width)
                assert page.locator('#nav').evaluate('v=>v.scrollWidth-v.clientWidth') <= 1
        assert len(set(seen)) == len(seen) == 75, (lang, seen)
        assert not errors, errors
        print('PASS 860x560', lang, len(routes), 'routes and', len(seen), 'isolated fields')
    page.click('[data-page=play]')
    page.click('.shortcut[data-shortcut=controls]')
    expect(page.locator('.device.disconnected svg')).to_be_visible()
    page.evaluate("""window.pads=[{index:5,id:'Xbox',mapping:'standard',connected:true,axes:[0,0,0,0],
      buttons:Array.from({length:17},()=>({value:0,pressed:false}))}]""")
    page.wait_for_selector('#devices .device-caption')
    page.evaluate("""() => {
      window.oldSvg=document.querySelector('#devices svg');
      window.pads[0].buttons[1].pressed=true;
      window.pads[0].buttons[6].value=0.5;
      window.pads[0].axes=[1,-0.5,0,0];
    }""")
    expect(page.locator('#devices [data-button="1"].pressed')).to_have_count(1)
    expect(page.locator('#devices [data-stick="0"]')).to_have_attribute('transform','translate(14 -7)')
    expect(page.locator('#devices [data-pressure="6"]')).to_have_attribute('height','19')
    assert page.evaluate("window.oldSvg === document.querySelector('#devices svg')")
    page.evaluate("window.pads=[]")
    expect(page.locator('.device.disconnected svg')).to_be_visible()
    page.click('[data-page=advanced]')
    for cmd in ('open_setup_log','open_game_file','open_game_dir'):
        page.click(f'[data-action={cmd}]')
    assert page.evaluate('window.synthetic') == [['open_setup_log',None],['open_game_file','nxrt.log'],['open_game_dir',None]]
    page.evaluate('window.delayVersion=true')
    page.click('[data-page=about]')
    page.wait_for_function("!!window.finishVersion")
    page.click('[data-page=setup]')
    page.wait_for_selector('#browse')
    page.evaluate('window.finishVersion()')
    expect(page.locator('#browse')).to_be_visible()
    expect(page.locator('#build-revision')).to_have_count(0)
    assert not errors, errors
    print('PASS live axes and buttons, log destinations and stale IPC')
    # Real built launcher navigation: saved shared menu convention changes
    # focus/labels without altering the existing game confirm preference.
    page.evaluate("localStorage.lang='en'")
    page.reload()
    page.wait_for_selector('#play')
    page.click('[data-page=controls]')
    page.wait_for_selector('[data-f=prompts_menu_confirm]')
    expect(page.locator('[data-f=prompts_confirm]')).to_have_value('south')
    page.select_option('[data-f=prompts_menu_confirm]', 'east')
    page.click('#save')
    expect(page.locator('[data-f=prompts_menu_confirm]')).to_have_value('east')
    assert page.evaluate("window.controls['prompts.confirm']") == 'south'
    page.select_option('[data-f=prompts_confirm]', 'auto')
    page.click('#save')
    expect(page.locator('[data-f=prompts_confirm]')).to_have_value('auto')
    assert page.evaluate("window.controls['prompts.menu_confirm']") == 'east'
    def sample(button=-1):
        page.evaluate("""key => {
          window.samples=0;
          window.pads=[{id:'DualSense',index:1,mapping:'standard',connected:true,axes:[0,0],
            buttons:Array.from({length:16}, (_,i)=>({pressed:i===key}))}];
        }""", button)
        page.wait_for_function('window.samples>=2')
    def press(button):
        sample(button)
        sample()
    sample()
    press(9)
    expect(page.locator('#pad-hint')).to_contain_text('○ Select')
    expect(page.locator('#pad-hint')).to_contain_text('× Back')
    expect(page.locator('[data-page=controls]')).to_be_focused()
    press(1)
    expect(page.locator('[data-tab=devices]')).to_be_focused()
    press(0)
    expect(page.locator('[data-page=controls]')).to_be_focused()
    page.evaluate('window.pads=[]')
    expect(page.locator('#pad-hint')).to_have_count(0)
    assert not errors, errors
    print('PASS independent saved preferences, real focus and DualSense hints, disconnect')
    page.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = (pw.chromium.launch(channel='msedge') if sys.platform == 'win32' else
                   pw.chromium.launch(executable_path=shutil.which('chromium')))
        suite(browser)
        browser.close()
