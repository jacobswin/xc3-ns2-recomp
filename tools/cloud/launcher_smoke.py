# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional offline smoke test. Build launcher/dist first. Requires Python Playwright and Chromium."""
import base64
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
      case 'system_ui_language': return localStorage.displayLanguage;
      case 'load_wallpaper': return localStorage.wallpaper || null;
      case 'save_wallpaper':
        if (window.failArt) throw 'Write failed';
        if (args.jpeg) localStorage.wallpaper = args.jpeg;
        else localStorage.removeItem('wallpaper');
        return;
      case 'game_status': return {state:'ready'};
      case 'get_overview': return {repo_ok:!!window.canPlay,exe:'mock'};
      case 'setup_status': return {complete:true,progress:{state:'ready'},steps:[]};
      case 'validate_dump': return {chosen:{kind:'base',path:'mock'}};
      case 'play': window.launched=args.menuLanguage; return;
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
    # Exercise button edges, including a separate release sample before each press.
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
    for _ in range(2):
        press(13)
    expect(page.locator("[data-page=settings]")).to_be_focused()
    press(0)
    expect(page.locator('[data-tab="display"]')).to_be_focused()
    press(4)
    expect(page.locator('[data-tab="hdr"]')).to_have_class("btn primary")
    press(5)
    expect(page.locator('[data-tab="display"]')).to_have_class("btn primary")
    press(14)
    expect(page.locator('[data-tab="hdr"]')).to_be_focused()
    press(15)
    expect(page.locator('[data-tab="display"]')).to_be_focused()
    page.click('[data-dl-start=dlss]')
    expect(page.locator('[data-modal-cancel]')).to_be_focused()
    press(13)
    press(5)
    expect(page.locator('[data-modal-ok]')).to_be_focused()
    expect(page.locator('[data-tab="display"]')).to_have_class("btn primary")
    press(1)
    expect(page.locator('[aria-modal=true]')).to_have_count(0)
    assert not page.evaluate("window.downloadStarted")
    page.focus('[data-tab="display"]')
    press(1)
    press(13)
    press(13)
    expect(page.locator("[data-page=controls]")).to_be_focused()
    press(0)
    expect(page.locator('[data-tab=devices]')).to_be_focused()
    press(4)
    expect(page.locator('[data-tab="mapping"]')).to_have_class("btn primary")
    press(0)
    mapping = page.locator("[data-f=padmap_south]")
    expect(mapping).to_be_focused()
    press(15)
    expect(mapping).to_have_value("none")
    expect(mapping).to_be_focused()
    press(14)
    expect(mapping).to_have_value("default")
    press(1)
    expect(page.locator("[data-page=controls]")).to_be_focused()
    assert page.evaluate("localStorage.edits === undefined")
    page.evaluate("window.pads=[]")
    expect(page.locator("#pad-hint")).to_have_count(0)
    expect(page.locator("body")).not_to_have_class("pad-nav")


def artwork(page):
    def settings():
        page.click("[data-page=preferences]")
        expect(page.locator(".art-preview")).to_be_visible()

    def background():
        return page.locator(".game-hero").evaluate("el => getComputedStyle(el).backgroundImage")

    page.wait_for_selector(".game-hero")
    assert "daybreak-" in background()
    expect(page.locator("#play")).to_be_disabled()
    expect(page.get_by_text("Ready", exact=True)).to_have_count(0)
    settings()
    reset = page.locator("#art-reset")
    picker = page.locator("#art-file")
    expect(reset).to_be_disabled()
    page.fill("[data-f=jobs]", "7")
    with page.expect_file_chooser() as chooser:
        page.click("#art-choose")
    chooser.value.set_files(next((DIST / "assets").glob("daybreak-*.webp")))
    expect(reset).to_be_enabled()
    expect(page.locator("[data-f=jobs]")).to_have_value("7")
    original = page.evaluate("localStorage.wallpaper")
    assert original.startswith("/9j/") and "daybreak" not in original
    assert page.evaluate("localStorage.edits === undefined")
    page.reload()
    page.wait_for_selector(".game-hero")
    assert "data:image/jpeg;base64," in background()
    page.click("[data-page=setup]")
    assert "data:image/jpeg;base64," in page.locator("#bg").evaluate("el => getComputedStyle(el).backgroundImage")
    settings()
    picker.set_input_files({"name":"fake.png","mimeType":"image/png","buffer":b"<svg/>"})
    expect(page.locator(".toast.error")).to_contain_text("valid JPG")
    page.evaluate("window.failArt=true")
    reset.click()
    expect(page.get_by_text("Could not save artwork.", exact=False)).to_be_visible()
    assert page.evaluate("localStorage.wallpaper") == original
    page.evaluate("window.failArt=false")
    # The Vite filename depends on the source and content hash. Use the actual packaged favicon.
    favicon = page.locator('link[rel="icon"]').evaluate("el => el.href")
    symbol = page.locator("#nav .app-symbol")
    expect(symbol).to_have_js_property("src", favicon)
    expect(symbol).to_have_js_property("naturalWidth", 256)
    png = DIST / "assets" / Path(urlparse(favicon).path).name
    assert png.read_bytes() == (DIST.parent / "src-tauri/icons/128x128@2x.png").read_bytes()
    picker.set_input_files(png)
    page.wait_for_function("prior => localStorage.wallpaper !== prior", arg=original)
    png_copy = page.evaluate("localStorage.wallpaper")
    picker.set_input_files({"name":"local.jpg", "mimeType":"image/jpeg", "buffer":base64.b64decode(original)})
    page.wait_for_function("prior => localStorage.wallpaper !== prior", arg=png_copy)
    reset.click()
    expect(reset).to_be_disabled()
    assert page.evaluate("!localStorage.wallpaper")
    page.reload()
    page.wait_for_selector(".game-hero")
    assert "daybreak-" in background()
    page.evaluate("localStorage.wallpaper='/9j/2Q=='")
    page.reload()
    expect(page.locator(".toast.error")).to_contain_text("default artwork")
    assert "daybreak-" in background()
    expect(page.locator("#play")).to_be_disabled()
    expect(page.get_by_text("Ready", exact=True)).to_have_count(0)
    settings()
    reset.click()
    expect(reset).to_be_disabled()
    page.reload()


def language_selection(page):
    page.evaluate("""() => {
      localStorage.cfg=JSON.stringify({dump_dir:"mock",jobs:2});
      localStorage.displayLanguage='fr-CA';
    }""")
    page.reload()
    expect(page.locator("html")).to_have_attribute("lang","fr")
    page.click('[data-page=language]')
    picker = page.locator('[data-f=lang]')
    expect(picker).to_have_value('auto')
    expect(picker.locator('option')).to_have_count(9)
    page.click('[data-page=preferences]')
    page.fill('[data-f=jobs]', '8')
    page.click('[data-page=language]')
    for code, title in [('fr','Langue'), ('pt','Idioma'), ('sv','Språk'),
                        ('de','Sprache'), ('ja','言語'), ('zh-TW','語言'), ('zh-CN','语言'), ('en','Language')]:
        page.select_option('[data-f=lang]',code)
        expect(page.locator("html")).to_have_attribute("lang",code)
        expect(page.locator("h1")).to_have_text(title)
        expect(picker).to_have_value(code)
        expect(page.locator('[data-f=jobs]')).to_have_value('8')
        assert page.evaluate('JSON.parse(localStorage.cfg).lang') == code
        assert page.evaluate('JSON.parse(localStorage.cfg).jobs') == 2
        assert page.evaluate('localStorage.edits === undefined')
    page.evaluate("localStorage.displayLanguage='de-AT'")
    page.reload()
    expect(page.locator("html")).to_have_attribute("lang","en")
    page.click('[data-page=language]')
    page.select_option('[data-f=lang]','auto')
    expect(page.locator("html")).to_have_attribute("lang","de")
    expect(picker).to_have_value('auto')
    assert page.evaluate("JSON.parse(localStorage.cfg).lang") == 'auto'
    page.evaluate("localStorage.displayLanguage='zh-Hant-HK'")
    page.reload()
    expect(page.locator("html")).to_have_attribute("lang","zh-TW")
    page.click('[data-page=language]')
    menu = page.locator('[data-f=fps_menu_lang]')
    expect(menu).to_have_value('auto')
    expect(menu.locator("option")).to_have_count(9)
    expect(menu.locator("option:checked")).to_have_text("跟隨啟動器")
    menu.select_option('sv')
    page.click('#save')
    page.wait_for_function('localStorage.edits !== undefined')
    assert page.evaluate('JSON.parse(localStorage.edits)') == [
        {"file":"controls", "section":"fps", "key":"menu_lang", "value":"sv"}]
    page.evaluate("window.canPlay=true")
    page.click('[data-page=play]')
    page.click('#play')
    # Pass the resolved launcher locale even with a separate F1 override on disk.
    assert page.evaluate("window.launched") == "zh-TW"
    page.evaluate("localStorage.clear()")
    page.reload()


def smoke(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", route_local)
    page.add_init_script(MOCK)
    page.goto(ORIGIN)
    language_selection(page)
    artwork(page)
    gamepad_navigation(page)
    page.click("[data-page=settings]")
    expect(page.locator("[data-tab]")).to_have_count(3)
    expect(page.locator("[data-panel]")).to_have_count(11)
    expect(page.locator("[data-f]")).to_have_count(75)
    expect(page.locator("[data-panel]:visible")).to_have_count(1)
    page.click("[data-page=preferences]")
    page.fill("[data-f=jobs]", "7")
    page.click("[data-page=language]")
    page.evaluate("window.fail=true")
    page.select_option("[data-f=lang]", "zh-CN")
    expect(page.locator("[data-f=lang]")).to_have_value("en")
    page.evaluate("window.fail=false")
    page.select_option("[data-f=lang]", "zh-CN")
    expect(page.locator("html")).to_have_attribute("lang", "zh-CN")
    expect(page.locator("[data-f=jobs]")).to_have_value("7")
    assert page.evaluate("JSON.parse(localStorage.cfg).jobs") == 2
    page.click("[data-page=controls]")
    page.evaluate("""window.pads=[{id:'DualSense Edge',index:0,axes:[],mapping:'standard',
                     buttons:[{pressed:true}], connected:true}]""")
    expect(page.locator("#devices")).to_contain_text("DualSense Edge")
    page.evaluate("window.pads=[]")
    expect(page.locator("#devices")).to_contain_text("按下手柄")
    page.click('[data-tab="mapping"]')
    page.select_option("[data-f=padmap_south]", "X")
    page.click("#save")
    expect(page.locator("#save")).to_be_disabled()
    expect(page.locator('[data-tab="mapping"]')).to_have_class("btn primary")
    assert page.evaluate("JSON.parse(localStorage.edits)") == [
        {"file": "controls", "section": "padmap", "key": "south", "value": "X"}]
    page.reload()
    expect(page.locator("html")).to_have_attribute("lang", "zh-CN")
    page.click("[data-page=settings]")
    page.click("[data-page=preferences]")
    expect(page.locator("[data-f=jobs]")).to_have_value("7")
    for tab, title in [("backups","存档"), ("advanced","诊断"), ("updates","启动器更新"),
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
    print("PASS: mock IPC, local wallpaper and fallback, eight languages and system selection, controller navigation and hotplug, remap edit, update consent and conflict preview")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        smoke(browser.new_page(viewport={"width": 1080, "height": 900}))
        browser.close()
