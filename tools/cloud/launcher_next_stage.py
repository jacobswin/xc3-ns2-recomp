# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline browser acceptance of the integrated production launcher bundle.

No game, local files, native updater, real environment query or GitHub connection is used.
"""
import json
import sys
import shutil
from urllib.parse import urlparse
from launcher_smoke import MOCK, ORIGIN, route_local, sync_playwright, expect
from launcher_workspace import WORKSPACE

NEXT_STAGE = r"""
window.nextCommands = [];
const nextFallback = window.__TAURI_INTERNALS__.invoke;
window.__TAURI_INTERNALS__.invoke = async (cmd, args) => {
  if (cmd === 'get_config' && window.normalRoute)
    return {lang:'en',dump_dir:'input',isolated:false};
  if (cmd === 'diagnostic_environment') {
    window.nextCommands.push([cmd]);
    return {platform:'windows',gpu_adapters:[{model:'NVIDIA GeForce RTX 5080',driver_version:'32.0.15.1234',pnp_id:'synthetic-secret'}]};
  }
  if (cmd === 'diagnostic_export') {
    window.nextCommands.push([cmd,JSON.parse(args.report)]);
    return true;
  }
  if (cmd === 'portable_preview') {
    window.nextCommands.push([cmd,args.rollback]);
    return {bundle:'XC3-Test-synthetic-Windows-x64.zip',sha256:'a'.repeat(64),rollback:args.rollback,
      report:{old:'0.1.0',new:'0.1.1',added:1,replaced:0,removed:0,changes:[{name:'runtime/verified.dll',old:null,new:'digest'}]}};
  }
  if (cmd === 'portable_handoff') { window.nextCommands.push([cmd,args.rollback]); return true; }
  if (cmd === 'portable_archive_preview') { window.nextCommands.push([cmd]); return {state:'committed',can_archive:true,entries:1}; }
  if (cmd === 'portable_archive_confirm') { window.nextCommands.push([cmd]); return {archived:'synthetic-report'}; }
  return nextFallback(cmd,args);
};
"""


def mount(browser, normal=False):
    page = browser.new_page(viewport={"width": 860, "height": 560})
    errors, blocked = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))

    def track(route):
        if urlparse(route.request.url).netloc != "launcher.test":
            blocked.append(route.request.url)
        route_local(route)

    page.route('**/*', track)
    page.add_init_script(MOCK + WORKSPACE + NEXT_STAGE + (
        "window.normalRoute=true;" if normal else "localStorage.lang='zh-CN';"
    ))
    page.goto(ORIGIN)
    page.wait_for_selector('#play')
    return page, errors, blocked


def suite(browser):
    page, errors, blocked = mount(browser)
    page.click('[data-page=about]')
    expect(page.locator('#diag-start')).to_be_enabled()
    assert page.evaluate('window.nextCommands') == []
    page.click('#diag-start')
    expect(page.locator('#diag-stop')).to_be_enabled()
    page.click('[data-page=play]')
    page.click('[data-page=about]')
    page.click('#diag-stop')
    expect(page.locator('#diag-json')).to_contain_text('NVIDIA GeForce RTX 5080')
    assert 'synthetic-secret' not in page.locator('#diag-json').inner_text()
    page.fill('#diag-repro', 'Open menu\nC:\\Users\\Synthetic\\secret.nup')
    page.fill('#diag-expect', 'No crash')
    page.fill('#diag-frame', '16.67')
    expect(page.locator('#diag-export')).to_be_disabled()
    expect(page.locator('#diag-json')).to_be_hidden()
    page.click('#diag-preview')
    preview = json.loads(page.locator('#diag-json').inner_text())
    assert preview['reproduction'] == 'Open menu\n[redacted]'
    assert preview['expected'] == 'No crash'
    assert preview['frame_time_ms'] == 16.67 and preview['frame_time_source'] == 'user_observed'
    assert preview['gpu_adapters'] == [{"model":"NVIDIA GeForce RTX 5080","driver_version":"32.0.15.1234"}]
    assert 'secret.nup' not in page.locator('#diag-draft').input_value()
    page.click('#diag-export')
    assert page.evaluate('window.nextCommands') == [['diagnostic_environment'],['diagnostic_export',preview]]
    draft = page.locator('#diag-draft').input_value()
    page.fill('#diag-draft', draft + '\nAdditional editable note')
    assert page.locator('#diag-draft').input_value().endswith('Additional editable note')
    assert page.locator('#view').evaluate('v=>v.scrollWidth-v.clientWidth') <= 1
    page.once('dialog', lambda dialog: dialog.accept())
    page.click('#diag-discard')
    expect(page.locator('#diag-export')).to_have_count(0)

    page.click('[data-page=updates]')
    expect(page.locator('#portable-preview')).to_be_enabled()
    expect(page.locator('#auto')).to_have_count(0)
    expect(page.locator('#portable-confirm')).to_have_count(0)
    page.click('#portable-preview')
    expect(page.locator('#portable-confirm')).to_be_enabled()
    expect(page.locator('#view')).to_contain_text('Finish upgrade')
    page.once('dialog', lambda dialog: dialog.dismiss())
    page.click('#portable-confirm')
    assert page.evaluate("window.nextCommands.filter(c=>c[0]==='portable_handoff')") == []
    page.once('dialog', lambda dialog: dialog.accept())
    page.click('#portable-confirm')
    expect(page.locator('#portable-confirm')).to_have_count(0)
    assert page.evaluate("window.nextCommands.filter(c=>c[0]==='portable_handoff')") == [['portable_handoff',False]]
    page.click('#portable-archive')
    expect(page.locator('#portable-archive-confirm')).to_be_enabled()
    page.once('dialog', lambda dialog: dialog.dismiss())
    page.click('#portable-archive-confirm')
    assert page.evaluate("window.nextCommands.filter(c=>c[0]==='portable_archive_confirm')") == []
    page.once('dialog', lambda dialog: dialog.accept())
    page.click('#portable-archive-confirm')
    expect(page.locator('#portable-archive-confirm')).to_have_count(0)
    assert page.evaluate("window.nextCommands.filter(c=>c[0]==='portable_archive_confirm')") == [['portable_archive_confirm']]
    page.click('#portable-rollback')
    expect(page.locator('#portable-confirm')).to_be_enabled()
    expect(page.locator('#view')).to_contain_text('Finish upgrade')
    expect(page.locator('#view')).to_contain_text('Setup')
    page.once('dialog', lambda dialog: dialog.dismiss())
    page.click('#portable-confirm')
    assert page.evaluate("window.nextCommands.filter(c=>c[0]==='portable_handoff')") == [['portable_handoff',False]]
    assert not errors and not blocked, (errors, blocked)
    page.close()

    page, errors, blocked = mount(browser,normal=True)
    page.click('[data-page=updates]')
    expect(page.locator('#auto')).to_be_visible()
    expect(page.locator('#portable-preview')).to_have_count(0)
    expect(page.locator('#check')).to_be_enabled()
    assert not errors and not blocked, (errors, blocked)
    page.close()
    print('PASS production About diagnostic report + exact mock export + editable issue draft, isolated upgrade/archive consent and normal update route; zero external requests')


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = (pw.chromium.launch(channel='msedge') if sys.platform == 'win32' else
                   pw.chromium.launch(executable_path=shutil.which('chromium')))
        suite(browser)
        browser.close()
