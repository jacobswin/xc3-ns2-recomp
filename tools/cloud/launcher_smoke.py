# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional offline smoke test. Build launcher/dist first. Requires Python Playwright and Chromium."""
from pathlib import Path
import shutil
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect

DIST = Path(__file__).resolve().parents[2] / "launcher/dist"
ORIGIN = "http://launcher.test"
MOCK = r"""
window.pads = [];
window.updateRequests = [];
window.samples = 0;
navigator.getGamepads = () => { window.samples++; return window.pads; };
window.__TAURI_INTERNALS__ = {
  transformCallback: () => 1,
  invoke: async (cmd, args) => {
    switch (cmd) {
      case 'get_config':
        return JSON.parse(localStorage.cfg || '{"lang":"en","dump_dir":"mock","jobs":2,"repo_dir":"","game_dir":""}');
      case 'game_status': return {state:'ready'};
      case 'get_overview': return {repo_ok:false};
      case 'read_settings': return {game_dir:'Test', game:{}, controls:{}, controls_exists:true};
      case 'upscaler_files': {
        const missing = {found:false, detail:'mock'};
        return {fsr_upscaling:missing,fsr_framegen:missing,dlss:missing,dlss_framegen:missing};
      }
      case 'upscaler_download_manifest': return {repo_url:'mock',dest:'mock',assets:[]};
      case 'start_dlss_download': window.downloadStarted = true; return;
      case 'save_config':
        if (window.fail) throw 'Mock error';
        localStorage.cfg = JSON.stringify(args.config);
        return;
      case 'write_settings': localStorage.edits = JSON.stringify(args.edits); return;
      case 'manage_library':
        if (args.action === 'mods') return [['first',true],['second',true]];
        if (args.action === 'overlaps') return {count:1, examples:[['<img>.bin','first','second']]};
        return args.action === 'read' ? '[ini]' : [];
      case 'launcher_update':
        window.updateRequests.push(args.selected);
        if (args.selected) throw 'Mock signature mismatch';
        return window.release || null;
      case 'plugin:app|version': return '1.0.0';
      case 'list_locales': return [];
      default: return null;
    }
  }
};
"""


def route_local(route):
    url = urlparse(route.request.url)
    path = (DIST / (url.path.lstrip("/") or "index.html")).resolve()
    if url.netloc == "launcher.test" and path.is_relative_to(DIST) and path.is_file():
        route.fulfill(path=path)
    else:
        route.abort()


def gamepad_navigation(page):
    # Wait for actual polling instead of assuming a frame rate. The controller
    # preview does not poll on these pages, so every sample is from navigation.
    def sample(button=-1):
        page.evaluate("""key => {
          window.samples = 0;
          window.pads = [{id:'DualSense',index:1,axes:[0,0],mapping:'standard',connected:true,
            buttons:Array.from({length:16}, (_,i) => ({pressed:i===key}))}];
        }""", button)
        page.wait_for_function("window.samples >= 2")

    def press(button):
        sample(button)
        sample()

    sample()
    expect(page.locator("#pad-hint")).to_contain_text("Options")
    press(9)
    expect(page.locator("[data-page=play]")).to_be_focused()
    for _ in range(4):
        press(13)
    expect(page.locator("[data-page=settings]")).to_be_focused()
    press(0)
    expect(page.locator('[data-tab="0"]')).to_be_focused()
    press(4)
    expect(page.locator('[data-tab="9"]')).to_have_class("btn primary")
    press(5)
    expect(page.locator('[data-tab="0"]')).to_have_class("btn primary")
    press(14)
    expect(page.locator('[data-tab="9"]')).to_be_focused()
    press(15)
    expect(page.locator('[data-tab="0"]')).to_be_focused()
    page.click('[data-dl-start=dlss]')
    expect(page.locator('[data-modal-cancel]')).to_be_focused()
    press(13)
    press(5)
    expect(page.locator('[data-modal-ok]')).to_be_focused()
    expect(page.locator('[data-tab="0"]')).to_have_class("btn primary")
    press(1)
    expect(page.locator('[aria-modal=true]')).to_have_count(0)
    assert not page.evaluate("window.downloadStarted")
    page.focus('[data-tab="0"]')
    for _ in range(4):
        press(4)
    expect(page.locator('[data-tab="6"]')).to_have_class("btn primary")
    press(0)
    mapping = page.locator("[data-f=padmap_south]")
    expect(mapping).to_be_focused()
    press(15)
    expect(mapping).to_have_value("none")
    expect(mapping).to_be_focused()
    press(14)
    expect(mapping).to_have_value("default")
    press(1)
    expect(page.locator("[data-page=settings]")).to_be_focused()
    assert page.evaluate("localStorage.edits === undefined")
    page.evaluate("window.pads=[]")
    expect(page.locator("#pad-hint")).to_have_count(0)
    expect(page.locator("body")).not_to_have_class("pad-nav")


def smoke(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", route_local)
    page.add_init_script(MOCK)
    page.goto(ORIGIN)
    gamepad_navigation(page)
    page.click("[data-page=settings]")
    expect(page.locator("[data-tab]")).to_have_count(10)
    expect(page.locator("[data-f]")).to_have_count(75)
    expect(page.locator("[data-panel]:visible")).to_have_count(1)
    page.click('[data-tab="9"]')
    page.fill("[data-f=jobs]", "7")
    page.evaluate("window.fail=true")
    page.select_option("[data-f=lang]", "zh-CN")
    expect(page.locator("[data-f=lang]")).to_have_value("en")
    page.evaluate("window.fail=false")
    page.select_option("[data-f=lang]", "zh-CN")
    expect(page.locator("html")).to_have_attribute("lang", "zh-CN")
    expect(page.locator("[data-f=jobs]")).to_have_value("7")
    assert page.evaluate("JSON.parse(localStorage.cfg).jobs") == 2
    page.click('[data-tab="5"]')
    page.evaluate("""window.pads=[{id:'DualSense Edge',index:0,axes:[],mapping:'standard',
                     buttons:[{pressed:true}], connected:true}]""")
    expect(page.locator("#devices")).to_contain_text("DualSense Edge")
    page.evaluate("window.pads=[]")
    expect(page.locator("#devices")).to_contain_text("按下手柄")
    page.click('[data-tab="6"]')
    page.select_option("[data-f=padmap_south]", "X")
    page.click("#save")
    expect(page.locator('[data-tab="0"]')).to_have_class("btn primary")
    assert page.evaluate("JSON.parse(localStorage.edits)") == [
        {"file": "controls", "section": "padmap", "key": "south", "value": "X"}]
    page.reload()
    expect(page.locator("html")).to_have_attribute("lang", "zh-CN")
    page.click("[data-page=settings]")
    page.click('[data-tab="9"]')
    expect(page.locator("[data-f=jobs]")).to_have_value("7")
    for tab, title in [("backups","存档"), ("advanced","配置文件"), ("updates","启动器更新"),
                       ("about","关于"), ("mods","模组")]:
        page.click(f"[data-page={tab}]")
        expect(page.locator("h1")).to_have_text(title)
        if tab == "updates":
            expect(page.get_by_text("无需登录", exact=False)).to_be_visible()
            page.click("#check")
            expect(page.locator("p[role=status]")).to_have_text("未找到更新的稳定版。")
            expect(page.locator("#upgrade")).to_have_count(0)
            page.evaluate("window.release='1.0.1'")
            page.click("#check")
            expect(page.locator("p[role=status]")).to_contain_text("1.0.1")
            page.once("dialog", lambda dialog: dialog.dismiss())
            page.click("#upgrade")
            assert page.evaluate("window.updateRequests") == [None, None]
            page.once("dialog", lambda dialog: dialog.accept())
            page.click("#upgrade")
            expect(page.locator("p[role=status]")).to_contain_text("Mock signature mismatch")
            assert page.evaluate("window.updateRequests") == [None, None, "1.0.1"]
            expect(page.locator("#upgrade")).to_have_count(0)
            page.uncheck("#auto")
            assert page.evaluate("localStorage.getItem('xc3.checkLauncher')") == "off"
    page.click("[data-action=overlaps]")
    expect(page.locator("#overlaps")).to_contain_text("<img>.bin")
    expect(page.locator("#overlaps img")).to_have_count(0)
    assert not errors, errors
    print("PASS: mock IPC, language persistence, controller navigation and hotplug, remap edit, update consent and conflict preview")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        smoke(browser.new_page(viewport={"width": 1080, "height": 900}))
        browser.close()
