# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the release frontend with mocked OS pickers and IPC. No game, downloads or installation."""
import json
import shutil
import subprocess
from launcher_smoke import DIST, MOCK, ORIGIN, route_local, sync_playwright, expect

VERSION = json.loads((DIST.parent / "src-tauri/tauri.conf.json").read_text(encoding="utf-8"))["version"]
PICKER = r"""
const fallback = window.__TAURI_INTERNALS__.invoke;
window.calls = [];
window.__TAURI_INTERNALS__.invoke = async (cmd,args) => {
  const log = (...event) => window.calls.push(event);
  switch(cmd) {
    case 'plugin:app|version': return window.version;
    case 'open_stable_release': log(cmd); return;
    case 'portable_download':
      log(cmd,args.selected);
      if(window.pauseDownload) await new Promise((_,reject) => window.stopTransfer=reject);
      return {bundle:'official.zip',sha256:'a'.repeat(64),cached:window.cached,rollback:false,
              report:{old:window.version,new:args.selected,added:0,replaced:1,removed:0,changes:[{name:'xc3-launcher.exe',old:'a',new:'b'}]}};
    case 'portable_cancel_download': log(cmd); window.stopTransfer('Download cancelled.'); return;
    case 'portable_handoff': throw Error('unexpected automatic installation');
    case 'get_config': return {lang:"en", dump_dir:window.mode==="failed-link"?"imported":"", isolated:true, game_dir:"", repo_dir:"", jobs:0};
    case 'get_overview': return {repo_ok:true, exe:'mock'};
    case 'setup_status':
      log(cmd);
      if(window.mode==='failed-link') return {
        package:true, complete:false, jobs:8,
        progress:{state:'error',message:'Setting up... failed (exit code: 1). The last lines of the log say why; the full log is private.'},
        steps:[{id:'lift',state:'done'},{id:'link',state:'running'},{id:'shaders',state:'todo'}],
        log:['--- setup: previous','[01:01:01] STEP: link','[WinError 2] private','--- setup: current',
             '[01:10:01] STEP: link','OSError: [WinError 1455] private']};
      return {package:true, complete:false, progress:{state:window.running?'running':'idle'}, steps:[], log:[],
              jobs:8, cpu_problem:window.mode==='cpu'?'test error':''};
    case 'pick_folder':
    case 'pick_nup':
      log(cmd);
      return window.mode==='cancel'?null:cmd==='pick_folder'?'input folder':'test.nup';
    case 'import_nup':
      log(cmd,args.path);
      if(window.mode==='bad-file') throw 'input rejected';
      return 'imported';
    case 'validate_dump':
      log(cmd,args.path);
      return {chosen:window.mode==='bad-folder'?null:{}, candidates:[], dlc:[], errors:[]};
    case 'save_dump':
      log(cmd,args.path);
      return;
    case 'start_setup':
      log(cmd);
      window.running = true;
      return;
    default: return fallback(cmd,args);
  }
};
"""


def test(browser, mode):
    page = browser.new_page(viewport={"width": 1080, "height": 900})
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", route_local)
    page.add_init_script(MOCK + PICKER + f"window.version={json.dumps(VERSION)};window.mode='{mode}';")
    page.goto(ORIGIN)
    if mode == 'failed-link':
        page.click('[data-page=setup]')
    button = "#browse" if mode in ("folder", "bad-folder", "cpu") else "#browse-nup"
    page.wait_for_selector(button)
    if mode == "failed-link":
        expect(page.locator(".steps li.error")).to_have_text("Link the game")
        expect(page.locator(".steps .spin")).to_have_count(0)
        notice = page.locator("#steps-card .banner.danger")
        expect(notice).to_contain_text("WinError 1455")
        expect(notice).not_to_contain_text("private")
        expect(page.locator("#setup-run")).to_be_enabled()
        assert not errors, errors
        page.close()
        print("PASS", mode)
        return
    page.evaluate("window.calls=[]")
    page.click(button)
    page.wait_for_function("window.calls.some(e=>e[0]==='setup_status')")
    events = page.evaluate("window.calls.filter(e=>e[0]!=='setup_status')")
    if mode in ("folder", "nup"):
        source = "input folder" if mode == "folder" else "imported"
        prefix = [["pick_folder"]] if mode == "folder" else [["pick_nup"], ["import_nup", "test.nup"]]
        assert events == prefix + [["validate_dump", source], ["save_dump", source], ["start_setup"]], events
        expect(page.locator("#browse")).to_be_disabled()
        expect(page.locator("#browse-nup")).to_be_disabled()
        expect(page.locator("#setup-cancel")).to_be_visible()
    else:
        assert not any(call[0] in ("start_setup", "save_dump") for call in events), events
        expect(page.locator(button)).to_be_enabled()
    if mode == "cancel":
        page.click("[data-page=about]")
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=DIST, text=True).strip()
        expect(page.locator("#build-revision")).to_have_text(revision[:7])
        expect(page.locator(".kv dd").first).to_have_text(VERSION)
        expect(page.locator(".build-tag span")).to_have_text("v" + VERSION)
        expect(page.locator(".build-tag code")).to_have_text(revision[:7])
    assert page.evaluate("window.updateRequests") == []
    if mode == "cancel":
        page.evaluate("window.release = '0.3.0'")
        page.click("[data-page=updates]")
        expect(page.locator("#auto")).to_have_count(0)
        page.click("#check")
        expect(page.locator("#release")).to_contain_text("v0.3.0")
        expect(page.locator("#upgrade")).to_have_count(0)
        page.click("#release")
        assert page.evaluate("window.calls.at(-1)") == ["open_stable_release"]
        assert page.evaluate("window.updateRequests") == [None]
        expect(page.locator("#auto-portable")).not_to_be_checked()
        page.evaluate("window.pauseDownload=true")
        page.click("#portable-download")
        expect(page.locator("#portable-meter")).to_be_visible()
        page.click("#cancel-download")
        expect(page.locator("#view")).to_contain_text("Download cancelled.")
        expect(page.locator("#portable-confirm")).to_have_count(0)
        page.evaluate("window.pauseDownload=false")
        page.click("#portable-download")
        expect(page.locator("#portable-confirm")).to_be_enabled()
        expect(page.locator("#view")).to_contain_text("Downloaded and verified")
        assert page.evaluate("window.calls.at(-1)") == ["portable_download", "0.3.0"]
        page.check("#auto-portable")
        page.add_init_script("""Object.defineProperty(navigator,'userAgent',{value:'Windows'});
                               window.release='0.3.0';window.cached=true;""")
        page.reload()
        page.wait_for_function("window.calls.some(e=>e[0]==='portable_download')")
        page.click("[data-page=updates]")
        expect(page.locator("#view")).to_contain_text("Verified the cached ZIP")
        expect(page.locator("#portable-confirm")).to_be_enabled()
        assert page.evaluate("window.updateRequests") == [None]
        assert page.evaluate("window.calls.filter(e=>e[0].startsWith('portable_'))") == [["portable_download", "0.3.0"]]
    assert not errors, errors
    page.close()
    print("PASS", mode)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for mode in ("failed-link", "cancel", "bad-file", "bad-folder", "cpu", "folder", "nup"):
            test(browser, mode)
        browser.close()
